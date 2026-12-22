#!/usr/bin/env python3
"""swap_binaries.py BASE.cpio[.xz] OUT.cpio.xz DIR [DIR...]  - copy every program in DIR over the same-named FILE in the base image (under /usr/bin,
/usr/sbin, /bin, /usr/lib/systemd), keeping mode/owner. Nothing is added or removed. This is how a freshly built systemd (build-core.sh output) goes into the image
without the old hand-run assembly. --dict-mib N sets the xz dictionary (default 64; the 4KiB-page kernel needs <= 4)."""
import lzma, os, subprocess, sys, tempfile
a = sys.argv[1:]; dict_mib = 64
if '--dict-mib' in a: i = a.index('--dict-mib'); dict_mib = int(a[i + 1]); del a[i:i + 2]
base, out, dirs = a[0], a[1], a[2:]
new = {}
for d in dirs:
    for f in os.listdir(d): new[f] = os.path.join(d, f)
data = open(base, 'rb').read(); data = lzma.decompress(data) if base.endswith('.xz') else data
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['cpio', '-idm', '--quiet', '--no-absolute-filenames'], input=data, cwd=t, check=True)
    n = 0
    for dp, _, fn in os.walk(t):
        rel = dp[len(t):]
        if not rel.startswith(('/usr/bin', '/usr/sbin', '/bin', '/sbin', '/usr/lib/systemd')) or rel.startswith('/usr/lib/systemd/system'): continue
        for f in fn:
            p = os.path.join(dp, f)
            if f in new and not os.path.islink(p):
                mode = os.stat(p).st_mode & 0o7777; open(p, 'wb').write(open(new[f], 'rb').read()); os.chmod(p, mode); n += 1
    names = subprocess.run(['find', '.'], cwd=t, capture_output=True, check=True).stdout
    cpio = subprocess.run(['cpio', '-o', '-H', 'newc', '--quiet', '--owner=0:0'], input=names, cwd=t, capture_output=True, check=True).stdout
flt = [{'id': lzma.FILTER_LZMA2, 'preset': 9 | lzma.PRESET_EXTREME, 'dict_size': dict_mib << 20}]
open(out, 'wb').write(lzma.compress(cpio, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC32, filters=flt))
print('replaced', n, 'files; wrote', out, os.path.getsize(out), 'bytes (xz dict %d MiB)' % dict_mib)
