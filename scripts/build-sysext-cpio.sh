#!/bin/bash
# Build a sysext extension archive from a directory tree.   build-sysext-cpio.sh DIR NAME [OUTDIR]
# -> OUTDIR/NAME.cpio and NAME.cpio.xz (default OUTDIR=.). Load in the guest with:  sysext-load NAME https://host/NAME.cpio.xz
# sysext layers only /usr and /opt. Layers stack by NAME, later names win: call an update "zz-..." (or 90-...) so it overrides what it updates.
set -euo pipefail
DIR=${1:?dir with usr/ and/or opt/}; NAME=${2:?extension name}; OUT=${3:-.}
[ -d "$DIR/usr" ] || [ -d "$DIR/opt" ] || { echo "no usr/ or opt/ in $DIR" >&2; exit 1; }
for d in "$DIR"/*; do case $(basename "$d") in usr|opt) ;; *) echo "warning: $(basename "$d") is not layered by sysext (only usr and opt)" >&2;; esac; done
W=$(mktemp -d); cp -a "$DIR/." "$W/"; mkdir -p "$W/usr/lib/extension-release.d"
R="$W/usr/lib/extension-release.d/extension-release.$NAME"; [ -f "$R" ] || echo "ID=_any" > "$R"
mkdir -p "$OUT"; (cd "$W" && find . -mindepth 1 | sed 's#^\./##' | sort | cpio -o -H newc --owner=0:0 --quiet) > "$OUT/$NAME.cpio"
xz -9e -k -f "$OUT/$NAME.cpio"; ls -l "$OUT/$NAME.cpio" "$OUT/$NAME.cpio.xz"
