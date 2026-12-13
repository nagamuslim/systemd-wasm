import sys, time
sys.path.insert(0, "/home/claude/tests")
from vmdrv import VM
vm = VM(initramfs="/initramfs.cpio")
try:
    ok = vm.wait_for("tombl Linux", timeout=150)
    print("boot:", ok, vm.state, "%.0fs" % (time.time()-vm.t0))
    if ok:
        for cmd, mark in [("ls /proc/sys/fs/inotify; echo M1", "M1"), ("grep -E 'autofs|tmpfs|cgroup2|devtmpfs|ramfs' /proc/filesystems; echo M2", "M2"), ("uname -r; echo M3", "M3")]:
            _, o = vm.run(cmd, mark, 20); print(o.strip())
    if vm.error: print("ERR", vm.error)
finally:
    vm.close()
