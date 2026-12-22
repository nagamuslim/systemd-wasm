#!/bin/bash
# stage-libsystemd.sh - turn the tree build-core.sh just built into a "libsystemd" library for other builds (dbus-broker needs sd-bus/sd-event/sd-daemon).
# Writes into $DEPS (prefix "/"): lib/libsystemd.a (libsystemd_static + libbasic + libc-wrapper + the port's compat objects merged), include/systemd/*.h,
# lib/pkgconfig/libsystemd.pc and systemd.pc. This is why dbus-broker is built by systemd-wasm's CI and not by the distro repo's: the library only exists
# once the (patched) systemd has been built, and systemd itself does not need dbus to build - only to run.
set -e
: "${WORK:?}"; : "${DEPS:?}"; B=$WORK/systemd/bc; C=$WORK/compat
mkdir -p "$DEPS/lib/pkgconfig" "$DEPS/include/systemd"
cp "$WORK"/systemd/src/systemd/*.h "$DEPS/include/systemd/"; cp "$B"/src/systemd/*.h "$DEPS/include/systemd/" 2>/dev/null || true
LW=$(find "$B" -name 'libc-wrapper*.a' | head -1)
rm -f "$DEPS/lib/libsystemd.a"
llvm-ar-19 -M <<M
create $DEPS/lib/libsystemd.a
addlib $B/src/libsystemd/libsystemd_static.a
addlib $B/src/basic/libbasic.a
addlib $LW
addlib $C/libucontext.a
addmod $C/mmap_shim.o
addmod $C/wasm_compat.o
save
end
M
V=$(tr -d ' \n' < "$WORK/systemd/meson.version")
printf 'prefix=/\nlibdir=${prefix}/lib\nincludedir=${prefix}/include\nName: libsystemd\nDescription: systemd %s wasm32 static client library (sd-bus, sd-event, sd-daemon...)\nVersion: %s\nLibs: -L${libdir} -lsystemd -lm -Wl,--wrap=ftruncate -Wl,--wrap=fsync -Wl,--wrap=fdatasync\nCflags: -I${includedir}\n' "$V" "${V:-0}" > "$DEPS/lib/pkgconfig/libsystemd.pc"
printf 'prefix=/\nName: systemd\nDescription: systemd\nVersion: %s\nsystemuidmax=999\nsystemdsystemunitdir=/usr/lib/systemd/system\nsystemdsystemconfdir=/etc/systemd/system\nsystemduserunitdir=/usr/lib/systemd/user\ncatalogdir=/usr/lib/systemd/catalog\n' "${V:-0}" > "$DEPS/lib/pkgconfig/systemd.pc"
echo "libsystemd $V staged in $DEPS ($(du -h "$DEPS/lib/libsystemd.a" | cut -f1))"
