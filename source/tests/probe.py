"""probe.py CMD...: boot INITRAMFS, run commands (echo off), wait, dump all console output produced after boot-settle."""
import sys, os, time, re
sys.path.insert(0, "/home/claude/tests")
from vmdrv import VM
ANSI = re.compile(r"\x1b\[[0-9;:?]*[a-zA-Z]|\x1b[PX^_].*?\x1b\\|\x1b\][^\x07]*\x07")
clean = lambda s: ANSI.sub("", s).replace("\r", "")
vm = VM(initramfs=os.environ.get("INITRAMFS", "/initramfs-systemd2.cpio"), args=["systemd.log_level=warning", "systemd.log_target=kmsg", "systemd.show_status=0"])
try:
    t = time.time()
    while time.time()-t < 90 and "SD#" not in vm.out and vm.state in ("booting", "running"): time.sleep(1)
    time.sleep(float(os.environ.get("SETTLE", "6")))
    vm.send("stty -echo\n"); time.sleep(1)
    n = len(vm.out)
    for c in sys.argv[1:]:
        vm.send(c + "\n"); time.sleep(float(os.environ.get("GAP", "2")))
    time.sleep(2)
    print(clean(vm.out[n:]).strip())
    if vm.error: print("VMERR", vm.error[:300])
finally:
    vm.close()
