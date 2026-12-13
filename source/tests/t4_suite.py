"""End-to-end checks of systemd v262.2 (PID 1) on the tombl wasm kernel, driven through headless Chromium (Selenium)."""
import sys, time, re, json
sys.path.insert(0, "/home/claude/tests")
from vmdrv import VM
ANSI = re.compile(r"\x1b\[[0-9;:?]*[a-zA-Z]|\x1b[PX^_].*?\x1b\\|\x1b\][^\x07]*\x07")
clean = lambda s: ANSI.sub("", s).replace("\r", "")
vm = VM(initramfs="/initramfs-systemd.cpio", args=["systemd.log_level=warning", "systemd.log_target=kmsg", "systemd.show_status=0"])
results = []
_seq = [0]
def sh(cmd, timeout=30):
    _seq[0] += 1; n = len(vm.out); tag = "MK%d_" % _seq[0]
    vm.send(cmd + "\necho " + tag + "$((1+1))\n")
    vm.wait_for(tag + "2", timeout)
    o = clean(vm.out[n:])
    o = o.split(tag + "2")[0]
    return o.replace("SD#", "").strip()
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + ((" :: " + detail[:160].replace("\n", " | ")) if detail and not ok else ""))
try:
    t = time.time()
    while time.time() - t < 90 and "SD#" not in vm.out and vm.state in ("booting", "running"): time.sleep(1)
    check("kernel boots and PID1 starts the debug shell service", "SD#" in vm.out and vm.state == "running", vm.state)
    sh("stty -echo; echo 1 > /proc/sys/kernel/printk; alias systemctl='systemctl --no-pager --no-ask-password'")
    boot_log = clean(vm.out)
    check("hello.service oneshot output reached the console", "HELLO-FROM-UNIT" in boot_log)
    o = sh("systemctl --no-pager --no-ask-password --version --no-pager | head -1"); check("systemctl --no-pager --no-ask-password talks to PID1 (version line)", "262.2" in o, o)
    o = sh("cat /proc/1/comm; cat /proc/1/cgroup"); check("PID1 is systemd in /init.scope", "init.scope" in o, o)
    o = sh("systemctl --no-pager --no-ask-password is-active hello.service sleeper.service shell.service default.target"); check("4 units active", o.split() [-4:] == ["active"]*4, o)
    o = sh("cat /proc/$(pidof sleep)/cgroup"); check("service process is in its own cgroup", "/system.slice/sleeper.service" in o, o)
    o = sh("systemctl --no-pager --no-ask-password stop sleeper.service --no-pager; systemctl --no-pager --no-ask-password is-active sleeper.service"); check("stop service -> inactive", o.strip().endswith("inactive"), o)
    o = sh("systemctl --no-pager --no-ask-password start sleeper.service --no-pager; systemctl --no-pager --no-ask-password is-active sleeper.service"); check("start service again -> active (re-spawn via executor)", o.strip().endswith("active") and "inactive" not in o.split()[-1], o)
    sh("printf '[Service]\\nType=oneshot\\nExecStart=/bin/echo RUNTIME-UNIT-RAN\\nStandardOutput=tty\\nTTYPath=/dev/console\\n' > /etc/systemd/system/rt.service; systemctl --no-pager --no-ask-password daemon-reload --no-pager")
    o = sh("systemctl --no-pager --no-ask-password start rt.service --no-pager; systemctl --no-pager --no-ask-password show -p Result,ExecMainStatus --no-pager rt.service")
    check("unit created at runtime + daemon-reload + oneshot run", "Result=success" in o and "ExecMainStatus=0" in o, o)
    sh("printf '[Service]\\nExecStart=/bin/sh -c \"exit 3\"\\nRestart=on-failure\\nRestartSec=100ms\\n' > /etc/systemd/system/rs.service; systemctl --no-pager --no-ask-password daemon-reload --no-pager; systemctl --no-pager --no-ask-password start rs.service --no-pager")
    time.sleep(3); o = sh("systemctl --no-pager --no-ask-password show -p NRestarts --no-pager rs.service"); m = re.search(r"NRestarts=(\d+)", o)
    check("Restart=on-failure restarts a failing service (timer-driven)", m and int(m.group(1)) >= 2, o)
    sh("systemctl --no-pager --no-ask-password stop rs.service --no-pager")
    o = sh("systemctl --no-pager --no-ask-password kill -s SIGTERM sleeper.service --no-pager; sleep 1; systemctl --no-pager --no-ask-password is-active sleeper.service"); check("systemctl --no-pager --no-ask-password kill terminates service", "inactive" in o or "failed" in o, o)
    o = sh("systemctl --no-pager --no-ask-password list-units --type=service --no-legend --no-pager | head -8"); check("list-units works (sd-bus method call round trip)", "shell.service" in o, o)
    o = sh("systemctl --no-pager --no-ask-password show -p ControlGroup,MemoryCurrent --no-pager shell.service"); check("cgroup memory accounting readable", "MemoryCurrent=" in o and "ControlGroup=/system.slice/shell.service" in o, o)
finally:
    if vm.error: print("VM ERROR:", vm.error[:400])
    vm.close()
p = sum(1 for _, ok, _ in results if ok); print("\nSUMMARY: %d/%d passed" % (p, len(results)))
json.dump(results, open("/home/claude/tests/last_results.json", "w"), indent=1)
