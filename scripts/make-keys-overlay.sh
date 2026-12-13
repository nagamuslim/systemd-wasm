#!/bin/bash
# Build a cpio that adds apk public keys to /etc/apk/keys (swap/add keys without touching other overlays).
#   make-keys-overlay.sh out.cpio key1.pub [key2.pub ...]
# Load it with  ?with=/extra-keys-mine.cpio  (and ?without=keys to drop the default site key).
set -euo pipefail
OUT=$1; shift; [ $# -ge 1 ] || { sed -n '2,5p' "$0"; exit 1; }
W=$(mktemp -d); mkdir -p "$W/etc/apk/keys"
for k in "$@"; do cp "$k" "$W/etc/apk/keys/$(basename "$k")"; done
(cd "$W" && find . -mindepth 1 | sed 's#^\./##' | sort | cpio -o -H newc --owner=0:0 --quiet) > "$OUT"
