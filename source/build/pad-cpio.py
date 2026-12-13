#!/usr/bin/env python3
"""Concatenate initramfs parts (raw / .gz / .xz / .zst / .lz4 / ...) into one file the kernel can unpack.
Compressed parts are NUL-padded to a 4-byte boundary: a raw cpio that follows a compressed part must be 4-byte aligned,
and the kernel skips NUL padding between archives.   usage: pad-cpio.py OUT part1 part2 ..."""
import sys
out = sys.argv[1]
with open(out, "wb") as o:
    for p in sys.argv[2:]:
        b = open(p, "rb").read(); o.write(b + b"\0" * ((-len(b)) % 4))
print("wrote", out)
