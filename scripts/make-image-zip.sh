#!/bin/bash
# Turn the extracted release-3/4 port into a zip that serve_zip_multi.py can put FIRST (its files override the older kernel/initramfs):
#   make-image-zip.sh systemd-wasm-port/ image-v4.zip
set -euo pipefail
P=${1:?extracted systemd-wasm-port dir}; OUT=$(realpath -m "${2:?out.zip}"); W=$(mktemp -d); mkdir -p "$W/web/runtime"
cp "$P/images/vmlinux-systemd-rd.wasm" "$W/web/runtime/vmlinux.wasm"; cp "$P/images/initramfs-systemd2.cpio.xz" "$W/web/"
rm -f "$OUT"; (cd "$W" && zip -qr "$OUT" web); echo "wrote $OUT"
