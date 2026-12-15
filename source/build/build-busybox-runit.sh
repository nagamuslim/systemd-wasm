#!/bin/bash
# Builds the wasm32 BusyBox with the runit supervisors (runsv, runsvdir, svlogd) enabled.
# Same source pin as fetch.sh (tombl/busybox 4ad91c87), plus patches/busybox/0001 (vfork -> bb_clone, because
# this libc does not declare vfork) and build/busybox-runit.config (the image's applets + RUNSV/RUNSVDIR/SVLOGD).
# Needs: clang-19, lld-19, llvm-19, make, and a wasm32 musl sysroot with a `wasmcc` wrapper (tombl/distro kit:
# rebuild-sysroot.sh + bin/wasmcc). Output: $OUT/busybox
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
WORK=${WORK:-$PWD/work-busybox}; OUT=${OUT:-$PWD/out}
: "${SYSROOT:?set SYSROOT to the wasm32 musl sysroot}"
export PATH=${WASMCC_DIR:+$WASMCC_DIR:}/usr/lib/llvm-19/bin:$PATH SYSROOT
mkdir -p "$WORK" "$OUT"; cd "$WORK"
if [ ! -d busybox/.git ]; then
  git init -q busybox
  git -C busybox fetch -q --depth 1 https://github.com/tombl/busybox 4ad91c87e7efeff15628bea7240b6055b2737644
  git -C busybox checkout -q FETCH_HEAD
fi
cd busybox
git checkout -q -- . && git clean -qfd
git apply "$ROOT/source/patches/busybox/0001-runit-vfork-to-bb_clone.patch"
cp "$HERE/busybox-runit.config" .config
yes "" | make oldconfig >/dev/null
make -j"$(nproc)" CC=wasmcc HOSTCC=gcc SKIP_STRIP=y
install -m755 busybox "$OUT/busybox"
echo "built $OUT/busybox ($(stat -c%s "$OUT/busybox") bytes)"
