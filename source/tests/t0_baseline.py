import sys, time
sys.path.insert(0, "/home/claude/tests")
from vmdrv import VM
vm = VM(initramfs="/initramfs.cpio")
try:
    ok = vm.wait_for("tombl Linux", timeout=150)
    print("boot banner seen:", ok, "state:", vm.state, "after %.0fs" % (time.time()-vm.t0))
    print("---- console ----"); print(vm.out[-1500:])
    if vm.error: print("ERROR:", vm.error)
    if ok:
        vm.run("uname -a; cat /proc/cgroups | head -3", "cpuset", 20)
        print(vm.out[-600:])
finally:
    for l in vm.console_log()[-8:]: print("browser-log:", l)
    vm.close()
