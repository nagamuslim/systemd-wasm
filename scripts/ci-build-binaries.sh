#!/usr/bin/env bash
# Build systemd (tag: source/build/SYSTEMD_TAG) and dbus-broker (the nagamuslim/distro recipe) for wasm32.
# Order matters: systemd -> its libsystemd staged into $DEPS -> dbus-broker.  Output: $BIN/{core,extras,broker}
# Needs (Ubuntu 24.04): clang-19 lld-19 llvm-19 libclang-rt-19-dev-wasm32 meson ninja-build cmake gperf python3-jinja2 pkg-config cpio
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
W=${W:-${RUNNER_TEMP:-/tmp}/binaries}; BIN=${BIN:-$W/bin}
DISTRO_REPO=${DISTRO_REPO:-nagamuslim/distro}; DISTRO_REF=${DISTRO_REF:-main}; APK_RELEASE=${APK_RELEASE:-apk-wasm32-1}
python3 -c 'import jinja2' 2>/dev/null || { echo "::error::$(command -v python3) has no jinja2 (meson needs it for systemd)"; exit 1; }
mkdir -p "$W/apks" "$BIN/broker"

# 1. distro build kit and wasm32 sysroot
[ -d "$W/distro" ] || git clone -q --depth 1 --branch "$DISTRO_REF" "https://github.com/$DISTRO_REPO" "$W/distro"
KIT=$W/distro
if [ ! -d "$KIT/sysroot" ]; then
  (cd "$KIT"; sed -i '/^apt-get install/d' rebuild-sysroot.sh; W="$W/sysroot-build" bash rebuild-sysroot.sh > "$W/sysroot.log" 2>&1) || { tail -20 "$W/sysroot.log"; exit 1; }
  cp -r "$W/sysroot-build/sysroot" "$KIT/sysroot"
fi

# 2. native apk-tools (wasm-port packs with it)
if [ ! -x "$W/apk-tools/build/src/apk" ]; then
  git clone -q --depth 1 --branch v3.0.5 https://github.com/alpinelinux/apk-tools "$W/apk-tools"
  meson setup "$W/apk-tools/build" "$W/apk-tools" -Dlua=disabled -Dpython=disabled -Ddocs=disabled -Dhelp=disabled -Dtests=disabled >/dev/null
  ninja -C "$W/apk-tools/build" >/dev/null
fi
ln -sf "$W/apk-tools/build/src/apk" "$KIT/bin/apk"
export LD_LIBRARY_PATH="$W/apk-tools/build/src${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

# 3. libraries: published apks, plus the ones built from recipes
export SYSROOT=$KIT/sysroot DEPS=$KIT/deps
set +u; . "$KIT/env.sh"; set -u
mkdir -p "$DEPS"
assets=$(curl -fsSL ${GH_TOKEN:+-H "Authorization: Bearer $GH_TOKEN"} "https://api.github.com/repos/$DISTRO_REPO/releases/tags/$APK_RELEASE")
for a in util-linux openssl zlib xz; do
  f=$(python3 -c "import json,sys;print(next(x['name'] for x in json.load(sys.stdin)['assets'] if x['name'].startswith('$a-') and x['name'].endswith('.apk')))" <<<"$assets")
  [ -f "$W/apks/$f" ] || curl -fsSL -o "$W/apks/$f" "https://github.com/$DISTRO_REPO/releases/download/$APK_RELEASE/$f"
  python3 "$ROOT/source/build/apkx.py" "$W/apks/$f" "$DEPS"
done
for r in expat linux-pam libarchive; do "$KIT/bin/wasm-port" "$KIT/recipes/$r" --work "$W/port-$r" | tail -1; done

# 4. systemd, then dbus-broker against the libsystemd of this very build
export WORK=$W/work OUT=$W/out; mkdir -p "$WORK" "$OUT"
bash "$ROOT/source/build/build-extras.sh"
bash "$ROOT/source/build/build-core.sh"
bash "$ROOT/source/build/stage-libsystemd.sh"
"$KIT/bin/wasm-port" "$KIT/recipes/dbus-broker" --work "$W/port-dbus-broker" | tail -1
python3 "$ROOT/source/build/apkx.py" "$W/port-dbus-broker/out/"dbus-broker-*.apk "$BIN/broker"
rm -rf "$BIN/core" "$BIN/extras"; cp -a "$OUT/core" "$OUT/extras" "$BIN/"
echo "binaries in $BIN"
