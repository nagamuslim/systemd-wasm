#!/bin/bash
set -euo pipefail
export PATH=/home/claude/work/llb:$PATH
mkdir -p /home/claude/work/llb
for t in clang clang++ ld.lld wasm-ld lld llvm-ar llvm-nm llvm-objcopy llvm-objdump llvm-strip llvm-readelf llvm-strings llvm-ranlib; do ln -sf /usr/bin/$t-19 /home/claude/work/llb/$t; done
cd /home/claude/work/linux
[ -f .config ] || make HOSTCC=clang defconfig
for f in /home/claude/kw/buildkit/config/kernel-extra.config /home/claude/work/systemd-extra.config; do
  grep -v '^#' $f | grep . | while read -r o; do scripts/config --enable "$o"; done
done
make HOSTCC=clang olddefconfig
for o in RD_GZIP RD_BZIP2 RD_LZMA RD_XZ RD_LZO RD_LZ4 RD_ZSTD; do grep -E "^(# )?CONFIG_$o[= ]" .config; done
make HOSTCC=clang -j"$(nproc)" vmlinux.wasm
ls -la vmlinux.wasm && cp vmlinux.wasm /home/claude/out/vmlinux-systemd-rd.wasm && cp .config /home/claude/out/kernel-systemd-rd.config
echo KBUILD-DONE
