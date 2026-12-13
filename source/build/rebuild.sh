#!/bin/bash
# rebuild all 3 binaries, install into sdroot, repack initramfs
export SYSROOT=/home/claude/work/sysroot
cd /home/claude/work/systemd && ninja -C build-wasm systemd-executor systemctl 2>&1 | grep -E "error|FAILED" ; /home/claude/work/link-pid1.sh | tail -1
B=/home/claude/out/systemd-262.2-wasm32; S=/home/claude/work/systemd/build-wasm; R=/home/claude/sdroot
cp $S/systemd $S/systemd-executor $S/systemctl $B/
install -m755 $B/systemd $R/usr/lib/systemd/systemd; install -m755 $B/systemd-executor $R/usr/lib/systemd/systemd-executor; install -m755 $B/systemctl $R/usr/bin/systemctl
/home/claude/work/mk-sd-initramfs.sh
