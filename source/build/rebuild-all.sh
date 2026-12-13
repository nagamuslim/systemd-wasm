#!/bin/bash
set -e
export SYSROOT=/home/claude/work/sysroot
cd /home/claude/work/systemd; rm -f build-wasm/systemd-networkd build-wasm/networkctl build-wasm/systemd-networkd-wait-online build-wasm/systemd-network-generator build-wasm/systemd-journald build-wasm/journalctl build-wasm/systemd-logind build-wasm/loginctl build-wasm/systemd-sysusers build-wasm/systemd-tmpfiles; rm -f build-wasm/systemd-executor build-wasm/systemctl
ninja -C build-wasm src/shared/libsystemd-shared-262.a src/core/libsystemd-core-262.a 2>&1 | grep -E "error|FAILED" || true
/home/claude/work/rebuild.sh | tail -1
python3 /home/claude/work/link-static.py systemd-journald journalctl systemd-logind loginctl systemd-sysusers systemd-tmpfiles systemd-cat systemd-run systemd-notify systemd-analyze systemd-escape systemd-sysext systemd-resolved resolvectl systemd-hostnamed hostnamectl systemd-user-runtime-dir systemd-user-sessions systemd-networkd networkctl systemd-networkd-wait-online systemd-network-generator | grep -v "^ok" || true
bash /home/claude/work/mk-sdroot2.sh | tail -2
