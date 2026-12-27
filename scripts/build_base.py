#!/usr/bin/env python3
"""build_base.py [ROOT] [--no-extras] [--runit-terms]  rebuilds web/initramfs-systemd3.cpio.xz and overlays from source/images + inputs/
(--no-extras skips inputs/extra-sdextras.cpio.xz and inputs/extra-busybox-runit.cpio.xz, see scripts/make_extras_overlays.py;
 --runit-terms runs the terminals on BusyBox runit instead of terms.service, see scripts/make_runit_terms_overlay.py; needs the extras)"""
import lzma, os, stat, subprocess, sys

def read(path):
    d = open(path, 'rb').read()
    if path.endswith('.xz'): d = lzma.decompress(d)
    o, E = 0, {}
    while o + 110 <= len(d):
        if d[o:o+6] != b'070701': o += 1; continue
        h = [int(d[o+6+i*8:o+14+i*8], 16) for i in range(13)]
        n = d[o+110:o+110+h[11]-1].decode(); s = (o+110+h[11]+3) & ~3
        if n != 'TRAILER!!!':
            E[n] = dict(mode=h[1], uid=h[2], gid=h[3], data=d[s:s+h[6]], rmaj=h[9], rmin=h[10])
        o = (s+h[6]+3) & ~3
    return E

def write(E):
    out = bytearray()
    def one(ino, n, e):
        nm = n.encode() + b'\0'
        f = [ino, e['mode'], e['uid'], e['gid'], 1, 0, len(e['data']), 0, 0, e['rmaj'], e['rmin'], len(nm), 0]
        out.extend(b'070701' + b''.join(b'%08X' % x for x in f) + nm); out.extend(b'\0' * (-len(out) % 4))
        out.extend(e['data']); out.extend(b'\0' * (-len(out) % 4))
    for i, (n, e) in enumerate(sorted(E.items()), 1): one(i, n, e)
    one(0, 'TRAILER!!!', node(0, b''))
    return bytes(out)

def node(mode, data, uid=0, gid=0):
    return dict(mode=mode, uid=uid, gid=gid, data=data, rmaj=0, rmin=0)

args = [a for a in sys.argv[1:] if not a.startswith('--')]
root = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
src, out, doas = f'{root}/inputs', f'{root}/web', f'{root}/scripts/doas.wasm'
B = read(f'{root}/source/images/initramfs-systemd2.cpio.xz')

# 1. delete test fixtures (kept in extra-testfixtures.cpio so tests/suite_t7.py's files are still available)
T = {}
fixtures = ['hello.service', 'jtest.service', 'sleeper.service']
drop = [f'etc/systemd/system/{u}' for u in fixtures] + [f'etc/systemd/system/multi-user.target.wants/{u}' for u in fixtures]
drop += ['etc/systemd/network/' + n for n in ('10-veth0.netdev', '20-veth0.network', '21-veth1.network', '30-dum0.netdev', '31-dum0.network')]
drop += ['usr/bin/minidot', 'usr/bin/pamtest', 'etc/ssl/dot-test', 'etc/pam.d/wasmtest', 'etc/pam.d/wasmunix',
         'etc/pam.d/group.extra', 'etc/pam.d/passwd.extra', 'etc/pam.d/shadow.extra',
         'etc/sysusers.d/wasm-test.conf', 'etc/tmpfiles.d/wasm-test.conf', 'var/lib/confexts/cfg', 'var/lib/extensions/hello']
for d in drop:
    hit = [n for n in B if n == d or n.startswith(d + '/')]
    assert hit, f'not found in base: {d}'
    for n in hit: T[n] = B.pop(n)
test_users = {f: [l for l in B[f'etc/{f}']['data'].decode().splitlines() if l.startswith('pamuser:')] for f in ('passwd', 'group', 'shadow')}

# 2. bake in curl/openssl/apk/CA store, terminals and sysext helpers (repo address and key stay outside)
def tree(top):   # plain files in the repo -> cpio entries (root-owned; bin/ is executable)
    E = {}
    for path, dirs, files in os.walk(top):
        for f in dirs + files:
            full = os.path.join(path, f); n = os.path.relpath(full, top)
            if f == '.gitkeep': continue
            if f in dirs: E[n] = node(stat.S_IFDIR | 0o755, b'')
            else: E[n] = node(stat.S_IFREG | (0o755 if n.startswith('bin/') else 0o644), open(full, 'rb').read())
    return E

