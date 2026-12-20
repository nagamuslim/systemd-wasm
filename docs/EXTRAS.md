# Extras in initramfs-systemd3: BusyBox runit + more systemd programs

`scripts/build_base.py` builds `initramfs-systemd3.cpio.xz` from the checked-in `source/images/initramfs-systemd2.cpio.xz` plus overlays in
`inputs/`. Two new overlays follow that pattern. They are build inputs only: the output is still ONE initramfs (nothing extra is loaded at runtime).

| input | contents |
|---|---|
| `inputs/extra-busybox-runit.cpio.xz` | `/bin/busybox` rebuilt with `runsv runsvdir svlogd` (378 applets, the image's 375 + these), `usr/bin/{runsv,runsvdir,svlogd}` links, `busybox-runit.service` (runit-run style), `/etc/runit/runsvdir-start`, `/usr/lib/runit/runsvdir-exec-stop`, empty `/etc/sv` and `/var/service` |
| `inputs/extra-sdextras.cpio.xz` | `busctl oomctl localectl timedatectl userdbctl systemd-cgls systemd-cgtop systemd-path systemd-socket-activate`, `systemd-{oomd,localed,timedated,timesyncd,userdbd,userwork,time-wait-sync,xdg-autostart-condition}`, D-Bus policy for locale1/timedate1/oom1/timesync1, tzdata, `kbd-model-map`, NTP unit list, `sd-xdg-autostart.service` |

`build_base.py` also removes the `/dev/null` masks that `mk-sdroot2.sh` (MASK-UNBUILT) puts on oomd, timesyncd, time-wait-sync and userdbd, and links the units
exactly as `systemctl enable` would from their `[Install]` sections (oomd.service -> multi-user, oomd.socket + userdbd.socket -> sockets, timesyncd -> sysinit,
busybox-runit.service -> multi-user). `systemd-time-wait-sync` is left off, as upstream. `systemd-homed` and `systemd-modules-load` stay masked (not built).
`python3 scripts/build_base.py ROOT --no-extras` reproduces the previous image byte for byte.

## Rebuild the overlays
```
export SYSROOT=<wasm32 musl sysroot>            # e.g. tombl/distro rebuild-sysroot.sh; needs clang-19 lld-19 llvm-19 meson ninja gperf python3-jinja2
WASMCC_DIR=<dir with wasmcc> bash source/build/build-busybox-runit.sh      # -> out/busybox   (tombl/busybox 4ad91c87 + patches/busybox/0001 + busybox-runit.config)
bash source/build/build-extras.sh                                           # -> out/extras/*  (systemd v262.2 + patches 0001 + 0002; resumable)
python3 scripts/make_extras_overlays.py --extras out/extras --busybox out/busybox --systemd-src work-systemd/systemd --out inputs
python3 scripts/build_base.py .                                             # -> web/initramfs-systemd3.cpio.xz
```
Patches: `source/patches/0002-systemd-userdbd-socket-activate-wasm-clone.patch` (no `fork()`: workers are started with
`clone(CLONE_VM|CLONE_VFORK)` and write their own LISTEN_PID before `execve`); `source/patches/busybox/0001-runit-vfork-to-bb_clone.patch`
(runit applets still call `vfork()`, which this libc does not declare; they now use `bb_clone()`).

## Tests
`source/tests/extras_checks.py` (36 checks) is driver-independent. `python3 source/tests/run_tests.py --web WEBDIR extras` runs it with the
Node runtime (no browser). One check (stopping busybox-runit.service) is reported as SKIP when the console shell is itself supervised by that
service, which is the case on an image built with `--runit-terms` such as the shipped one: stopping the service would kill the shell.
The browser versions (`t9_extras.py`, `t7_suite.py`) were removed; their logic is `suite_t7.py` / `extras_checks.py`.

## Putting it in the base image instead (source route, NOT run)
`initramfs-systemd2` comes from `source/build/mk-sdroot2.sh` + `full-rebuild2.sh`, which use the original author's `/home/claude/work` tree
(libmount, PAM, OpenSSL archives) and could not be run without it. The edits would be:
1. `fetch.sh`: after the busybox fetch apply `patches/busybox/0001-...`, copy `busybox-runit.config` to `.config`; apply `patches/0002-...` after `0001` for systemd.
2. `configure-systemd.sh`: `-Doomd=true -Dlocaled=true -Dtimedated=true -Dtimesyncd=true -Duserdb=true -Dxdg-autostart=true` (keep `-Dhomed=disabled`).
3. `full-rebuild2.sh` ninja list + `rebuild-all.sh`/`link-static.py`: add the targets listed in `build-extras.sh`.
4. `mk-sdroot2.sh`: delete `systemd-oomd* systemd-timesyncd* systemd-time-wait-sync* systemd-userdb*` from MASK-UNBUILT, and in the `systemd-homed* systemd-userdbd*` mask line keep only homed; install the programs; copy the D-Bus files; add the enable links from `build_base.py`.
Then `build_base.py` no longer needs the two overlays.

## Not verified
Browser/phone (only the Node runtime was used), the `?with=` loader, oomd actually killing anything, timesyncd against a real internet server (only a local BusyBox ntpd),
HTTPS `wget` to real sites. The extras are built with musl faecef0 (tombl/distro), the base with the older musl pinned in fetch.sh; both are static binaries.
Two of the 36 checks (`systemctl stop ... Result=success`, `set-keymap leaves no failed unit`) also pass on an image without the extras, so they only guard against regressions.

## Terminals on BusyBox runit (optional)

`python3 scripts/build_base.py --runit-terms` (needs the runit extras above) runs the shells on `/dev/hvc1`.. under `runsvdir` instead of `terms.service`:

- `terms.service` is masked. It was a `Type=oneshot` that stayed in `multi-user.target`'s start transaction until every shell was active (`terms-start.sh` ends with `wait`).
- A drop-in `busybox-runit.service.d/terms.conf` runs `/usr/lib/runit/provision-terms` before `runsvdir`: one service `/var/service/shell-hvcN` per console that exists (probed once with a shell builtin).
- `/usr/lib/runit/shell-run` starts the shell with `setsid` and opens the tty in the new session, so it is the controlling terminal (Ctrl-C and job control work). Do not use `cttyhack`: it ignores the tty it is given and re-attaches to the kernel console `hvc0`.
- `sv status /var/service/*`, `sv restart /var/service/shell-hvc1` etc. work. `shell@.service` is still in the image.
- Measured in headless Thorium with 4x CPU throttling, 7 boots each: `multi-user.target` median 9.7 s -> 7.3 s, time to the first prompt unchanged (about 18 s: the shells still need the same CPU). Two of the seven runit boots were slow outliers (11.8 s and 12.5 s), cause not found. On a real phone the effect may be larger or smaller.
- `SYSLOGD=1 python3 scripts/make_runit_terms_overlay.py` adds a runit-supervised `busybox syslogd`. Experimental and off by default: on this kernel it starts but receives nothing sent with `logger`. `journalctl` already works (journald.conf.d/wasm.conf: `Storage=volatile`).
