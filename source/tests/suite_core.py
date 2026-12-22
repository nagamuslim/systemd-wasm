"""Core checks, no fixtures: kernel, PID 1, core daemons, service lifecycle.  The lifecycle part is ported from t4_suite.py;
t7 does NOT cover it (daemon-reload, runtime units, Restart=on-failure/NRestarts, kill, cgroups).
run(sh, check) -- the same interface as extras_checks.run."""
import re
SC = "systemctl --no-pager --no-ask-password "
UD = "/etc/systemd/system"

import os, re as _re
def _expected_version():
    """systemd version the image must report: SYSTEMD_VERSION env, else the tag Renovate keeps in source/build/SYSTEMD_TAG."""
    if os.environ.get("SYSTEMD_VERSION"): return os.environ["SYSTEMD_VERSION"]
    m = _re.search(r'v([0-9.]+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "SYSTEMD_TAG")).read())
    return m.group(1) if m else "262.2"
EXPECT = _expected_version()
def last(o):
    # NOT o.endswith("active"): "inactive" ends with "active"
    return o.strip().split("\n")[-1].strip() if o.strip() else ""

def unit(name, body):
    """create a unit file at runtime (shell-safe: body goes through a quoted heredoc)"""
    return "cat > %s/%s <<'UEOF'\n%sUEOF\n%sdaemon-reload\n" % (UD, name, body, SC)

def run(sh, check):
    o = sh("uname -r"); check("kernel release 7.1.5", o == "7.1.5", o)
    o = sh("cat /proc/1/cgroup; readlink /proc/1/exe"); check("PID 1 is systemd in /init.scope", "0::/init.scope" in o and "systemd" in o, o)
    o = sh(SC + "is-system-running"); check("is-system-running", last(o) == "running", o + " | " + sh(SC + "--failed --no-legend"))
    o = sh(SC + "--failed --no-legend | wc -l"); check("no failed units", o == "0", o)
    for u in ("systemd-journald", "dbus", "systemd-logind", "systemd-networkd"):
        o = sh(SC + "is-active %s.service" % u); check("%s active" % u, last(o) == "active", o)
    o = sh("loginctl --no-pager list-seats"); check("loginctl lists seat0", "seat0" in o, o)
    o = sh("systemd-cat -t PYCORE /bin/echo CAT_OK; echo rc=$?"); check("systemd-cat", "rc=0" in o, o)
    o = sh("systemd-run --no-ask-password --wait --collect -p Environment=PATH=/bin /bin/true 2>&1; echo rc=$?")
    check("systemd-run transient unit succeeds", "result: success" in o and "rc=0" in o, o)
    o = sh("systemd-run --no-ask-password --wait --collect -p Environment=PATH=/bin /bin/false 2>&1; echo rc=$?")
    check("systemd-run failing unit is reported", "result: exit-code" in o and "rc=1" in o, o)
    o = sh("systemctl --version | head -1"); check("systemctl --version is %s" % EXPECT, EXPECT in o, o)
    # ---- service lifecycle (from t4_suite.py)
    o = sh(unit("nc-sleeper.service", "[Service]\nExecStart=/bin/sleep 3600\n") + SC + "start nc-sleeper.service; " + SC + "is-active nc-sleeper.service")
    check("runtime unit: daemon-reload + start -> active", last(o) == "active", o)
    o = sh("cat /proc/$(%sshow -p MainPID --value nc-sleeper.service)/cgroup" % SC); check("service process is in its own cgroup", "/system.slice/nc-sleeper.service" in o, o)
    o = sh(SC + "show -p ControlGroup,MemoryCurrent nc-sleeper.service"); check("cgroup memory accounting readable", "MemoryCurrent=" in o and "ControlGroup=/system.slice/nc-sleeper.service" in o, o)
    o = sh(SC + "list-units --type=service --no-legend"); check("list-units sees running services", "systemd-journald.service" in o and "nc-sleeper.service" in o, o)
    o = sh(SC + "stop nc-sleeper.service; " + SC + "is-active nc-sleeper.service"); check("stop -> inactive", last(o) == "inactive", o)
    o = sh(SC + "start nc-sleeper.service; " + SC + "is-active nc-sleeper.service"); check("start again -> active (re-spawn through the executor)", last(o) == "active", o)
    o = sh(SC + "kill -s SIGTERM nc-sleeper.service; sleep 1; " + SC + "is-active nc-sleeper.service"); check("systemctl kill SIGTERM ends the service", last(o) != "active", o)
    o = sh(unit("nc-rt.service", "[Service]\nType=oneshot\nExecStart=/bin/echo RUNTIME-UNIT-RAN\nStandardOutput=tty\nTTYPath=/dev/console\n")
           + SC + "start nc-rt.service; " + SC + "show -p Result,ExecMainStatus nc-rt.service")
    check("oneshot unit created at runtime: Result=success", "Result=success" in o and "ExecMainStatus=0" in o, o)
    o = sh("printf 'exit 3\\n' > /tmp/fail.sh; " + unit("nc-rs.service", "[Service]\nExecStart=/bin/sh /tmp/fail.sh\nRestart=on-failure\nRestartSec=100ms\n")
           + SC + "start --no-block nc-rs.service; sleep 3; " + SC + "show -p NRestarts nc-rs.service; " + SC + "stop nc-rs.service")
    m = re.search(r"NRestarts=(\d+)", o); check("Restart=on-failure restarts a failing service (timer driven)", bool(m) and int(m.group(1)) >= 2, o)
    # negative control for last(): a stopped unit must not look active
    check("self-test: last('inactive') != 'active'", last("inactive") != "active")
