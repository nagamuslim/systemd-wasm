#!/bin/bash
# usage: compress-initramfs.sh IN.cpio  -> IN.cpio.{gz,xz,zst,lz4}   (kernel has RD_GZIP/BZIP2/LZMA/XZ/LZO/LZ4/ZSTD enabled)
set -e; f=$1
gzip -9 -c "$f" > "$f.gz"; xz -9e --check=crc32 -c "$f" > "$f.xz"; zstd -19 -q -c "$f" > "$f.zst"; lz4 -9 -l -q -c "$f" > "$f.lz4"
ls -la "$f"* | awk '{printf "%-40s %7.1f MB\n", $9, $5/1048576}'
