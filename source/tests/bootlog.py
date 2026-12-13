import sys, os, time, re
sys.path.insert(0, "/home/claude/tests")
from vmdrv import VM
ANSI = re.compile(r"\x1b\[[0-9;:?]*[a-zA-Z]|\x1b[PX^_].*?\x1b\\|\x1b\][^\x07]*\x07")
vm = VM(initramfs=os.environ.get("INITRAMFS", "/initramfs-systemd2.cpio"), args=os.environ.get("ARGS", "systemd.log_level=warning systemd.log_target=kmsg systemd.show_status=0").split())
try:
    time.sleep(float(os.environ.get("WAIT", "14")))
    o = ANSI.sub("", vm.out).replace("\r", "")
    pat = sys.argv[1] if len(sys.argv) > 1 else "."
    print("\n".join(l for l in o.split("\n") if re.search(pat, l)))
finally:
    vm.close()
