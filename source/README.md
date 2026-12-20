# systemd v262.2 (stripped) on the tombl/linux wasm kernel  -  release 4

> Historical notes for the port's release 4 (initramfs-systemd2). The shipped initramfs-systemd3 differs: test fixtures were
> moved to extra-testfixtures, and /usr plus /etc extensions are handled by ../scripts/sysext/. The "usr-rw" overlay and the
> "bin/" and "rootfs/" folders mentioned below are not part of this package.

The build was originally tested in headless Chromium driven by Selenium. The current suite is `python3 tests/run_tests.py --web <web checkout>` (Node, no browser; groups core, extras, net, t7; 121 checks, 1 skipped, when it was written). `t8_compress.py` still uses the browser harness (`vmdrv.py`).

## What changed in this release
1. **/usr is writable even with sysext merged at boot** (apk, pip, installers). The image enables `systemd-sysext.service` at boot (like your base image) and a drop-in
   `/etc/systemd/system/systemd-sysext.service.d/10-mutable.conf` sets `SYSTEMD_SYSEXT_MUTABLE_MODE=ephemeral` (also for confext). Verified: `/usr` is an `rw` overlay with an upper layer under
   `/run/systemd/sysext/`; create, mkdir, overwrite a lower file, rename over a lower file, delete a lower file (whiteout) and symlink all succeed, and the `hello` extension keeps working.
   Changes vanish on reboot. NOTE: `yes`/`auto` modes do NOT work (ramfs root cannot hold the overlay upper dir) - do not use them. This replaces the `usr-rw` workaround overlay: load with `?without=usr-rw`.
2. **Initramfs compression**: the kernel now has RD_GZIP/BZIP2/LZMA/XZ/LZO/LZ4/ZSTD. Booted OK: raw, .gz, .zst, .xz, .lz4, .bz2, .lzma (4-6 s to shell each).
   initramfs-systemd2: raw 37.3 MB, gz 12.4, lz4 14.5, zst 5.5, **xz 4.6**. Mixed concatenation works (xz base + gz overlay + raw overlay) **only if each compressed part is NUL-padded to a 4-byte
   boundary** (a raw cpio after a compressed one must be aligned): use `build/pad-cpio.py OUT part...`. `build/compress-initramfs.sh IN.cpio` makes the variants.
3. **Kernel**: your kit's proposed `kfree_const` fix (0002) applied: the `WARNING: mm/slub.c ... free_vfsmnt` is gone (0 warnings in the boot tested). Decompressors added.
4. **systemd-resolved and systemd-hostnamed are enabled and tested.**
   - resolved: stub at 127.0.0.53, `/etc/resolv.conf` -> `/run/systemd/resolve/stub-resolv.conf`, `/etc/systemd/resolved.conf.d/10-wasm.conf` (FallbackDNS empty so nothing leaks to public resolvers; LLMNR/mDNS/DNSSEC/DoT off; cache on; reads /etc/hosts).
     Upstream DNS comes from networkd: `DNS=` in the `.network` file is pushed to resolved (verified end to end with `build/../minidns`: query -> resolved -> link DNS server -> answer; second query served from cache).
     NOTE 1: resolved sends an AAAA query next to every A query: your DNS adapter must answer AAAA promptly (empty NOERROR is enough), otherwise each lookup waits for a timeout.
     NOTE 2: if an overlay ships its own static `/etc/resolv.conf` (as your `net` overlay may), it replaces the stub link and libc then bypasses resolved. Remove that file from the overlay to use resolved.
   - hostnamed: `hostnamectl`, `set-hostname` (updates /etc/hostname and the kernel hostname). It exits after ~30 s idle and is re-started on demand by **systemd** (dbus-daemon runs with `--systemd-activation`; no fork needed). Verified: active -> inactive -> active.
   - Image has `/etc/hostname` (systemd-wasm) and `/etc/hosts`. Build switch: `WITH_RESOLVED=0 build/mk-sdroot2.sh` leaves them disabled and uses a static resolv.conf (192.0.2.1).
5. **resolved DNS-over-TLS (DoT) is available** (OFF by default). systemd is built with OpenSSL (3.5.7 from your apk), bound statically: the loaders are weak references and only
   `systemd-resolved` links libssl/libcrypto (via `build/compat/openssl-force.o`), so every other binary stays small (resolved 1.6 -> 5.0 MB; networkd unchanged).
   Enable: `printf '[Resolve]\nDNSOverTLS=yes\n' > /etc/systemd/resolved.conf.d/20-dot.conf; systemctl restart systemd-resolved` (or `opportunistic`).
   Verified with a local DoT server (`/usr/bin/minidot`, test fixture): handshake TLS 1.3, A and AAAA queries over TLS, answer via the link DNS server.
   **Resolved verifies the server certificate** (including the server IP/name): an untrusted certificate is refused and no query is sent (verified). So a CA store is required in the guest
   (OpenSSL default: `/etc/ssl/cert.pem` or `/etc/ssl/certs/`; your `net` overlay already provides these). The DNS server address must match a SAN, or be configured as `DNS=IP#name`.
   Plain DNS-over-TCP needs no OpenSSL and already works. Tor note: DoT is TCP, so it can traverse your raw-stream path (port 853); your synthetic UDP DNS at 192.0.2.1 does not speak TLS, so leave DoT off unless you add a DoT upstream.

## Archive layout
images/ (kernel + initramfs variants) - bin/ (every binary in the image) - services/ (all unit files + drop-ins as installed) - rootfs/ (full tree) - patches/ build/ pam/ dbus/ harness/ tests/ - MANIFEST.txt

## What works
PID 1 + executor; cgroup v2 per unit; systemctl without flags; journald (volatile, journalctl reads back); tmpfiles; sysusers; dbus-daemon 1.14.10 (socket activated);
logind/loginctl; networkd (static, veth/dummy); systemd-run/analyze; sysext+confext (directory extensions); PAM (Linux-PAM 1.7.4 static, 27 modules incl. pam_unix/pam_systemd),
root and non-root sessions, per-user manager user@UID.service.

## Known limitations
No-MMU: fork() returns ENOSYS (generators, namespaces, many sandbox options, importd/import tools unavailable). No udev. Image-based sysext (.raw) unsupported (no loop device).
sysext does not read tar archives in v262 (libarchive support is planned, not in this release). Journal is volatile (RAM). Test fixtures in the image (pamuser/wasmpass, hello sysext, veth/dummy netdevs) - remove for real use.
Not tested: DHCP, timesyncd, seccomp/BPF, >1 CPU, browsers other than headless Thorium.
