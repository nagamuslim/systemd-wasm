#!/usr/bin/env python3
"""set-kernel-release.py vmlinux.wasm [OLD NEW]   (default: 7.1.5+ -> 7.1.5, what low.land's kernel reports)

Shortens the release string in a built kernel without rebuilding it. Only NUL-terminated strings are edited and each
keeps its start offset (the freed bytes become NULs). NEW must not be longer than OLD. A rebuild with
"LOCALVERSION=" and no "+" suffix is the proper fix; re-run this after replacing the kernel until then."""
import sys

path, old, new = sys.argv[1], *(sys.argv[2:4] if len(sys.argv) > 2 else ('7.1.5+', '7.1.5'))
old, new = old.encode(), new.encode()
if len(new) > len(old): sys.exit('NEW must not be longer than OLD')
data = bytearray(open(path, 'rb').read())
count, at = 0, data.find(old)
while at >= 0:
    end = data.index(0, at)
    text = bytes(data[at:end]).replace(old, new)
    data[at:end] = text + b'\0' * (end - at - len(text))
    count += 1
    at = data.find(old, at + len(new))
if not count: sys.exit(f'{old.decode()} not found (already patched?)')
open(path, 'wb').write(data)
print(f'{path}: {count} strings changed')
