#!/bin/bash
# Static link of PID 1: meson only offers a dynamic (.so) link for `systemd`, which wasm cannot do.
set -e
export SYSROOT=/home/claude/work/sysroot
cd /home/claude/work/systemd/build-wasm
OBJS=$(ninja -t query systemd | sed -n 's/^ *\(systemd\.p\/[^ ]*\.o\)$/\1/p')
ninja $OBJS >/dev/null
/home/claude/work/compat/wasmcc-meson -o systemd $OBJS -Wl,--gc-sections -Wl,--wrap=ftruncate -Wl,--wrap=fsync -Wl,--wrap=fdatasync \
  /home/claude/work/compat/mmap_shim.o /home/claude/work/compat/wasm_compat.o \
  src/core/libsystemd-core-262.a src/shared/libsystemd-shared-262.a src/libsystemd/libsystemd_static.a \
  src/libc/libc-wrapper.a src/basic/libbasic.a -lm \
  $SYSROOT/lib/libmount-min.a $SYSROOT/lib/libblkid-min.a $SYSROOT/lib/libpam-static.a $SYSROOT/lib/libpam.a $SYSROOT/lib/libucontext.a
ls -la systemd
