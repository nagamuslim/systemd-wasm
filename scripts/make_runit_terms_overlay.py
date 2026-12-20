#!/usr/bin/env python3
"""make_runit_terms_overlay.py [out.cpio]   (default: extra-runit-terms.cpio, newc, pure Python, reproducible)

Moves the interactive terminals and a syslog daemon from systemd to BusyBox runit (busybox-runit.service, which must be in the image):

  * terms.service is MASKED.  It was a Type=oneshot that sat in multi-user.target's start transaction until every shell was active
    (terms-start.sh ends with `wait`), so a slow phone held up the target for 30-40 s.  systemd now only has to start runsvdir.
  * busybox-runit.service gets a drop-in ExecStartPre=provision-terms: one runit service per existing console /dev/hvc1..hvc7
    (probed once, with a builtin, no process per probe).  runsvdir then starts every shell at the same time and restarts any that exit.
  * OPTIONAL, EXPERIMENTAL (SYSLOGD=1 python3 make_runit_terms_overlay.py): /etc/sv/syslogd, linked into /var/service, runs
    `busybox syslogd -n -O /var/log/messages`.  Off by default because on this kernel it starts, takes over the /dev/log socket and then
    receives nothing (logger -> journald works in the baseline; with this syslogd only its own "started" line is ever written; cause not
    found).  journald already keeps a volatile journal (journald.conf.d/wasm.conf: `Storage=volatile`), so journalctl works without it.
    busybox syslogd has no option for another socket path, so it takes over /dev/log (journald's socket) when enabled.

shell@.service stays in the image (and shell.service stays masked): `systemctl start shell@hvc2` still works if you want a systemd shell.
"""
import os, sys

SYSLOGD = os.environ.get("SYSLOGD", "0") == "1"      # EXPERIMENTAL, off by default: see the note in the docstring

PROVISION = b"""#!/bin/sh
# One runit service per virtio console that exists (hvc1..hvc7).  ExecStartPre of busybox-runit.service, so it runs before runsvdir.
# `true < /dev/hvcN` is a plain builtin: a console that does not exist fails with ENODEV and `continue`s, no subshell, no process.
# hvc0 is the kernel console (output only) and is skipped.
for i in 1 2 3 4 5 6 7; do
  { true < /dev/hvc$i; } 2>/dev/null || continue
  d=/var/service/shell-hvc$i
  [ -d $d ] || mkdir -p $d
  printf '#!/bin/sh\\nexec /usr/lib/runit/shell-run hvc%s\\n' $i > $d/run
  chmod 755 $d/run
done
exit 0
"""

SHELL_RUN = b"""#!/bin/sh
# runit `run` helper: an interactive shell on /dev/$1, the way shell@.service did it (new session, controlling tty, sane termios).
tty=/dev/$1
export PATH=/bin:/sbin:/usr/bin:/usr/sbin HOME=/root TERM=xterm-256color PS1='SD# '
stty sane < $tty 2>/dev/null
# NOT cttyhack: it ignores the tty it is given and re-attaches to the kernel console (hvc0).  After setsid, opening the tty in the new
# session (the redirections of the inner shell) makes it the controlling terminal.
exec setsid /bin/sh -c "exec /bin/sh <$tty >$tty 2>&1"
"""

SYSLOGD_RUN = b"""#!/bin/sh
# BusyBox syslogd in the foreground under runsv; rotates /var/log/messages at 128 KB, keeps 2 old files.  Takes over /dev/log.
exec 2>&1
mkdir -p /var/log
exec /bin/busybox syslogd -n -O /var/log/messages -s 128 -b 2 -S
"""

DROPIN = b"""[Service]
ExecStartPre=/bin/sh /usr/lib/runit/provision-terms
"""


def pad4(n): return (4 - n % 4) % 4


def entry(ino, name, mode, data=b""):
    nm = name.encode() + b"\0"
    nlink = 2 if mode & 0o170000 == 0o040000 else 1
    hdr = "070701" + "".join("%08X" % v for v in (ino, mode, 0, 0, nlink, 0, len(data), 0, 0, 0, 0, len(nm), 0))
    out = hdr.encode() + nm
    out += b"\0" * pad4(len(out)) + data
    out += b"\0" * pad4(len(data))
    return out


D, X, F, L = 0o040755, 0o100755, 0o100644, 0o120777
items = [
    ("etc", D), ("etc/systemd", D), ("etc/systemd/system", D),
    ("etc/systemd/system/terms.service", L, b"/dev/null"),                       # mask: runit owns the terminals now
    ("etc/systemd/system/busybox-runit.service.d", D),
    ("etc/systemd/system/busybox-runit.service.d/terms.conf", F, DROPIN),
    ("usr", D), ("usr/lib", D), ("usr/lib/runit", D),
    ("usr/lib/runit/provision-terms", X, PROVISION),
    ("usr/lib/runit/shell-run", X, SHELL_RUN),
    ("var", D), ("var/service", D),
]
if SYSLOGD:
    items += [("etc/sv", D), ("etc/sv/syslogd", D), ("etc/sv/syslogd/run", X, SYSLOGD_RUN),
              ("var/service/syslogd", L, b"/etc/sv/syslogd")]

blob = b"".join(entry(i + 1, *it) for i, it in enumerate(items)) + entry(0, "TRAILER!!!", 0)
blob += b"\0" * pad4(len(blob))
out = sys.argv[1] if len(sys.argv) > 1 else "extra-runit-terms.cpio"
open(out, "wb").write(blob)
print("wrote", out, len(blob), "bytes", "(with syslogd)" if SYSLOGD else "(no syslogd)")
