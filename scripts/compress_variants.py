#!/usr/bin/env python3
"""compress_variants.py IN.cpio.xz [FORMATS]

Writes selected .zst/.gz/.lz4 files next to the .xz. FORMATS is a comma-separated
list (default: $FORMATS or zst). Each output is decompressed and compared with
the original cpio before it is kept.
"""
import gzip
import lzma
import os
import struct
import sys

if len(sys.argv) < 2:
    sys.exit("usage: compress_variants.py IN.cpio.xz [FORMATS]")

src = sys.argv[1]
if not src.endswith(".cpio.xz"):
    sys.exit("expected a .cpio.xz input")

formats = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("FORMATS", "zst")
fmts = [fmt.strip() for fmt in formats.split(",") if fmt.strip()]
base = src[:-3]
raw = lzma.decompress(open(src, "rb").read())
chunk_size = 8 * 1024 * 1024


def lz4_legacy(data):
    import lz4.block

    out = bytearray(struct.pack("<I", 0x184C2102))
    for offset in range(0, len(data), chunk_size):
        compressed = lz4.block.compress(
            data[offset:offset + chunk_size],
            mode="high_compression",
            compression=9,
            store_size=False,
        )
        out.extend(struct.pack("<I", len(compressed)))
        out.extend(compressed)
    return bytes(out)


def lz4_unlegacy(blob, expected_size):
    import lz4.block

    if len(blob) < 4 or struct.unpack("<I", blob[:4])[0] != 0x184C2102:
        raise ValueError("invalid legacy LZ4 frame header")
    offset = 4
    output = []
    remaining = expected_size
    while offset < len(blob):
        if offset + 4 > len(blob):
            raise ValueError("truncated legacy LZ4 block length")
        block_size = struct.unpack("<I", blob[offset:offset + 4])[0]
        offset += 4
        if block_size == 0 or offset + block_size > len(blob):
            raise ValueError("invalid legacy LZ4 block length")
        expected_block_size = min(chunk_size, remaining)
        if expected_block_size <= 0:
            raise ValueError("unexpected extra legacy LZ4 block")
        output.append(
            lz4.block.decompress(
                blob[offset:offset + block_size],
                uncompressed_size=expected_block_size,
            )
        )
        offset += block_size
        remaining -= expected_block_size
    if remaining:
        raise ValueError("truncated legacy LZ4 frame")
    return b"".join(output)


for fmt in fmts:
    if fmt == "zst":
        import zstandard

        blob = zstandard.ZstdCompressor(level=19).compress(raw)
        back = zstandard.ZstdDecompressor().decompress(
            blob, max_output_size=len(raw) + 1
        )
    elif fmt == "gz":
        blob = gzip.compress(raw, 9, mtime=0)
        back = gzip.decompress(blob)
    elif fmt == "lz4":
        blob = lz4_legacy(raw)
        back = lz4_unlegacy(blob, len(raw))
    else:
        sys.exit(f"unknown format {fmt}")
    if back != raw:
        sys.exit(f"{fmt}: round trip does not match the cpio")
    with open(f"{base}.{fmt}", "wb") as output:
        output.write(blob)
    print(f"ok  {fmt:4s} {len(blob) / 1048576:6.2f} MB  {base}.{fmt}")
