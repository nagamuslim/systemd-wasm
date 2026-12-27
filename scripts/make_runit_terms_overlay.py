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

PROVISION = rb"""#!/bin/sh
# One runit service per possible virtio console (hvc1..hvc7).  Only writes files, so it never waits for a console: every /dev/hvcN node
# exists even without a console, so each service probes its own tty in shell-run, all in parallel.
# Start on request: with lowland.terms=N on the kernel command line (the page's choice), only shells 1..N start; the others wait with a
# `down` file until the page asks over hvc0 (see term-control).  Without it every existing console gets a shell, as before.
n=$(sed -n 's/.*lowland\.terms=\([1-7]\).*/\1/p' /proc/cmdline)
for i in 1 2 3 4 5 6 7; do
  d=/var/service/shell-hvc$i
  [ -d $d ] || mkdir -p $d
  printf '#!/bin/sh\nexec /usr/lib/runit/shell-run hvc%s\n' $i > $d/run
  chmod 755 $d/run
  if [ -n "$n" ] && [ $i -gt $n ]; then : > $d/down; fi
done
if [ -n "$n" ]; then
  d=/var/service/term-control
  [ -d $d ] || mkdir -p $d
  printf '#!/bin/sh\nexec /bin/sh /usr/lib/runit/term-control\n' > $d/run
  chmod 755 $d/run
fi
exit 0
"""

CONTROL = rb"""#!/bin/sh
# Reads "start N" / "stop N" (N = 1..7) from the input side of hvc0.  hvc0 shows the kernel log and nobody types on it; only the page writes here.
exec </dev/hvc0
stty -echo
while read -r cmd i; do
  case $i in [1-7]) ;; *) continue ;; esac
  d=/var/service/shell-hvc$i
  case $cmd in
    start) sv up $d ;;
    stop)
      # the shell leads its own session: after stopping it, also kill what it left running (background jobs survive a hangup)
      read -r sid < $d/supervise/pid
      sv -w 2 force-stop $d   # interactive shells ignore TERM, so KILL after 2 s
      [ -n "$sid" ] || continue
      for f in /proc/[0-9]*/stat; do
        { read -r line < $f; } 2>/dev/null || continue
        set -- ${line##*) }                       # state ppid pgrp session ...
        [ "$4" = "$sid" ] && { p=${f%/stat}; kill -9 ${p#/proc/} 2>/dev/null; }
      done ;;
  esac
done
"""

SHELL_RUN = b"""#!/bin/sh
# runit `run` helper: an interactive shell on /dev/$1, the way shell@.service did it (new session, controlling tty, sane termios).
tty=/dev/$1
# No console behind the node: open fails (ENODEV), so take this service down instead of restarting it for ever.
{ true < $tty; } 2>/dev/null || exec sv down "$PWD"
# start in the home directory of whoever this runs as (root -> /root), not in runit's service directory
HOME=$(grep "^$(id -un):" /etc/passwd | cut -d: -f6)
export PATH=/bin:/sbin:/usr/bin:/usr/sbin HOME="${HOME:-/}" TERM=xterm-256color PS1='SD# '
cd "$HOME" 2>/dev/null || cd /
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
    ("etc/systemd/system/busybox-runit.service.d", D),
    ("etc/systemd/system/busybox-runit.service.d/terms.conf", F, DROPIN),
    ("usr", D), ("usr/lib", D), ("usr/lib/runit", D),
    ("usr/lib/runit/provision-terms", X, PROVISION),
    ("usr/lib/runit/shell-run", X, SHELL_RUN),
    ("usr/lib/runit/term-control", X, CONTROL),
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
