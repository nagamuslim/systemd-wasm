import sys, time
sys.path.insert(0, "/home/claude/tests")
from vmdrv import VM
args = ["systemd.log_level=debug", "systemd.log_target=console", "systemd.log_color=0", "systemd.show_status=1"]
vm = VM(initramfs="/initramfs-systemd.cpio", args=args)
try:
    t=time.time()
    while time.time()-t < float(sys.argv[1] if len(sys.argv)>1 else 60):
        time.sleep(2)
        if vm.state in ("failed","crashed","closed"): break
    print("state:", vm.state)
    print("=== early console (tail) ==="); print(vm.early[-1500:])
    print("=== console (tail) ==="); print(vm.out[-5000:])
    if vm.error: print("ERROR:", vm.error)
    for l in vm.console_log()[-6:]: print("browser-log:", l)
finally:
    vm.close()
