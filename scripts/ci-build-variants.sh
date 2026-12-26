#!/bin/bash
# Re-packs committed image inputs into variants.  With BIN=<dir made by ci-build-binaries.sh> every variant gets the freshly built systemd
# (tag: source/build/SYSTEMD_TAG) and dbus-broker instead of dbus-daemon.  Without BIN (quick local builds) the committed binaries stay.
# FORMATS=zst,gz,lz4 adds compressions alongside the always-built .xz (default: zst).
# Safe to run locally: builds in a temporary copy and never touches web/.
set -euo pipefail

HERE=$(cd "$(dirname "$0")/.." && pwd -P)
OUT=${OUT:-$HERE/dist}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd -P)
if [[ "$OUT" == / || "$OUT" == "$HERE" ]]; then
  echo "OUT must be a dedicated directory other than / or the repository root" >&2
  exit 1
fi
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
STAGE="$T/dist"
mkdir -p "$STAGE"

build() {
  local name=$1 file=$2
  shift 2
  local w="$T/$name"
  mkdir -p "$w/web"
  (cd "$HERE" && tar --exclude=.git --exclude=web --exclude=dist -cf - .) | tar -xf - -C "$w"
  python3 "$w/scripts/build_base.py" "$w" "$@" ${BIN:+--dbus-broker} >/dev/null
  if [[ -n "${BIN:-}" ]]; then
    python3 "$w/scripts/swap_binaries.py" "$w/web/initramfs-systemd3.cpio.xz" "$w/swapped.cpio.xz" "$BIN/core" "$BIN/extras" --add "$BIN/broker"
    mv "$w/swapped.cpio.xz" "$w/web/initramfs-systemd3.cpio.xz"
  fi
  cp "$w/web/initramfs-systemd3.cpio.xz" "$STAGE/$file"
  python3 "$HERE/scripts/verify_image.py" "$name" "$STAGE/$file"
  python3 "$HERE/scripts/compress_variants.py" "$STAGE/$file"
  if [[ "$name" == default ]]; then
    cp "$w"/web/extra-*.cpio* "$STAGE/"
  elif [[ "$name" == runit-terms ]]; then
    cp "$w/inputs/extra-runit-terms.cpio" "$STAGE/"
  fi
}

build default initramfs-systemd3.cpio.xz
build runit-terms initramfs-systemd3-runit-terms.cpio.xz --runit-terms
build no-extras initramfs-systemd3-no-extras.cpio.xz --no-extras

(
  cd "$STAGE"
  sha256sum * >SHA256SUMS
  cat SHA256SUMS
)

shopt -s nullglob
rm -f "$OUT"/initramfs-systemd3*.cpio.* "$OUT"/extra-*.cpio* "$OUT"/SHA256SUMS
cp "$STAGE"/* "$OUT/"
