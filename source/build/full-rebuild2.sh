#!/bin/bash
export SYSROOT=/home/claude/work/sysroot PKG_CONFIG_LIBDIR=/home/claude/work/sysroot/lib/pkgconfig
cd /home/claude/work/systemd
ninja -C build-wasm -k 0 -j1 systemd systemd-executor systemctl systemd-journald journalctl systemd-logind loginctl systemd-sysusers systemd-tmpfiles systemd-cat systemd-run systemd-notify systemd-analyze systemd-escape systemd-sysext systemd-resolved resolvectl systemd-hostnamed hostnamectl systemd-networkd networkctl systemd-networkd-wait-online systemd-network-generator systemd-user-runtime-dir systemd-user-sessions pam_systemd.so.p/src_login_pam_systemd.c.o > /home/claude/full-rebuild2.ninja.log 2>&1
python3 /home/claude/work/pamstatic/build2.py > /home/claude/full-rebuild2.pam.log 2>&1
/home/claude/work/rebuild-all.sh > /home/claude/full-rebuild2.all.log 2>&1
echo FULL2-DONE >> /home/claude/full-rebuild2.all.log
