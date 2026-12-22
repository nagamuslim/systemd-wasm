#!/bin/bash
# ONE build for everything (core + what build-extras.sh used to build separately: the old split only existed because the extras needed no libmount).
# Builds the CORE of the wasm32 port (PID 1, executor, systemctl, journald, logind, networkd, resolved, hostnamed, tools) from the
# same patched systemd checkout build-extras.sh makes. Run build-extras.sh first (it clones+patches $WORK/systemd and makes $WORK/compat).
# Libraries come from apks (the distro way): util-linux (libmount, libblkid), zlib, openssl -> unpack them with `wasm-dep` or
# `apk extract` into $DEPS (prefix "/"): util-linux, zlib, xz, openssl, linux-pam, libarchive (libpam.a, 26 static modules, make-registry.py).
# Resumable. Output: $OUT/core/<program>
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
: "${SYSTEMD_TAG:=$(cat "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/SYSTEMD_TAG")}"   # the tag lives in source/build/SYSTEMD_TAG (Renovate bumps that file); env SYSTEMD_TAG overrides
WORK=${WORK:-$PWD/work-systemd}; OUT=${OUT:-$PWD/out}
: "${SYSROOT:?set SYSROOT to the wasm32 musl sysroot}"; : "${DEPS:?set DEPS to the dir the library apks were unpacked into}"
export SYSROOT WASMCC_LINUX_DEFS=1 COMPAT=$WORK/compat
export PKG_CONFIG_LIBDIR="$DEPS/lib/pkgconfig:$COMPAT/pc" PKG_CONFIG_SYSROOT_DIR="$DEPS"
mkdir -p "$OUT/core"; cd "$WORK/systemd"
sed -e "s#^pkg_config_libdir = .*#pkg_config_libdir = '$DEPS/lib/pkgconfig:$COMPAT/pc'#" "$COMPAT/wasm32.cross" > "$COMPAT/wasm32-core.cross"
if [ ! -d bc ]; then
  meson setup bc --cross-file "$COMPAT/wasm32-core.cross" -Dbuildtype=release -Db_pie=false -Db_lundef=false -Dmode=release -Dlibc=musl \
    -Dtests=false -Dfuzz-tests=false -Dman=disabled -Dhtml=disabled -Dtranslations=false -Dauto_features=disabled \
    -Dbpf-framework=disabled -Dvmlinux-h=disabled -Dlibmount=enabled -Dblkid=enabled -Dzlib=enabled -Dopenssl=enabled -Dpam=enabled \
    -Dsplit-bin=false -Dinitrd=false -Dkernel-install=false -Dlink-udev-shared=false -Dlink-executor-shared=false -Dlink-systemctl-shared=false \
    -Dlink-networkd-shared=false -Dlink-timesyncd-shared=false -Dlink-journalctl-shared=false -Dlink-boot-shared=false -Dlink-portabled-shared=false \
    -Dstatic-libsystemd=true -Dstatic-libudev=true \
    -Dlogind=true -Dhostnamed=true -Dresolve=true -Dnetworkd=true -Dsysusers=true -Dtmpfiles=true -Duserdb=true -Dsysext=true -Dutmp=true \
    -Dlocaled=true -Dmachined=false -Dportabled=false -Dtimedated=true -Dtimesyncd=true -Dcoredump=false -Doomd=true \
    -Dpstore=false -Dbinfmt=false -Dvconsole=false -Dfirstboot=false -Drandomseed=false -Dbacklight=false -Dquotacheck=false -Dstoragetm=false \
    -Dhwdb=false -Drfkill=false -Dxdg-autostart=true -Denvironment-d=true -Dnsresourced=false -Dnss-myhostname=false -Dnss-systemd=false \
    -Defi=false -Dtpm=false -Dsysinstall=false -Dhibernate=false -Dldconfig=false -Dgshadow=false -Dmountfsd=false \
    -Dkmod=disabled -Dseccomp=disabled -Dselinux=disabled -Dacl=disabled -Daudit=disabled -Dlibarchive=enabled -Dxz=enabled -Dlz4=disabled -Dzstd=disabled \
    -Ddbus=disabled -Dlibcrypt=disabled -Dremote=disabled -Dimds=disabled -Dimportd=disabled -Dnspawn=disabled -Dvmspawn=disabled \
    -Drepart=disabled -Dsysupdate=disabled -Dhomed=disabled -Dbootloader=disabled -Dukify=disabled -Danalyze=true \
    -Dcreate-log-dirs=false -Dbump-proc-sys-fs-nr-open=false -Dbump-proc-sys-fs-file-max=false