overlays = [read(f'{src}/extra-net.cpio.xz'), read(f'{src}/extra-terms-kc.cpio'),
            tree(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sysext'))]
for overlay in overlays:
    for n, e in overlay.items():
        if n == 'etc/apk/repositories': continue
        if stat.S_ISDIR(e['mode']) and n in B: continue
        B[n] = e

# 2b. optional extras: more systemd programs, and BusyBox with runsv/runsvdir/svlogd + a runit-run style supervisor unit
extras = [f'{src}/extra-sdextras.cpio.xz', f'{src}/extra-busybox-runit.cpio.xz']
if '--no-extras' not in sys.argv and all(os.path.exists(p) for p in extras):
    for p in extras:
        for n, e in read(p).items():
            if stat.S_ISDIR(e['mode']) and n in B: continue
            B[n] = e   # replaces /bin/busybox, adds programs, units, D-Bus policy, tzdata
    # mk-sdroot2.sh masks these daemons as "not part of the port" (MASK-UNBUILT); the extras provide them
    for u in ('systemd-oomd.service', 'systemd-oomd.socket', 'systemd-timesyncd.service', 'systemd-time-wait-sync.service',
              'systemd-userdbd.service', 'systemd-userdbd.socket'):
        assert B.pop(f'etc/systemd/system/{u}')['data'] == b'/dev/null', u
    # same links `systemctl enable` makes from each unit's [Install] section (time-wait-sync stays off, like upstream's default)
    for want, u in (('multi-user', 'systemd-oomd.service'), ('sockets', 'systemd-oomd.socket'), ('sysinit', 'systemd-timesyncd.service'),
                    ('sockets', 'systemd-userdbd.socket'), ('multi-user', 'busybox-runit.service')):
        B[f'etc/systemd/system/{want}.target.wants/{u}'] = node(stat.S_IFLNK | 0o777, f'/usr/lib/systemd/system/{u}'.encode())
    # still masked on purpose: systemd-homed (not built: needs libcrypt/openssl/fdisk/cryptsetup) and systemd-modules-load (no module support)
    for u in ('systemd-homed.service', 'systemd-modules-load.service'): assert u in B or f'etc/systemd/system/{u}' in B

# 2c. optional (--runit-terms, needs the runit extras above): shells on /dev/hvc1.. under runsvdir, terms.service masked
if '--runit-terms' in sys.argv:
    assert '--no-extras' not in sys.argv and 'etc/systemd/system/multi-user.target.wants/busybox-runit.service' in B, '--runit-terms needs the runit extras'
    rt = f'{src}/extra-runit-terms.cpio'
    subprocess.check_call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_runit_terms_overlay.py'), rt])
    for n, e in read(rt).items():
        if stat.S_ISDIR(e['mode']) and n in B: continue
        B[n] = e
    # runit owns the terminals, so terms.service (and the helper only it uses) are REMOVED from this image rather than masked: the base is built right
    # here, nothing has to be overridden, and nothing else references them (shell@.service stays for `systemctl start shell@hvcN`).
    for n in ('etc/systemd/system/terms.service', 'etc/systemd/system/multi-user.target.wants/terms.service', 'usr/lib/terms-start.sh'):
        B.pop(n, None)

# 2d. --dbus-broker: dbus-broker replaces dbus-daemon (dbus.socket and the policy files stay). The broker itself is not committed here:
#     ci-build-binaries.sh builds it from the distro recipe and ci-build-variants.sh adds it with swap_binaries.py --add.
BROKER = '--dbus-broker' in sys.argv
if BROKER:
    assert B.pop('usr/bin/dbus-daemon', None), 'dbus-daemon not in base'

# 2e. terminals of the default variant start in the user's home directory, not in /
for n in ('usr/lib/systemd/system/shell@.service', 'etc/systemd/system/shell@.service'):
    if n in B:
        d = B[n]['data']
        assert b'[Service]\n' in d
        B[n] = dict(B[n], data=d.replace(b'[Service]\n', b'[Service]\nWorkingDirectory=-~\n', 1))

# 3. users
def lines(n): return [l for l in B[n]['data'].decode().splitlines() if l and not l.startswith('pamuser:')]
def put(n, ls, mode): B[n] = node(stat.S_IFREG | mode, ('\n'.join(ls) + '\n').encode())
put('etc/passwd', lines('etc/passwd') + ['user:x:1000:1000:Default User:/home/user:/bin/sh'], 0o644)
put('etc/group', lines('etc/group') + ['wheel:x:10:user', 'user:x:1000:'], 0o644)
put('etc/shadow', lines('etc/shadow') + ['user:!:20000:0:99999:7:::'], 0o600)
B.setdefault('home', node(stat.S_IFDIR | 0o755, b''))
B['home/user'] = node(stat.S_IFDIR | 0o700, b'', 1000, 1000)
B['root']['mode'] = stat.S_IFDIR | 0o700
B['tmp']['mode'] = stat.S_IFDIR | 0o1777
B['bin/doas'] = node(stat.S_IFREG | 0o4755, open(doas, 'rb').read())
# one line per identity: in doas.conf the LAST matching rule wins
rule = 'permit nopass setenv { XAUTHORITY LANG LC_ALL SUDO_UID SUDO_GID SUDO_USER } %s\n'
B['etc/doas.conf'] = node(stat.S_IFREG | 0o644, (rule % ':wheel' + rule % 'root').encode())
shim = os.path.dirname(os.path.abspath(__file__))
B['usr/bin/sudo'] = node(stat.S_IFREG | 0o755, open(f'{shim}/doas-sudo-shim', 'rb').read().replace(b'\nset -u\n', b'\n', 1))   # the image sh has no set -u
B['usr/bin/sudoedit'] = node(stat.S_IFREG | 0o755, b'#!/bin/sh\n# edits as root directly (not a temporary copy like real sudoedit)\nexec doas vi "$@"\n')
for d in ('usr/share', 'usr/share/licenses', 'usr/share/licenses/doas-sudo-shim'): B.setdefault(d, node(stat.S_IFDIR | 0o755, b''))
B['usr/share/licenses/doas-sudo-shim/LICENSE'] = node(stat.S_IFREG | 0o644, open(f'{shim}/doas-sudo-shim.LICENSE', 'rb').read())

# 3b. user D-Bus (dbus ships these units, not systemd), session environment
def text(n, t, mode=0o644): B[n] = node(stat.S_IFREG | mode, t.encode())
def directory(n): B.setdefault(n, node(stat.S_IFDIR | 0o755, b''))
text('usr/lib/systemd/user/dbus.socket', '[Unit]\nDescription=D-Bus User Message Bus Socket\n\n[Socket]\nListenStream=%t/bus\nExecStartPost=-/usr/bin/systemctl --user set-environment DBUS_SESSION_BUS_ADDRESS=unix:path=%t/bus\n')
text('usr/lib/systemd/user/dbus.service', '[Unit]\nDescription=D-Bus User Message Bus\nRequires=dbus.socket\n\n[Service]\nType=simple\nExecStart=/usr/bin/dbus-daemon --session --address=systemd: --nofork --nopidfile --systemd-activation --syslog-only\n')
for d in ('usr/share', 'usr/share/dbus-1'): directory(d)
assert 'usr/share/dbus-1/session.conf' not in B
text('usr/share/dbus-1/session.conf', '<busconfig>\n <type>session</type>\n <keep_umask/>\n <listen>unix:tmpdir=/tmp</listen>\n <auth>EXTERNAL</auth>\n <standard_session_servicedirs/>\n <policy context="default">\n  <allow send_destination="*" eavesdrop="true"/>\n  <allow eavesdrop="true"/>\n  <allow own="*"/>\n </policy>\n</busconfig>\n')
directory('usr/lib/systemd/user/sockets.target.wants')
B['usr/lib/systemd/user/sockets.target.wants/dbus.socket'] = node(stat.S_IFLNK | 0o777, b'../dbus.socket')
for d in ('var', 'var/lib', 'var/lib/systemd', 'var/lib/systemd/linger', 'etc/profile.d'): directory(d)
assert 'etc/profile' not in B
text('etc/profile', 'for f in /etc/profile.d/*.sh; do [ -r "$f" ] && . "$f"; done\n')
text('etc/profile.d/user-bus.sh', 'if [ -d "/run/user/$(id -u)" ]; then\n  export XDG_RUNTIME_DIR="/run/user/$(id -u)"\n  [ -S "$XDG_RUNTIME_DIR/bus" ] && export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"\nfi\n')

if BROKER:
    text('usr/lib/systemd/user/dbus.service', '[Unit]\nDescription=D-Bus User Message Bus\nRequires=dbus.socket\n\n[Service]\nType=notify\nExecStart=/usr/bin/dbus-broker-launch --scope user\n')

# shared folder: mount it when the host offers one (no-op otherwise)
text('etc/systemd/system/mnt-host.service', '[Unit]\nDescription=Shared host folder on /mnt/host\n\n[Service]\nType=oneshot\nExecStart=-/bin/sh -c "mkdir -p /mnt/host && mount -t virtiofs host /mnt/host"\n')
directory('etc/systemd/system/multi-user.target.wants')
B['etc/systemd/system/multi-user.target.wants/mnt-host.service'] = node(stat.S_IFLNK | 0o777, b'../mnt-host.service')

# identity: hostname, and an os-release named after tombl's distro (the kernel already reports its 7.1.5)
text('etc/hostname', 'localhost\n')
text('etc/hosts', '127.0.0.1 localhost\n::1 localhost\n')
text('etc/os-release', 'NAME="Lowland"\nID=lowland\nPRETTY_NAME="Lowland"\n')

# Pip defaults for the root-operated system Python in this guest.
# Caching stays enabled because scripts/mmap.py exposes the buffer protocol required by CacheControl.
directory('etc/systemd/system.conf.d')
text('etc/systemd/system.conf.d/20-pip.conf',
     '[Manager]\nDefaultEnvironment=PIP_BREAK_SYSTEM_PACKAGES=1 PIP_ROOT_USER_ACTION=ignore PIP_DISABLE_PIP_VERSION_CHECK=1\n')

# torctl is served by the browser-side webtor controller, not by a Tor daemon in the guest.
# In non-Tor boot modes the special endpoint is absent, so installation is skipped without failing boot.
directory('usr/libexec')
torctl_installer = r'''#!/bin/sh
set -e
DEST=/usr/bin/torctl
URL=http://198.18.255.1/torctl
TMP="${DEST}.tmp.$$"

[ -x "$DEST" ] && exit 0
trap 'rm -f "$TMP"' EXIT HUP INT TERM

if ! command -v curl >/dev/null 2>&1; then
    echo "torctl: curl is unavailable; skipping installation" >&2
    exit 0
fi

if ! curl --noproxy '*' --fail --silent --show-error \
        --connect-timeout 2 --max-time 6 "$URL" -o "$TMP"; then
    echo "torctl: browser controller is unavailable; skipping (requires browser Tor mode)" >&2
    exit 0
fi

if [ "$(head -n 1 "$TMP")" != '#!/bin/sh' ] || ! grep -Fq 'status|log|torrc)' "$TMP"; then
    echo "torctl: controller response was not the expected CLI script" >&2
    exit 1
fi

chmod 0755 "$TMP"
mv -f "$TMP" "$DEST"
echo "torctl: installed $DEST"
'''
B['usr/libexec/lowland-install-torctl'] = node(stat.S_IFREG | 0o755, torctl_installer.encode())

directory('usr/lib/systemd/system')
text('usr/lib/systemd/system/lowland-torctl-install.service',
     '[Unit]\n'
     'Description=Install the browser-side Tor control CLI\n'
     'Wants=network.target\n'
     'After=network.target\n'
     'ConditionPathExists=!/usr/bin/torctl\n'
     '\n'
     '[Service]\n'
     'Type=exec\n'
     'ExecStart=/usr/libexec/lowland-install-torctl\n'
     '\n'
     '[Install]\n'
     'WantedBy=multi-user.target\n')
directory('etc/systemd/system/multi-user.target.wants')
B['etc/systemd/system/multi-user.target.wants/lowland-torctl-install.service'] = node(
    stat.S_IFLNK | 0o777, b'/usr/lib/systemd/system/lowland-torctl-install.service')

os.makedirs(out, exist_ok=True)

# eth1 overlays (?hostnet=1, --host-nic). eth0 stays the default route and DNS; eth1 is matched by MAC.
def overlay(name, files):
    E = {}
    for n, t in files.items():
        parts = n.split('/')
        for i in range(1, len(parts)): E['/'.join(parts[:i])] = node(stat.S_IFDIR | 0o755, b'')
        E[n] = node(stat.S_IFREG | 0o644, t.encode())
    open(f'{out}/extra-{name}.cpio', 'wb').write(write(E))
# mmap shim for apk-installed Python 3.13 and 3.15: neither has a C mmap module on this kernel (3.15's subprocess works: posix_spawn).
# It is NOT inside the python apk, so this overlay is what puts it in the image. Same file as distro/recipes/python3.15/mmap.py.
shim = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mmap.py')).read()
overlay('pyshim', {f'usr/lib/python{v}/site-packages/mmap.py': shim for v in ('3.13', '3.15')})
overlay('hostnet', {'etc/systemd/network/30-hostnet.network':
    '[Match]\nMACAddress=02:00:00:00:01:01\n\n[Network]\nDHCP=ipv4\nIPv6AcceptRA=no\nLinkLocalAddressing=no\n\n'
    '[DHCPv4]\nRouteMetric=2048\nUseDNS=no\nUseHostname=no\n'})
# only when eth1 is the sole NIC: use the DNS server it offers
overlay('hostnet-dns', {'etc/systemd/network/30-hostnet.network.d/dns.conf': '[DHCPv4]\nUseDNS=yes\n'})
# eth0 (browser-side network, 192.0.2.2/24). Pick one with ?with=...; they all write the same file, last one wins.
ETH0 = '[Match]\nName=eth0\n\n[Network]\nAddress=192.0.2.2/24\nGateway=192.0.2.1\n'
ETH0_TAIL = 'IPv6AcceptRA=no\nLinkLocalAddressing=no\n'
def eth0(dns, dot=False):
    return ETH0 + ''.join(f'DNS={d}\n' for d in dns) + ('DNSOverTLS=yes\nDomains=~.\n' if dot else '') + ETH0_TAIL
# synthetic DNS answered by the page/adapter (default for Tor; also what a private Tor testbed needs: ?with=netcfg&without=netcfg-adguard)
overlay('netcfg', {'etc/systemd/network/40-eth0.network': eth0(['192.0.2.1'])})
# real DNS-over-TLS through Tor (strict; never combine with DNS=192.0.2.1)
overlay('netcfg-dot', {'etc/systemd/network/40-eth0.network': eth0(['1.1.1.1#cloudflare-dns.com', '9.9.9.9#dns.quad9.net'], dot=True)})
# page default: AdGuard first, Cloudflare as fallback (content matches web/extra-netcfg-adguard.cpio of 2026-12)
overlay('netcfg-adguard', {'etc/systemd/network/40-eth0.network': eth0([
    '94.140.14.14#dns.adguard-dns.com', '94.140.15.15#dns.adguard-dns.com', '94.140.14.140#dns.adguard-dns.com',
    '94.140.14.141#dns.adguard-dns.com', '1.1.1.1#cloudflare-dns.com', '1.0.0.1#cloudflare-dns.com'], dot=True)})
for f, extra in test_users.items():
    T[f'etc/{f}'] = dict(B[f'etc/{f}'], data=B[f'etc/{f}']['data'] + ''.join(l + '\n' for l in extra).encode())
for n in list(T):
    parts = n.split('/')
    for i in range(1, len(parts)): T.setdefault('/'.join(parts[:i]), node(stat.S_IFDIR | 0o755, b''))
open(f'{out}/extra-testfixtures.cpio.xz', 'wb').write(lzma.compress(write(T), check=lzma.CHECK_CRC32, filters=[{'id': lzma.FILTER_LZMA2, 'preset': 6, 'dict_size': 4 << 20}]))
open(f'{out}/initramfs-systemd3.cpio', 'wb').write(write(B))
# same flags as the port's build/compress-initramfs.sh
subprocess.run(['xz', '--lzma2=preset=9e,dict=4MiB', '--check=crc32', '-f', f'{out}/initramfs-systemd3.cpio'], check=True)
xz = open(f'{out}/initramfs-systemd3.cpio.xz', 'rb').read()

# 4. repository address + signing key
R = {n: e for n, e in read(f'{src}/extra-keys.cpio').items()}
R.setdefault('etc/apk', node(stat.S_IFDIR | 0o755, b''))
R['etc/apk/repositories'] = read(f'{src}/extra-net.cpio.xz')['etc/apk/repositories']
open(f'{out}/extra-repo.cpio', 'wb').write(write(R))
print('base', len(xz), 'entries', len(B))
