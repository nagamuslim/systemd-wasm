#!/usr/bin/env python3
"""make_extras_overlays.py --extras DIR --busybox FILE --systemd-src DIR --out inputs/  [--zoneinfo /usr/share/zoneinfo]
Packs the two optional overlays that build_base.py merges into initramfs-systemd3:
  inputs/extra-sdextras.cpio.xz       the extra systemd programs (source/build/build-extras.sh), D-Bus policy, tzdata, helper files
  inputs/extra-busybox-runit.cpio.xz  BusyBox with runsv/runsvdir/svlogd (source/build/build-busybox-runit.sh) + the runit-run style unit
All entries are root-owned. The tzdata is copied from the build machine (arch-independent data, public domain)."""
import argparse, lzma, os, stat, subprocess

def node(mode, data=b''): return dict(mode=mode, uid=0, gid=0, data=data, rmaj=0, rmin=0)

def write(E):
    out = bytearray()
    def one(ino, n, e):
        nm = n.encode() + b'\0'
        f = [ino, e['mode'], e['uid'], e['gid'], 1, 0, len(e['data']), 0, 0, e['rmaj'], e['rmin'], len(nm), 0]
        out.extend(b'070701' + b''.join(b'%08X' % x for x in f) + nm); out.extend(b'\0' * (-len(out) % 4))
        out.extend(e['data']); out.extend(b'\0' * (-len(out) % 4))
    for i, (n, e) in enumerate(sorted(E.items()), 1): one(i, n, e)
    one(0, 'TRAILER!!!', node(0))
    return bytes(out)

class Overlay(dict):
    def parents(self, n):
        p = n.split('/')
        for i in range(1, len(p)): self.setdefault('/'.join(p[:i]), node(stat.S_IFDIR | 0o755))
    def file(self, n, data, mode=0o644): self.parents(n); self[n] = node(stat.S_IFREG | mode, data)
    def link(self, n, target): self.parents(n); self[n] = node(stat.S_IFLNK | 0o777, target.encode())
    def dir(self, n): self.parents(n + '/x')
    def tree(self, top, exec_prefixes=()):
        for path, dirs, files in os.walk(top):
            for f in files:
                full = os.path.join(path, f); n = os.path.relpath(full, top)
                self.file(n, open(full, 'rb').read(), 0o755 if n.startswith(tuple(exec_prefixes)) else 0o644)

def save(ov, path):
    open(path, 'wb').write(lzma.compress(write(ov), check=lzma.CHECK_CRC32, preset=9 | lzma.PRESET_EXTREME))
    print(path, os.path.getsize(path), 'bytes,', len(ov), 'entries')

ap = argparse.ArgumentParser()
ap.add_argument('--extras', required=True); ap.add_argument('--busybox', required=True); ap.add_argument('--systemd-src', required=True)
ap.add_argument('--out', required=True); ap.add_argument('--zoneinfo', default='/usr/share/zoneinfo')
a = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__)); files = f'{here}/../source/build/extras'
rd = lambda p: open(p, 'rb').read()

S = Overlay()
for n in 'busctl oomctl localectl systemd-cgls systemd-cgtop systemd-path systemd-socket-activate timedatectl userdbctl'.split():
    S.file(f'usr/bin/{n}', rd(f'{a.extras}/{n}'), 0o755)
for n in 'oomd localed timedated timesyncd userdbd userwork time-wait-sync xdg-autostart-condition'.split():
    S.file(f'usr/lib/systemd/systemd-{n}', rd(f'{a.extras}/systemd-{n}'), 0o755)
# PID 1 here cannot fork, so it cannot run generators (and any generator in user-generators/ makes user@N fail to start):
# keep the XDG autostart generator out of the generator directories and run it from the sd-xdg-autostart user unit
S.file('usr/lib/sd-extras/xdg-autostart-generator', rd(f'{a.extras}/systemd-xdg-autostart-generator'), 0o755)
S.tree(f'{files}/files')
for src, svc in (('locale/org.freedesktop.locale1', 'systemd-localed'), ('timedate/org.freedesktop.timedate1', 'systemd-timedated'),
                 ('oom/org.freedesktop.oom1', 'systemd-oomd'), ('timesync/org.freedesktop.timesync1', 'systemd-timesyncd')):
    name = os.path.basename(src)
    S.file(f'usr/share/dbus-1/system.d/{name}.conf', rd(f'{a.systemd_src}/src/{src}.conf'))
    if os.path.exists(f'{a.systemd_src}/src/{src}.service'): S.file(f'usr/share/dbus-1/system-services/{name}.service', rd(f'{a.systemd_src}/src/{src}.service'))
    S.link(f'usr/lib/systemd/system/dbus-org.freedesktop.{name.split(".")[-1]}.service', f'{svc}.service')
for n in ('kbd-model-map', 'language-fallback-map'): S.file(f'usr/share/systemd/{n}', rd(f'{a.systemd_src}/src/locale/{n}'))
for path, dirs, fs in os.walk(a.zoneinfo):
    if os.path.relpath(path, a.zoneinfo).split('/')[0] in ('right', 'posix'): continue
    for f in fs:
        full = os.path.join(path, f)
        rel = 'usr/share/zoneinfo/' + os.path.relpath(full, a.zoneinfo)
        if os.path.islink(full): S.link(rel, os.readlink(full))
        else: S.file(rel, rd(full))
save(S, f'{a.out}/extra-sdextras.cpio.xz')

R = Overlay()
R.file('bin/busybox', rd(a.busybox), 0o755)
for n in ('runsv', 'runsvdir', 'svlogd'): R.link(f'usr/bin/{n}', '/bin/busybox')   # same form as the existing usr/bin/sv link
R.tree(f'{files}/files-runit', exec_prefixes=('etc/runit/', 'usr/lib/runit/'))
for d in ('etc/sv', 'var/service'): R.parents(d + '/x')
save(R, f'{a.out}/extra-busybox-runit.cpio.xz')
