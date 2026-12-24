#!/usr/bin/env python3
"""swap_binaries.py BASE.cpio[.xz] OUT.cpio.xz DIR [DIR...] [--add TREE ...] [--dict-mib N]

Edits an initramfs (cpio newc, possibly several concatenated archives) IN PLACE IN MEMORY: no extraction, so it needs no root and does not touch
device nodes (extracting the image as an unprivileged user fails on dev/console).
  DIR   every regular file of DIR replaces the same-named regular file already in the image under bin/ sbin/ usr/bin/ usr/sbin/ usr/lib/systemd/
        (not usr/lib/systemd/system); mode and owner stay. Nothing else is touched.
  --add TREE  every file/symlink below TREE (e.g. an unpacked apk) is added at the same path, or replaces what is there, root:root.
--dict-mib sets the xz dictionary (default 4: the current kernel panics on a larger one)."""
import lzma, os, stat, sys

def parse(data):
    archives, off = [], 0
    while off + 110 <= len(data):
        ents = []
        while True:
            h = data[off:off + 110]
            if h[:6] != b'070701': raise SystemExit('not a newc cpio at offset %d' % off)
            f = [int(h[6 + 8 * i:14 + 8 * i], 16) for i in range(13)]   # ino mode uid gid nlink mtime size dmaj dmin rmaj rmin namesize check
            ns, fs = f[11], f[6]; name = data[off + 110:off + 110 + ns - 1].decode()
            ds = (off + 110 + ns + 3) & ~3; de = ds + fs; off = (de + 3) & ~3
            ents.append([f, name, data[ds:de]])
            if name == 'TRAILER!!!': break
        archives.append(ents)
        while off < len(data) and data[off] == 0: off += 1               # NUL padding between archives
    return archives

def dump(ents):
    out = bytearray()
    for f, name, body in ents:
        f = list(f); f[6] = len(body); f[11] = len(name.encode()) + 1
        out += b'070701' + b''.join(b'%08X' % v for v in f) + name.encode() + b'\0'
        out += b'\0' * (-len(out) % 4); out += body; out += b'\0' * (-len(out) % 4)
    return bytes(out)

def main(a):
    dict_mib, add = 4, []
    if '--dict-mib' in a: i = a.index('--dict-mib'); dict_mib = int(a[i + 1]); del a[i:i + 2]
    while '--add' in a: i = a.index('--add'); add.append(a[i + 1]); del a[i:i + 2]
    base, out, dirs = a[0], a[1], a[2:]
    new = {f: os.path.join(d, f) for d in dirs for f in os.listdir(d)}
    raw = open(base, 'rb').read(); raw = lzma.decompress(raw) if base.endswith('.xz') else raw
    archives = parse(raw); n = 0
    for ents in archives:            # "/" must be traversable: services with User= chdir there before tmpfiles runs
        for e in ents:
            if e[1] == '.': e[0][1] = stat.S_IFDIR | 0o755
    for ents in archives:
        for e in ents:
            name = e[1][2:] if e[1].startswith('./') else e[1]
            d, _, b = name.rpartition('/')
            if stat.S_ISREG(e[0][1]) and b in new and (d + '/').startswith(('bin/', 'sbin/', 'usr/bin/', 'usr/sbin/', 'usr/lib/systemd/')) and not (d + '/').startswith('usr/lib/systemd/system'):
                e[2] = open(new[b], 'rb').read(); n += 1
    added = 0
    if add:
        last = archives[-1]; trailer = last.pop(); have = {(e[1][2:] if e[1].startswith('./') else e[1]): e for e in last}
        ino = max(e[0][0] for e in last) + 1
        for tree in add:
            for dp, dn, fn in sorted(os.walk(tree)):
                for nm in sorted(dn + fn):
                    p = os.path.join(dp, nm); rel = os.path.relpath(p, tree); st = os.lstat(p)
                    if os.path.isdir(p) and not os.path.islink(p): body = b''
                    elif os.path.islink(p): body = os.readlink(p).encode()
                    else: body = open(p, 'rb').read()
                    mode = st.st_mode & 0o177777
                    if rel in have: e = have[rel]; e[0][1] = mode; e[2] = body; continue
                    parent = os.path.dirname(rel)
                    for q in [parent] if parent else []:       # parents must exist: add missing directories
                        parts = q.split('/')
                        for k in range(1, len(parts) + 1):
                            dpth = '/'.join(parts[:k])
                            if dpth not in have:
                                e = [[ino, 0o40755, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0], dpth, b'']; ino += 1; have[dpth] = e; last.append(e); added += 1
                    e = [[ino, mode, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0], rel, body]; ino += 1; have[rel] = e; last.append(e); added += 1
        last.append(trailer)
    cpio = b''.join(dump(e) for e in archives)
    flt = [{'id': lzma.FILTER_LZMA2, 'preset': 9 | lzma.PRESET_EXTREME, 'dict_size': dict_mib << 20}]
    open(out, 'wb').write(lzma.compress(cpio, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC32, filters=flt))
    print('replaced %d files, added %d entries; wrote %s %d bytes (xz dict %d MiB)' % (n, added, out, os.path.getsize(out), dict_mib))
main(sys.argv[1:])
