import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmdrv import VM
for ext in sys.argv[1:]:
    path = "/initramfs-systemd2.cpio" + ext
    vm = VM(initramfs=path, args=["systemd.log_level=warning", "systemd.log_target=kmsg", "systemd.show_status=0"])
    try:
        t = time.time(); ok = False
        while time.time() - t < 150 and vm.state in ("booting", "running"):
            if "SD#" in vm.out: ok = True; break
            time.sleep(1)
        print("%-6s %s  to-shell %.0fs  state=%s %s" % (ext or "raw", "BOOT-OK " if ok else "BOOT-FAIL", time.time() - t, vm.state, (vm.error or "")[:120]))
    finally:
        vm.close()
