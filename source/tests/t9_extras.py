"""BusyBox runit (runsv/runsvdir/svlogd + busybox-runit.service) and the extra systemd programs, on initramfs-systemd3 built with the
extras (scripts/build_base.py + inputs/extra-sdextras.cpio.xz + inputs/extra-busybox-runit.cpio.xz). Browser version, same driver as t7_suite.py.
Node version (no browser): t9_extras_node.py WEBDIR. UNTESTED in the browser harness: the checks were run with the Node runtime."""
import sys, time, re, json, os
sys.path.insert(0, "/home/claude/tests"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmdrv import VM
import extras_checks
ANSI = re.compile(r"\x1b\[[0-9;:?]*[a-zA-Z]|\x1b[PX^_].*?\x1b\\|\x1b\][^\x07]*\x07")
clean = lambda s: ANSI.sub("", s).replace("\r", "")
vm = VM(initramfs="/initramfs-systemd3.cpio", args=["systemd.log_level=warning", "systemd.log_target=kmsg", "systemd.show_status=0"])
results = []; _seq = [0]
def sh(cmd, timeout=30):
    _seq[0] += 1; n = len(vm.out); tag = "MK%d_" % _seq[0]
    vm.send(cmd + "\necho " + tag + "$((1+1))\n"); vm.wait_for(tag + "2", timeout)
    return clean(vm.out[n:]).split(tag + "2")[0].replace("SD#", "").strip()
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + ((" :: " + detail[:200].replace("\n", " | ")) if detail and not ok else ""))
try:
    t = time.time()
    while time.time() - t < 120 and "SD#" not in vm.out and vm.state in ("booting", "running"): time.sleep(1)
    time.sleep(10); sh("stty -echo; echo 1 > /proc/sys/kernel/printk")
    extras_checks.run(sh, check, net=False)   # the NTP check needs a NIC; run t9_extras_node.py with net=host for it
finally:
    if vm.error: print("VM ERROR:", vm.error[:300])
    vm.close()
p = sum(1 for _, ok, _ in results if ok); print("\nSUMMARY: %d/%d passed" % (p, len(results)))
json.dump(results, open("/home/claude/tests/last_results_t9.json", "w"), indent=1)
