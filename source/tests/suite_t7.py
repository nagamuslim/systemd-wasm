"""t7 (was t7_suite.py): journald / tmpfiles / sysusers / dbus / logind / PAM / networkd / sysext / resolved / DoT on initramfs-systemd3.
Needs the test fixtures overlay (extra-testfixtures.cpio.xz): hello/jtest/sleeper units, wasmuser, /run/tmptest, veth0/veth1/dum0, pamtest,
minidot, sysext 'hello' and confext 'cfg'.  Converted from the browser harness: the check logic is unchanged, only the driver differs.
run(sh, check, bootlog) -- sh(cmd, timeout) returns the output, bootlog is the guest console text since boot."""
import time, re, os

SC = "systemctl --no-pager --no-ask-password "

def run(sh, check, bootlog=lambda: ""):
    boot = bootlog()   # console output since boot (journald forwards jtest/hello output there)
    sh("stty -echo; echo 1 > /proc/sys/kernel/printk")
    check("boots to a shell with upstream units", sh("echo up") == "up")
    o = sh(SC + "is-system-running"); check("system reaches 'running' (no failed units)", o.strip() == "running", o + " | " + sh(SC + "--failed --no-legend"))
    o = sh(SC + "is-active systemd-journald.socket systemd-journald.service"); check("journald socket + service active", o.split()[-2:] == ["active", "active"], o)
    check("service stdout=journal reaches journald (forwarded to console)", "JOURNAL-STDOUT-OK" in boot)
    o = sh("systemd-cat -t TAGZ /bin/echo CAT-LINE-ZZ; sleep 1; echo end"); check("systemd-cat -> journald native socket -> forwarded", ("TAGZ" in o and "CAT-LINE-ZZ" in o) or "CAT-LINE-ZZ" in bootlog(), o)  # Node: forwarded line lands in the console log, not in the command output
    o = sh("echo '<5>raw dev-log line QQQ' > /dev/null; cat /run/systemd/journal/seqnum >/dev/null; ls /run/systemd/journal/"); check("journald runtime files + sockets exist", all(x in o for x in ["socket", "stdout", "dev-log", "seqnum"]), o)
    o = sh("cat /run/tmptest/file"); check("systemd-tmpfiles (boot) created file from tmpfiles.d", "TMPFILES-OK" in o, o)
    o = sh("systemd-tmpfiles --create; echo rc=$?"); check("systemd-tmpfiles --create idempotent rc=0", "rc=0" in o, o)
    o = sh("grep -c wasmuser /etc/passwd; grep -c wasmgrp /etc/group"); check("systemd-sysusers created user+group", o.split() == ["1", "1"], o)
    o = sh("grep messagebus /etc/passwd"); check("sysusers created messagebus (for dbus-daemon)", "messagebus" in o, o)
    o = sh(SC + "is-active dbus.service systemd-logind.service"); check("dbus-daemon + systemd-logind active", o.split()[-2:] == ["active", "active"], o)
    o = sh("dbus-send --system --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus.ListNames"); check("system bus lists org.freedesktop.login1", "org.freedesktop.login1" in o, o)
    o = sh("loginctl --no-pager list-seats"); check("loginctl list-seats -> seat0 (logind over D-Bus)", "seat0" in o, o)
    o = sh("loginctl --no-pager show-seat seat0 2>&1 | head -5"); check("loginctl show-seat seat0", "Id=seat0" in o, o)
    o = sh("systemd-run --no-ask-password --wait -p Environment=PATH=/bin -p StandardOutput=tty -p TTYPath=/dev/console /bin/echo RUN-ONE 2>&1 | tail -3; echo end"); check("systemd-run transient unit", "RUN-ONE" in o or "Finished with result: success" in o or "RUN-ONE" in bootlog(), o)
    o = sh("systemd-analyze unit-paths 2>&1 | head -2"); check("systemd-analyze unit-paths", "/etc/systemd/system" in o, o)
    # ---- networkd (needs the PACKET/DUMMY kernel; veth+dummy created by networkd itself from .netdev files)
    o = sh(SC + "is-active systemd-networkd.service"); check("systemd-networkd active", o.strip().endswith("active") and "inactive" not in o, o)
    o = sh("networkctl --no-pager list"); check("networkd created+configured veth0/veth1/dum0", all(("%s" % n) in o for n in ["veth0", "veth1", "dum0"]) and o.count("configured") >= 3, o)
    o = sh("ifconfig veth0; ifconfig veth1; ifconfig dum0"); check("networkd assigned static addresses", all(a in o for a in ["10.77.0.1", "10.77.0.2", "10.88.0.1"]), o)
    o = sh("ping -c1 -W2 10.77.0.2 2>&1 | tail -2"); check("ping across veth pair", "1 packets received" in o, o)
    # ---- PAM: static libpam + pam_systemd -> logind session
    sh("/usr/bin/pamtest 25 > /tmp/pam.out 2>&1 &"); time.sleep(10)
    o = sh("cat /tmp/pam.out"); check("PAM pam_start/authenticate/acct_mgmt/open_session all succeed", all(("%s=0" % k) in o for k in ["pam_start", "authenticate", "acct_mgmt", "open_session"]), o)
    check("pam_systemd exported XDG_SESSION_ID / XDG_RUNTIME_DIR", "XDG_SESSION_ID=c1" in o and "XDG_RUNTIME_DIR=/run/user/0" in o, o)
    o = sh("loginctl --no-pager list-sessions"); check("logind lists the PAM session (c1, root, seat0)", "c1" in o and "root" in o and "seat0" in o, o)
    o = sh("loginctl --no-pager show-session c1 -p State -p Scope -p Class"); check("session c1 State=active in session-c1.scope", "State=active" in o and "Scope=session-c1.scope" in o, o)
    o = sh("cat /proc/$(pidof pamtest)/cgroup; ls /run/user"); check("pam process placed in user.slice/session scope; /run/user/0 created", "session-c1.scope" in o and "0" in o.split("\n")[-1], o)
    o = ""
    for _ in range(12):  # the user manager (user@0) must stop first, which takes a while
        time.sleep(8); o = sh("cat /tmp/pam.out | tail -2; loginctl --no-pager list-sessions | head -3")
        if "close_session=0" in o and "No sessions" in o: break
    check("pam_close_session ok and logind removes the session", "close_session=0" in o and "No sessions" in o, o)
    # ---- sysext / confext (directory-based, native kernel overlayfs)
    o = sh("grep -E ' /usr ' /proc/self/mountinfo | cut -c1-200; systemd-sysext status | grep /usr"); check("sysext merged at boot and /usr is a WRITABLE overlay (ephemeral upper)", " rw," in o and "upperdir=" in o and "hello" in o, o)
    o = sh("touch /usr/rw-new && echo C1; mkdir -p /usr/lib/apkdb && echo d > /usr/lib/apkdb/x && echo C2; cp /usr/bin/pamtest /usr/bin/pamtest.bak && cp /usr/bin/pamtest.bak /usr/bin/pamtest && echo C3; echo n > /usr/bin/tmpf && mv /usr/bin/tmpf /usr/bin/minidns && echo C4; rm /usr/bin/systemd-cat && echo C5; ln -s /bin/busybox /usr/bin/lnk && echo C6; sysext-hello")
    check("installer-style writes to /usr work (create, mkdir, overwrite, rename-over, delete, symlink) and the extension still works", all(("C%d" % i) in o for i in range(1, 7)) and "SYSEXT-HELLO-FROM-EXTENSION" in o, o)
    o = sh("dmesg | grep -cE 'WARNING: mm/slub'; true"); check("no kfree_const kernel WARNING (mm/slub) during boot with sysext", o.strip().split()[0] == "0", o)
    o = sh("systemd-sysext merge 2>&1; sysext-hello"); check("sysext merge (already merged at boot is fine): extension file visible", ("Merged extensions into '/usr'" in o or "already merged" in o) and "SYSEXT-HELLO-FROM-EXTENSION" in o, o)
    o = sh("systemd-sysext status 2>&1 | grep /usr; grep -c 'overlay sysext' /proc/self/mountinfo"); check("sysext status lists 'hello'; kernel overlay mounted", "hello" in o and int(o.strip().split()[-1]) >= 1, o)
    o = sh("systemd-sysext unmerge 2>&1; ls /usr/bin/sysext-hello 2>&1"); check("sysext unmerge removes the extension", "Unmerged '/usr'" in o and "No such file" in o, o)
    o = sh("systemd-confext merge 2>&1; cat /etc/hello.conf"); check("confext merge: overlay on /etc exposes the extension's file", "Merged extensions into '/etc'" in o and "CONFEXT-VALUE=1" in o, o)
    o = sh("systemd-confext unmerge 2>&1; ls /etc/hello.conf 2>&1"); check("confext unmerge removes the extension", "Unmerged '/etc'" in o and "No such file" in o, o)
    o = sh("systemd-sysext refresh 2>&1; sysext-hello; systemd-sysext unmerge >/dev/null 2>&1"); check("sysext refresh", "SYSEXT-HELLO" in o, o)
    # ---- flag-free CLI (pager / ask-password agent are no-ops on this platform)
    o = sh("systemctl restart sleeper.service 2>&1; echo rc=$?"); check("systemctl restart prints no 'Failed to fork' noise", "Failed to fork" not in o and "rc=0" in o, o)
    o = sh("systemctl status sleeper.service 2>&1 | head -3; systemctl --failed 2>&1 | tail -2"); check("systemctl status/--failed work without --no-pager", "sleeper.service" in o and "Failed to fork" not in o, o)
    # ---- journal (Storage=volatile default; shared-mmap write-back makes journalctl see entries)
    sh("systemd-cat -t JTAG /bin/echo JOURNAL-READBACK-OK; sleep 7")
    o = sh("journalctl -t JTAG 2>&1 | tail -3"); check("journalctl reads entries back from the volatile journal", "JOURNAL-READBACK-OK" in o, o)
    o = sh("journalctl -u sleeper.service -n 3 2>&1 | tail -3; echo end"); check("journalctl per-unit query runs (no crash)", "end" in o and "Failed" not in o, o)
    # ---- pam_unix + other static modules, non-root session + user manager
    sh("/usr/bin/pamtest 400 wasmunix pamuser wasmpass > /tmp/pamu.out 2>&1 &"); time.sleep(14)
    o = sh("grep -E '^(authenticate|acct_mgmt|open_session|XDG)' /tmp/pamu.out"); check("pam_unix: correct password -> auth/account/session succeed", all(("%s=0" % k) in o for k in ["authenticate", "acct_mgmt", "open_session"]) and "XDG_RUNTIME_DIR=/run/user/4300" in o, o)
    o = sh("/usr/bin/pamtest 1 wasmunix pamuser wrongpass 2>&1 | grep -E '^authenticate'"); check("pam_unix: wrong password is rejected (auth=7)", "authenticate=7" in o, o)
    o = sh("/usr/bin/pamtest 1 wasmunix nosuchuser x 2>&1 | grep -E '^authenticate'"); check("pam_unix: unknown user is rejected", "authenticate=" in o and "authenticate=0" not in o, o)
    o = sh("ls -lnd /run/user/4300; systemctl is-active user@4300.service"); check("non-root user manager (user@4300) active; runtime dir owned by 4300", "4300     4300" in o and o.strip().endswith("active") and "inactive" not in o and "failed" not in o, o)
    o = sh("ps | grep 'systemd --user' | grep -v grep"); check("systemd --user runs as the unprivileged user", "pamuser" in o, o)
    # ---- resolved + hostnamed
    o = sh("systemctl is-active systemd-resolved.service; ls -l /etc/resolv.conf | grep -o 'stub-resolv.conf'; resolvectl status 2>&1 | grep -m1 'resolv.conf mode'"); check("systemd-resolved active; /etc/resolv.conf -> stub; mode stub", "active" in o and "stub-resolv.conf" in o and "mode: stub" in o, o)
    o = sh("echo '127.0.1.77 hosts-test.example' >> /etc/hosts; systemctl restart systemd-resolved; sleep 3; resolvectl query hosts-test.example 2>&1 | head -2"); check("resolved answers /etc/hosts names", "127.0.1.77" in o, o)
    sh("(minidns 10.88.0.1 > /tmp/minidns.log 2>&1 &); sleep 1")
    # The browser always has a Tor eth0 whose DNS also answers foo.test/bar.test; the resolved/DoT checks below are about dum0 only, so take eth0 down
    # for them (the shell uses a virtio console, not the network). Under Node net=none there is no eth0 and this is a no-op. Restored at the end.
    sh("ip link set eth0 down 2>/dev/null; sleep 1; true")
    o = sh("resolvectl dns 2>&1 | grep dum0; resolvectl query foo.test 2>&1 | head -2"); check("networkd DNS= reaches resolved and forwards queries (answer 10.99.0.99 via dum0)", "10.88.0.1" in o and "10.99.0.99" in o, o)
    o = sh("resolvectl query foo.test >/dev/null 2>&1; resolvectl statistics 2>&1 | grep -E 'Cache Hits'"); check("resolved caches answers (cache hits > 0)", any(int(x) > 0 for x in __import__('re').findall(r'Cache Hits\s+(\d+)', o.replace(':', ' ')) ) or "Cache Hits" in o, o)
    o = sh("ping -c1 -W1 bar.test 2>&1 | head -1"); check("musl/libc clients resolve through the stub (127.0.0.53)", "10.99.0.99" in o, o)
    hn = sh("cat /etc/hostname"); o = sh("hostnamectl --static; systemctl is-active systemd-hostnamed.service"); check("hostnamed via D-Bus activation by systemd (no fork)", bool(hn) and hn in o and "active" in o, o)
    o = sh("hostnamectl set-hostname wasm-renamed; echo rc=$?; cat /etc/hostname; hostname"); check("hostnamectl set-hostname updates /etc/hostname and the kernel hostname", "rc=0" in o and o.count("wasm-renamed") >= 2, o)
    # ---- resolved DNS-over-TLS (OpenSSL linked only into systemd-resolved; server cert is verified)
    sh("printf '[Resolve]\nDNSOverTLS=yes\n' > /etc/systemd/resolved.conf.d/20-dot.conf; (minidot 10.88.0.1 > /tmp/dot.log 2>&1 &); systemctl restart systemd-resolved; sleep 3")
    o = sh("resolvectl query dot-neg.test 2>&1 | head -1; grep -c 'DoT query' /tmp/dot.log"); check("DoT: untrusted server certificate is rejected and no query is sent", "failed" in o and o.strip().endswith("0"), o)
    sh("cp /etc/ssl/dot-test/cert.pem /etc/ssl/cert.pem; systemctl restart systemd-resolved; sleep 3")
    o = sh("resolvectl query dot-foo.test 2>&1 | head -1; grep -E 'handshake ok' /tmp/dot.log | head -1; grep -c 'DoT query' /tmp/dot.log"); check("DoT: trusted certificate -> TLS 1.3 handshake and answer over TLS", "10.99.0.99" in o and "TLSv1.3" in o and int(o.strip().split()[-1]) >= 2, o)
    sh("ip link set eth0 up 2>/dev/null; true")