fi
ninja -C bc -t targets all | cut -d: -f1 | grep -E '(libsystemd-shared-[0-9]+\.a|libsystemd-core-[0-9]+\.a|libsystemd_static\.a|libc-wrapper\.a|libbasic\.a)$' > "$WORK/libs-core.txt"
ninja -C bc $(cat "$WORK/libs-core.txt") > "$WORK/ninja-core-libs.log" 2>&1 || { grep -E "error|FAILED" "$WORK/ninja-core-libs.log" | head -10; exit 1; }
# libssl/libcrypto are linked into systemd-resolved ONLY (DNS-over-TLS; openssl-force.o keeps the symbols the dlopen-style code needs), everything else stays small
export EXTRA_LIBS="$DEPS/lib/libmount.a $DEPS/lib/libblkid.a $DEPS/lib/libarchive.a $DEPS/lib/libz.a $DEPS/lib/liblzma.a"
WANT="systemd systemd-executor systemctl systemd-journald journalctl systemd-logind loginctl systemd-sysusers systemd-tmpfiles systemd-cat systemd-run
  systemd-notify systemd-analyze systemd-escape systemd-sysext systemd-resolved resolvectl systemd-hostnamed hostnamectl systemd-user-runtime-dir
  systemd-user-sessions networkctl systemd-networkd-wait-online systemd-network-generator
  busctl oomctl localectl timedatectl userdbctl systemd-cgls systemd-cgtop systemd-path systemd-socket-activate systemd-oomd systemd-localed
  systemd-timedated systemd-timesyncd systemd-userdbd systemd-userwork systemd-time-wait-sync systemd-xdg-autostart-generator systemd-xdg-autostart-condition"
HAVE=""; for t in $WANT; do if ninja -C bc -t query "$t" >/dev/null 2>&1; then HAVE="$HAVE $t"; else echo "NOTE: $SYSTEMD_TAG has no target '$t' (renamed/removed upstream?) - skipped"; fi; done
# PAM: pam_systemd comes from this tree; the other 26 modules and libpam come from the linux-pam apk. make-registry.py builds the static registry
# (libpam finds modules through it: there is no dlopen). Programs that call pam_start() (the executor, for PAMName=) link it, nobody else.
mkdir -p "$OUT/pam"
PAMOBJS=$(ninja -C bc -t commands pam_systemd.so | tail -n +1 | tr ' ' '\n' | grep -E '\.o$' | grep 'pam_systemd.so.p' | sort -u)
[ -n "$PAMOBJS" ] || { echo "no pam_systemd objects found (is -Dpam=enabled?)" >&2; exit 1; }
ninja -C bc $PAMOBJS > "$WORK/ninja-pam.log" 2>&1 || { grep -E "error|FAILED" "$WORK/ninja-pam.log" | head; exit 1; }
(cd bc && wasm-ld-19 -r -o "$OUT/pam/pam_systemd.o" $PAMOBJS)
python3 "$DEPS/lib/pam-static/make-registry.py" "$DEPS/lib/pam-static" "$OUT/pam/libpam-static.a" "pam_systemd.so=$OUT/pam/pam_systemd.o"
PAM_TARGETS="systemd-executor"
HAVE_PLAIN=$(for t in $HAVE; do case " systemd-resolved $PAM_TARGETS " in *" $t "*) ;; *) echo $t;; esac; done)
# v262 and older build systemd-networkd as its own program (v263 makes it a symlink to networkctl, handled below)
ninja -C bc -t commands systemd-networkd 2>/dev/null | grep -q 'ln -fs networkctl systemd-networkd' || { ninja -C bc -t query systemd-networkd >/dev/null 2>&1 && HAVE_PLAIN="$HAVE_PLAIN systemd-networkd"; }
python3 "$HERE/link-extras.py" bc "$OUT/core" "$WORK/libs-core.txt" $HAVE_PLAIN
for t in $PAM_TARGETS; do case " $HAVE " in *" $t "*) EXTRA_LIBS="$EXTRA_LIBS $OUT/pam/libpam-static.a $DEPS/lib/libpam.a" python3 "$HERE/link-extras.py" bc "$OUT/core" "$WORK/libs-core.txt" $t;; esac; done
case " $HAVE " in *" systemd-resolved "*)
  wasmcc -Os -I"$DEPS/include" -c "$COMPAT/openssl-force.c" -o "$COMPAT/openssl-force.o"
  EXTRA_OBJS="$COMPAT/openssl-force.o" EXTRA_LIBS="$EXTRA_LIBS $DEPS/lib/libssl.a $DEPS/lib/libcrypto.a" python3 "$HERE/link-extras.py" bc "$OUT/core" "$WORK/libs-core.txt" systemd-resolved;; esac
# v263: systemd-networkd is no longer its own program - meson makes it `ln -fs networkctl systemd-networkd` (one multicall binary)
ninja -C bc -t commands systemd-networkd 2>/dev/null | grep -q 'ln -fs networkctl systemd-networkd' && ln -sf networkctl "$OUT/core/systemd-networkd"
# v263: systemd-user-sessions is only built with HAVE_PAM (it was unconditional in 262); there is no libpam apk yet, so it is skipped
echo "core built in $OUT/core"
