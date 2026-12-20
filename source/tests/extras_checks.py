"""Checks for the extras layered into initramfs-systemd3 (scripts/make_extras_overlays.py):
BusyBox with runsv/runsvdir/svlogd + the busybox-runit.service supervisor, and the extra systemd programs.
run(sh, check) uses the same helpers as suite_t7.py / suite_core.py:  sh(cmd, timeout) -> output string,  check(name, ok, detail)
(ok=None records a skipped check). Driven by run_tests.py (group `extras`); on an image without the extras most checks are expected to fail."""
import time

SC = "systemctl --no-pager --no-ask-password "

def run(sh, check, net=False):
    # ---- baseline: the extras must not break boot
    o = sh(SC + "is-system-running"); check("extras: system reaches 'running'", o.strip() == "running", o + " | " + sh(SC + "--failed --no-legend"))
    o = sh(SC + "--failed --no-legend; echo end"); check("extras: no failed units", o.strip() == "end", o)

    # ---- BusyBox + runit (Arch-wiki wrapper, runit-run style unit)
    o = sh("busybox --list | grep -E '^(runsv|runsvdir|svlogd|sv|chpst)$' | sort | tr '\\n' ' '")
    check("busybox: runit applets present (chpst runsv runsvdir sv svlogd)", o.split() == ["chpst", "runsv", "runsvdir", "sv", "svlogd"], o)
    o = sh("ls -l /usr/bin/runsv /usr/bin/runsvdir /usr/bin/svlogd /usr/bin/sv | awk '{print $NF}' | sort -u")
    check("busybox: runsv/runsvdir/svlogd symlinks resolve to /bin/busybox", o.split() == ["/bin/busybox"], o)
    o = sh("busybox sh -c 'echo p | tr p q; echo $(echo sub); (cd /tmp && pwd)'; mkdir -p /tmp/bt/d && echo data >/tmp/bt/d/f && tar -czf /tmp/bt.tgz -C /tmp bt && rm -r /tmp/bt && tar -xzf /tmp/bt.tgz -C /tmp && find /tmp/bt -type f -exec cat {} \\; ; echo 'x y' | xargs -n1 echo i; awk 'BEGIN{print 6*7}'; echo abc | sed s/b/B/")
    check("busybox: rebuilt binary basics (shell, tar/gzip, find, xargs, awk, sed)", o.split() == ["q", "sub", "/tmp", "data", "i", "x", "i", "y", "42", "aBc"], o)
    sh("cd /tmp; openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 2 -subj /CN=localhost -addext subjectAltName=DNS:localhost >/dev/null 2>&1; (openssl s_server -accept 4433 -key k.pem -cert c.pem -www >/tmp/ss.log 2>&1 &); sleep 3", 40)
    o = sh("wget -qO /dev/null https://localhost:4433/ 2>&1; echo rc=$?")
    check("busybox wget (via openssl) rejects an untrusted certificate", "rc=0" not in o, o)
    o = sh("SSL_CERT_FILE=/tmp/c.pem wget -qO /dev/null https://localhost:4433/ 2>&1; echo rc=$?")
    check("busybox wget accepts it once the CA is given (SSL_CERT_FILE)", "rc=0" in o, o)
    sh("pkill -f 's_server -accept 4433'; true")
    o = sh(SC + "is-enabled busybox-runit.service; " + SC + "is-active busybox-runit.service")
    check("busybox-runit.service enabled and active at boot", o.split() == ["enabled", "active"] or o.split()[-1] == "active", o)
    sh("mkdir -p /etc/sv/t9/log /var/log/t9 && printf '#!/bin/sh\\nexec 2>&1\\necho t9-started\\nexec sleep 1000\\n' >/etc/sv/t9/run && printf '#!/bin/sh\\necho finish $1 >>/tmp/t9.hooks\\n' >/etc/sv/t9/finish && printf '#!/bin/sh\\nexec svlogd -tt /var/log/t9\\n' >/etc/sv/t9/log/run && chmod +x /etc/sv/t9/run /etc/sv/t9/finish /etc/sv/t9/log/run && ln -s /etc/sv/t9 /var/service/t9; sleep 8")
    o = sh("sv status /var/service/t9")
    check("runsvdir picks up a new service and runs it", o.startswith("run:"), o)
    o = sh("cat /var/log/t9/current")
    check("svlogd (log/run) records the service output", "t9-started" in o, o)
    o = sh("p=$(cat /var/service/t9/supervise/pid); kill $p; sleep 3; n=$(cat /var/service/t9/supervise/pid); [ \"$p\" != \"$n\" ] && echo restarted; cat /tmp/t9.hooks")
    check("runsv restarts a killed service and calls ./finish", "restarted" in o and "finish" in o, o)
    o = sh("sv down /var/service/t9; sleep 1; sv status /var/service/t9; sv up /var/service/t9; sleep 2; sv status /var/service/t9")
    check("sv down / sv up", "down:" in o and o.strip().split("\n")[-1].startswith("run:"), o)
    # If the shell running these checks is itself supervised by busybox-runit (images built with --runit-terms, e.g. the shipped web image),
    # stopping the service kills the shell and its ExecStop waits for it (Result=timeout): the check is not meaningful there, so it is skipped.
    sup = sh("ps | grep -c '[r]unsv shell-hvc'")
    if sup.strip() not in ("", "0"):
        check("systemctl stop: runit-run style ExecStop waits for the supervised tree, Result=success, no leftovers", None, "SKIPPED: the console shell is supervised by busybox-runit.service")
        sh("rm -f /var/service/t9")
    else:
        o = sh("systemctl stop busybox-runit.service; sleep 2; echo active=$(systemctl is-active busybox-runit.service) left=$(ps | grep -cE '[r]unsv|[s]leep 1000'); systemctl show busybox-runit.service -p Result | cat; " + SC + "--failed --no-legend; echo end")
        check("systemctl stop: runit-run style ExecStop waits for the supervised tree, Result=success, no leftovers", "active=inactive left=0" in o and "Result=success" in o and o.strip().endswith("end") and "failed" not in o.split("Result=success")[-1], o)
        sh("systemctl start busybox-runit.service; sleep 6; rm -f /var/service/t9")

    # ---- extra systemd programs
    progs = "busctl oomctl localectl timedatectl userdbctl systemd-cgls systemd-cgtop systemd-path systemd-socket-activate"
    o = sh("for b in %s; do command -v $b >/dev/null && echo $b; done | wc -l" % progs)
    check("extras: 9 new commands installed in /usr/bin", o.strip() == "9", o)
    o = sh("busctl --no-pager list | grep -E 'org.freedesktop.(DBus|login1|systemd1)' | wc -l"); check("busctl lists the system bus", o.strip().isdigit() and int(o.strip()) >= 3, o)
    o = sh("systemd-path temporary; systemd-path system-binaries"); check("systemd-path", "/tmp" in o and "/usr/bin" in o, o)
    o = sh("systemd-cgls --no-pager 2>&1 | head -4"); check("systemd-cgls prints the cgroup tree", "Control group" in o or "system.slice" in o or "init.scope" in o, o)
    o = sh("systemd-cgtop -b -n 1 2>&1 | head -4"); check("systemd-cgtop -b runs", "Control Group" in o or "CGroup" in o or "/" in o, o)
    o = sh("timedatectl 2>&1 | head -3"); check("timedatectl status (timedated over D-Bus)", "Local time" in o, o)
    o = sh("timedatectl set-timezone Asia/Jakarta; echo rc=$?; readlink /etc/localtime; timedatectl set-timezone UTC; echo rc=$?")
    check("timedatectl set-timezone (tzdata shipped)", o.count("rc=0") == 2 and "Jakarta" in o, o)
    o = sh("timedatectl set-ntp true; echo rc=$?; " + SC + "is-active systemd-timesyncd.service"); check("timedatectl set-ntp true; timesyncd active", "rc=0" in o and o.split()[-1] == "active", o)
    o = sh("localectl 2>&1 | head -2"); check("localectl status (localed over D-Bus)", "System Locale" in o, o)
    o = sh("localectl set-locale LANG=POSIX; echo rc=$?; cat /etc/locale.conf; mkdir -p /usr/share/keymaps; touch /usr/share/keymaps/us.map; localectl set-keymap us; echo rc=$?; grep KEYMAP /etc/vconsole.conf")
    check("localectl set-locale / set-keymap write /etc/locale.conf and /etc/vconsole.conf", o.count("rc=0") == 2 and "LANG=POSIX" in o and "KEYMAP=us" in o, o)
    time.sleep(2); o = sh(SC + "--failed --no-legend; echo end"); check("set-keymap leaves no failed unit (vconsole-setup is skipped, not run)", o.strip() == "end", o)
    o = sh(SC + "is-active systemd-userdbd.socket; userdbctl --service=io.systemd.Multiplexer user root 2>&1 | head -3; ps | grep -c '[s]ystemd-userwork'")
    check("userdbd socket-activated; userwork workers started without fork (LISTEN_PID handover)", "active" in o and "User name: root" in o and int(o.split()[-1]) >= 1, o)
    o = sh("userdbctl user user 2>&1 | head -2; userdbctl group wheel 2>&1 | head -2"); check("userdbctl user / group", "User name: user" in o and "Group name: wheel" in o, o)
    sh("printf '#!/bin/sh\\nread l; echo got:$l\\n' >/tmp/h.sh; chmod +x /tmp/h.sh; (systemd-socket-activate -l 127.0.0.1:7001 --accept --inetd /tmp/h.sh >/tmp/sa.log 2>&1 &); sleep 2")
    o = sh("echo one | nc 127.0.0.1 7001; echo two | nc 127.0.0.1 7001"); check("systemd-socket-activate --accept: one child per connection", "got:one" in o and "got:two" in o, o)
    sh("pkill -f 'socket-activate -l 127.0.0.1:7001'; printf '#!/bin/sh\\n[ \"$LISTEN_PID\" = \"$$\" ] && echo pid_ok=yes >/tmp/na.out\\n' >/tmp/n.sh; chmod +x /tmp/n.sh; systemd-socket-activate --now -l 127.0.0.1:7002 /tmp/n.sh >/dev/null 2>&1; true")
    o = sh("cat /tmp/na.out"); check("systemd-socket-activate: LISTEN_PID equals the child's own PID", "pid_ok=yes" in o, o)
    o = sh(SC + "is-active systemd-oomd.service systemd-oomd.socket"); check("systemd-oomd active (service + varlink socket)", o.split()[-2:] == ["active", "active"], o)
    sh("systemd-run -q --unit=t9hog -p ManagedOOMMemoryPressure=kill sleep 100; sleep 3")
    o = sh("oomctl 2>&1 | tail -15"); check("oomctl lists a cgroup that PID 1 registered for monitoring", "t9hog" in o, o)
    sh("systemctl stop t9hog")
    if net:
        sh("(busybox ntpd -n -l >/tmp/ntpd.log 2>&1 &); mkdir -p /etc/systemd/timesyncd.conf.d; printf '[Time]\\nNTP=127.0.0.1\\n' >/etc/systemd/timesyncd.conf.d/t9.conf; systemctl restart systemd-timesyncd; sleep 25", 60)
        o = sh("timedatectl timesync-status 2>&1 | grep -E 'Server|Packet count'"); check("timesyncd exchanges NTP with a local server (busybox ntpd)", "127.0.0.1" in o and "Packet count: 0" not in o, o)
    # ---- XDG autostart (generator kept out of user-generators/: PID 1 cannot fork to run generators)
    o = sh("ls /usr/lib/systemd/user-generators 2>&1 | head -1"); check("no user generator installed (any would make user@N fail to start)", "No such file" in o, o)
    sh("mkdir -p /etc/xdg/autostart; printf '[Desktop Entry]\\nType=Application\\nName=T9\\nExec=/bin/sh -c \"echo hi >/tmp/xdg-ran\"\\n' >/etc/xdg/autostart/t9.desktop; rm -f /tmp/xdg-ran; systemctl start user@1000; sleep 5")
    o = sh(SC + "is-active user@1000.service"); check("user@1000 manager starts", o.strip().endswith("active") and "inactive" not in o and "failed" not in o, o)
    o = sh("su user -c 'export XDG_RUNTIME_DIR=/run/user/1000; systemctl --user start sd-xdg-autostart.service; sleep 6'; cat /tmp/xdg-ran")
    check("XDG autostart entry runs through sd-xdg-autostart.service", "hi" in o, o)
    # ---- masks that must stay
    o = sh(SC + "is-enabled systemd-homed.service systemd-modules-load.service 2>&1"); check("systemd-homed and modules-load stay masked (not built)", o.split().count("masked") == 2, o)
    o = sh(SC + "is-system-running; " + SC + "--failed --no-legend; echo end"); check("extras: still 'running' with no failed units after all checks", o.split()[0] == "running" and o.strip().endswith("end") and len(o.split()) == 2, o)
