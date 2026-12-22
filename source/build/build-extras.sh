#!/bin/bash
# Builds the extra systemd programs for the wasm32 port: busctl oomctl localectl timedatectl userdbctl systemd-cgls
# systemd-cgtop systemd-path systemd-socket-activate + systemd-oomd/-localed/-timedated/-timesyncd/-userdbd(+userwork)
# /-time-wait-sync/-xdg-autostart-(generator|condition). NOT built: systemd-homed (needs libcrypt/openssl/libfdisk/
# libcryptsetup and forks), systemd-modules-load (needs libkmod; the kernel has no module support).
# Same source as the port: systemd v262.2 + patches/0001 (port) + patches/0002 (userdbd, socket-activate: no fork()).
# Needs: meson ninja gperf python3-jinja2 pkg-config clang-19 lld-19 llvm-19, SYSROOT = wasm32 musl sysroot.
# Resumable: run it again if a tool timeout stops it. Output: $OUT/extras/<program>
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
# systemd release tag the port is built from: source/build/SYSTEMD_TAG (the one place Renovate edits); override with SYSTEMD_TAG=... to try another.
: "${SYSTEMD_TAG:=$(cat "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/SYSTEMD_TAG")}"   # the tag lives in source/build/SYSTEMD_TAG (Renovate bumps that file); env SYSTEMD_TAG overrides
# patches: source/patches/<major>/ (e.g. v263/) when it exists, else source/patches/ (the series written for 262)
PATCHDIR="$ROOT/source/patches"; [ -d "$PATCHDIR/${SYSTEMD_TAG%%.*}" ] && PATCHDIR="$PATCHDIR/${SYSTEMD_TAG%%.*}"
WORK=${WORK:-$PWD/work-systemd}; OUT=${OUT:-$PWD/out}
: "${SYSROOT:?set SYSROOT to the wasm32 musl sysroot}"
export SYSROOT WASMCC_LINUX_DEFS=1 COMPAT=$WORK/compat
mkdir -p "$WORK" "$OUT/extras" "$COMPAT/pc"; cd "$WORK"
if [ ! -f systemd/.patched ]; then
  rm -rf systemd; git clone -q --depth 1 -b "$SYSTEMD_TAG" https://github.com/systemd/systemd systemd
  for p in "$PATCHDIR"/[0-9]*.patch; do git -C systemd apply "$p" || { echo "PATCH FAILED: $p (rebase it onto $SYSTEMD_TAG: git apply --3way)" >&2; exit 1; }; done
  touch systemd/.patched
fi
if [ ! -f "$COMPAT/libucontext.a" ]; then
  cp "$HERE"/compat/* "$COMPAT/"; chmod +x "$COMPAT/wasmcc-meson"
  for f in mmap_shim wasm_compat ucontext_stub; do "$COMPAT/wasmcc-meson" -D__linux__ -D_GNU_SOURCE -Os -c "$COMPAT/$f.c" -o "$COMPAT/$f.o" 2>/dev/null; done
  llvm-ar-19 rcs "$COMPAT/libucontext.a" "$COMPAT/ucontext_stub.o"
  printf 'Name: libucontext\nDescription: stub\nVersion: 1.3\nLibs: %s/libucontext.a\nCflags:\n' "$COMPAT" > "$COMPAT/pc/libucontext.pc"
  # the port's cross file, pointed at this work dir; libmount/blkid/pam are not needed by these programs
  sed -e "s#/home/claude/work/compat#$COMPAT#g" -e "s#/home/claude/work/sysroot/lib/pkgconfig#$COMPAT/pc#" \
      -e "s#^c_link_args = .*#c_link_args = ['-Wl,--wrap=ftruncate', '-Wl,--wrap=fsync', '-Wl,--wrap=fdatasync', '$COMPAT/mmap_shim.o', '$COMPAT/wasm_compat.o', '$COMPAT/libucontext.a']#" \
      "$HERE/wasm32.cross" > "$COMPAT/wasm32.cross"
fi
cd systemd
if [ ! -d bw ]; then
  meson setup bw --cross-file "$COMPAT/wasm32.cross" -Dbuildtype=release -Db_pie=false -Db_lundef=false -Dmode=release -Dlibc=musl \
    -Dtests=false -Dfuzz-tests=false -Dman=disabled -Dhtml=disabled -Dtranslations=false -Dauto_features=disabled \
    -Dbpf-framework=disabled -Dvmlinux-h=disabled -Dlibmount=disabled -Dsplit-bin=false -Dinitrd=false -Dkernel-install=false \
    -Dlink-udev-shared=false -Dlink-executor-shared=false -Dlink-systemctl-shared=false -Dlink-networkd-shared=false \
    -Dlink-timesyncd-shared=false -Dlink-journalctl-shared=false -Dstatic-libsystemd=true -Dstatic-libudev=true \
    -Doomd=true -Dlocaled=true -Dtimedated=true -Dtimesyncd=true -Duserdb=true -Dxdg-autostart=true -Dhomed=disabled \
    -Dhibernate=false -Defi=false -Dbootloader=disabled -Dtpm=false -Dnss-myhostname=false -Dnss-systemd=false -Dmachined=false \
    -Dportabled=false -Dmountfsd=false -Dnsresourced=false -Dstoragetm=false -Dsysinstall=false -Dpstore=false -Dbinfmt=false \
    -Dfirstboot=false -Dquotacheck=false -Dbacklight=false -Drfkill=false -Dvconsole=false -Dldconfig=false -Drandomseed=false \
    -Dimds=disabled -Dimportd=disabled -Dlogind=true -Dhostnamed=true -Dresolve=false -Dcreate-log-dirs=false
fi
ninja -C bw -t targets all | cut -d: -f1 | grep -E '(libsystemd-shared-[0-9]+\.a|libsystemd_static\.a|libc-wrapper\.a|libbasic\.a)$' > "$WORK/libs.txt"
ninja -C bw $(cat "$WORK/libs.txt") > "$WORK/ninja-libs.log" 2>&1 || { tail -5 "$WORK/ninja-libs.log"; exit 1; }
python3 "$HERE/link-extras.py" bw "$OUT/extras" "$WORK/libs.txt" \
  busctl oomctl localectl systemd-cgls systemd-cgtop systemd-path systemd-socket-activate timedatectl userdbctl \
  systemd-oomd systemd-localed systemd-timedated systemd-timesyncd systemd-userdbd systemd-userwork \
  systemd-xdg-autostart-generator systemd-xdg-autostart-condition systemd-time-wait-sync
echo "extras built in $OUT/extras; D-Bus policy files for the overlay come from $WORK/systemd/src"
