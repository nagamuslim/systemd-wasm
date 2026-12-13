import sys, time, re
sys.path.insert(0, "/home/claude/tests")
from vmdrv import VM
ANSI = re.compile(r"\x1b\[[0-9;:?]*[a-zA-Z]|\x1b[PX^_].*?\x1b\\|\x1b\][^\x07]*\x07")
def clean(s): return ANSI.sub("", s).replace("\r", "")
cmds = sys.argv[1:] or ["echo ALIVE"]
vm = VM(initramfs=__import__("os").environ.get("INITRAMFS","/initramfs-systemd.cpio"), args=["systemd.log_level=info", "systemd.log_target=kmsg", "systemd.show_status=0"])
try:
    t=time.time()
    while time.time()-t<90 and "SD#" not in vm.out and vm.state in ("booting","running"): time.sleep(1)
    print("state:", vm.state, "| shell prompt seen:", "SD#" in vm.out, "| %.0fs" % (time.time()-t))
    if vm.state=="running" and "SD#" in vm.out:
        for i,c in enumerate(cmds):
            tag="END%d"%i; n=len(vm.out); vm.send(c+"; echo "+tag+"\n")
            vm.wait_for(tag+"\r", 30) or vm.wait_for(tag, 30)
            print("$ "+c); print(clean(vm.out[n:]).replace(c+"; echo "+tag,"").replace(tag,"").strip()[:1800])
    else:
        print(clean(vm.out)[-2500:])
    if vm.error: print("ERROR:", vm.error[:600])
finally:
    vm.close()
