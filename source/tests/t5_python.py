import sys, time, re
sys.path.insert(0, "/home/claude/tests")
from vmdrv import VM
ANSI = re.compile(r"\x1b\[[0-9;:?]*[a-zA-Z]|\x1b[PX^_].*?\x1b\\|\x1b\][^\x07]*\x07")
clean = lambda s: ANSI.sub("", s).replace("\r", "")
vm = VM(initramfs="/initramfs-systemd-py.cpio", args=["systemd.log_level=warning", "systemd.log_target=kmsg", "systemd.show_status=0"])
try:
    t=time.time()
    while time.time()-t<150 and "SD#" not in vm.out and vm.state in ("booting","running"): time.sleep(1)
    time.sleep(8)
    o=clean(vm.out)
    print("state:", vm.state, "| prompt:", "SD#" in o, "| %.0fs"%(time.time()-t))
    print("PY marker seen:", "PY-SERVICE" in o)
    print([l for l in o.split("\n") if "PY-SERVICE" in l or "Traceback" in l or "Error" in l][:6])
    if "SD#" in vm.out:
        vm.send("stty -echo; systemctl --no-pager --no-ask-password show -p Result,ExecMainStatus,ActiveState py.service; echo DONE$((1+1))\n"); vm.wait_for("DONE2", 20)
        print(clean(vm.out).split("stty -echo")[-1][-400:])
    if vm.error: print("ERR", vm.error[:300])
finally:
    vm.close()
