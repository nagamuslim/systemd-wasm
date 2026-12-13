#!/usr/bin/env python3
# Writes extra-terms-kc.cpio (newc): the "kernel console" layout. hvc0 is the kernel console (host side: Debug > Kernel, output only),
# the shells run on hvc1..hvc7 (probed by terms-start.sh). The image's shell.service runs on /dev/console = hvc0, so it is masked.
# v3: terms-start.sh RETRIES `systemctl start`. With v1, when PID 1 was busy during a heavy 8-vCPU boot, systemctl failed once with
# "Socket not connected" and that tab never got a shell. (v2, ExecCondition, was rejected: the unit's tty stdin makes the condition itself
# fail with "No such device" for consoles that do not exist, which is noisy.)  Pure Python, no cpio binary.  Usage: python make_terms_kc_overlay.py [out.cpio]
import sys, time

TERMS_SERVICE = b"""[Unit]
Description=Start a shell on every extra virtio console
After=basic.target
[Service]
Type=oneshot
TimeoutStartSec=infinity
Environment=PATH=/bin:/sbin:/usr/bin:/usr/sbin
ExecStart=/bin/sh /usr/lib/terms-start.sh
"""
SHELL_AT = b"""[Unit]
Description=Shell on /dev/%I
StartLimitIntervalSec=0
[Service]
Type=simple
ExecStart=/bin/sh
Environment=PATH=/bin:/sbin:/usr/bin:/usr/sbin HOME=/root TERM=xterm-256color "PS1=SD# "
StandardInput=tty-force
StandardOutput=tty
StandardError=tty
TTYPath=/dev/%I
TTYReset=yes
Restart=always
RestartSec=0.3
"""
TERMS_START = b"""# one background loop per existing console: ask systemd to start the shell, retry for up to ~2 minutes if systemd does not answer yet
for i in 1 2 3 4 5 6 7; do
  ( : < /dev/hvc$i ) 2>/dev/null || continue
  (
    n=0
    while [ $n -lt 40 ]; do
      if systemctl start --no-block shell@hvc$i.service 2>/dev/null; then
        s=$(systemctl is-active shell@hvc$i.service 2>/dev/null)
        [ "$s" = active ] || [ "$s" = activating ] && exit 0
      fi
      n=$((n + 1)); sleep 3
    done
    echo "terms-start: could not start shell@hvc$i.service after $n tries" > /dev/kmsg
  ) &
done
wait
"""

def pad4(n): return (4 - n % 4) % 4
def entry(ino, name, mode, data=b""):
    nm = name.encode() + b"\0"
    nlink = 2 if mode & 0o170000 == 0o040000 else 1
    hdr = "070701" + "".join("%08X" % v for v in (ino, mode, 0, 0, nlink, int(time.time()), len(data), 0, 0, 0, 0, len(nm), 0))
    out = hdr.encode() + nm; out += b"\0" * pad4(len(out)); out += data; out += b"\0" * pad4(len(data))
    return out

D, F, L = 0o040755, 0o100644, 0o120777
items = [("etc", D), ("etc/systemd", D), ("etc/systemd/system", D), ("etc/systemd/system/multi-user.target.wants", D),
         ("etc/systemd/system/multi-user.target.wants/terms.service", L, b"/etc/systemd/system/terms.service"),
         ("etc/systemd/system/terms.service", F, TERMS_SERVICE), ("etc/systemd/system/shell@.service", F, SHELL_AT),
         ("etc/systemd/system/shell.service", L, b"/dev/null"),            # mask: it would run on the kernel console
         ("usr", D), ("usr/lib", D), ("usr/lib/terms-start.sh", F, TERMS_START)]
blob = b"".join(entry(i + 1, *it) for i, it in enumerate(items)) + entry(0, "TRAILER!!!", 0)
blob += b"\0" * pad4(len(blob))
out = sys.argv[1] if len(sys.argv) > 1 else "extra-terms-kc.cpio"
open(out, "wb").write(blob); print("wrote", out, len(blob), "bytes")
