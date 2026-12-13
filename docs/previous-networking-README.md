# systemd-wasm in the browser: terminal UI + transparent networking over Webtor/Tor

A systemd 262 userland on a tombl-style Linux wasm kernel (7.1.5+, built with clang 19), booted by `sdnetweb/terminal.html`.
Guest networking is carried over Tor (Webtor, a Tor client compiled to wasm, reaching the network through Snowflake).
This file was rewritten for the current package. Statements are marked **verified** (I ran it in headless Thorium 138 on a 1-core sandbox),
**from source** (read in the code, not run) or **unverified**.

## 1. Run it

Needs a **secure context** (https or `http://localhost` / `127.0.0.1`) and **cross-origin isolation** (COOP + COEP) for SharedArrayBuffer.

| how | command | notes |
|---|---|---|
| plain Python server | `unzip -q systemd-wasm-networking.zip 'sdnetweb/*'` then `python3 -m http.server 8765 --bind 127.0.0.1 -d sdnetweb`, open `http://127.0.0.1:8765/terminal.html` | sends no COOP/COEP; `coi-serviceworker.js` supplies them (first visit registers it and reloads once). **verified** |
| straight from the zip | `unzip -p systemd-wasm-networking.zip scripts/serve_zip_multi.py > serve_zip_multi.py` then `python serve_zip_multi.py systemd-wasm-networking.zip` (port 8765, `/` opens terminal.html) | sends COOP/COEP itself, so the service worker does nothing. **verified** |
| newer image | `scripts/make-image-zip.sh <extracted systemd-wasm-port>/ image-v5.zip` then `python serve_zip_multi.py image-v5.zip systemd-wasm-networking.zip` | the FIRST zip that has a file wins |
| static host (GitHub Pages, EdgeOne Pages, ...) | upload the CONTENTS of `sdnetweb/` (terminal.html, dual-net.js, runtime/, vendor/, webtor-fix/, the .cpio files, coi-serviceworker.js) into one folder, root or not | the host cannot send headers, so the coi service worker is used. All paths are relative to the page, so any folder works. **Verified:** page + files at a site root, in a sub-path (`/sub/app/`) and in the unzipped package (`/sdnetweb/`). **GitHub Pages / EdgeOne themselves not tested by me.** |

Earlier versions used root-absolute paths (`/runtime/...`); they only worked at a domain root. Change made after a report of a static host where every file was a 404 (Diag: 51/51 failed).

`coi-serviceworker.js` is gzuidhof/coi-serviceworker v0.1.7 (MIT). First-visit race, seen once in 3 fresh-profile loads: the page can stay non-isolated until you
refresh. A small guarded fallback reload is included; it did not get a chance to prove itself (the race did not recur in 12 further loads).

### If the page sits on "starting" with an empty terminal
The page script is a module with static imports. If ANY imported file is missing (404), served with the wrong type (an HTML 404/SPA page, or
`text/plain` instead of JavaScript), or truncated, the whole script silently never runs: badge `starting`, `Tor: …`, no terminal. **Verified** by reproducing all three.
If EVERY file fails, Diag also looks one folder down and says so when the files are under `sdnetweb/` (the unzipped package layout), or otherwise tells you the page needs the folder content next to it. Tap **Diag** (or wait 8 s, it opens by itself): it fetches every file the page needs, names the failing ones and says why, and **Copy report** gives you a text
report. Typical causes on static hosts: a file that was not uploaded (size limit, ignored folder), `.js` not served as JavaScript, a 404 rewritten to `index.html`,
`.wasm` not served as `application/wasm`.

## 2. The page

Header: the **state pill** (`starting` / `running`), the **Tor pill**, three **status dots** (COOP, COEP, Isolated) and the buttons **Copy**, **Tests**, **Keys**, **Tor ↻**, **Debug**, **Reboot**.
Clear is in the bottom keys bar, right after **Ctrl** (on the Network log tab it empties the log). On touch screens the header Copy/Keys are hidden because the bottom bar has them.
* **Status dots.** Green/amber/red dots that grow into a pill on hover (tap on touch): COOP `same-origin`, COEP `require-corp` or `credentialless`, Isolated `yes`. COOP/COEP are read from the headers of a fresh request for the page, so they include what the service worker adds. Verified for: plain server + service worker (COEP `credentialless`), server headers (`require-corp`), neither (all red, badge `not isolated`).
* **State pill popover.** Hover (or tap) `starting`/`running`: stages with times, every initramfs part with `waiting / loading / done` and a progress bar (percentage only when the server sends a plain Content-Length), the wasm files the page saw, kernel line count, how many Web Workers were created. Verified with a deliberately slow server.
* **Debug** (bottom sheet; **Tall** makes it full height): **Boot** (same text as the popover, plus a **host heartbeat**: every 10 s the page GETs `runtime/dist/worker.js` and logs status and milliseconds), **Kernel**, **Files** (checks every file the page needs, names failures, **Copy** gives a text report). It opens by itself on **Files** if the page script has not started after 8 s.
* **Kernel console.** By default the kernel gets its own virtio console: hvc0 = Debug > Kernel (output only, no tab), and the shells run on hvc1.. which the tabs call **Terminal 1, 2, 3** (hvc1, hvc2, hvc3 underneath). All kernel and systemd messages, including later ones (RCU stalls, `echo x > /dev/kmsg`), go there and the terminals stay clean; `quiet` is no longer passed. Verified: the three shells answer on `/dev/hvc1..3`, `/proc/consoles` shows hvc0, the post-boot kmsg line appears only in the panel, `shell.service` is masked. `?kernel=term` restores the old layout (kernel text in Terminal 1, `quiet`, shells on hvc0..; tabs Terminal 1,2,3). `terms` is at most 7 in the default layout.
* **Tor ↻** closes the Tor client and starts a new one (guest connections in flight fail). Its code path was verified; it was NOT tested against a live Tor network.
* **Crash details.** The runtime reduces a failing Web Worker to the text `worker failed`. The page wraps `Worker` to count workers and keep the real `message / file:line` of error events, and on a crash it waits up to 2.5 s for two probes: a fresh GET of the worker script and the heartbeat. They are printed after `[machine crashed: ...]`, in the Network log and in Debug > Boot. **Verified (headless Chrome):** when the host starts answering 404 for `worker.js`, the next spawned process crashes the machine with exactly `message="" file=?:0 (worker #N of N created)` and the probe says `HTTP 404`. A user-reported crash showed that same signature on worker #1 of 1 with no kernel output, so a worker script that could not be loaded is a candidate there; the heartbeat/probe lines will show whether the host answered at that moment (nothing is proven for that device).

URL parameters (combine with `&`):

| param | effect |
|---|---|
| `cpus=N` | vCPUs (1..64). Default: all host threads (`navigator.hardwareConcurrency`); `cpus=1` = one CPU |
| `terms=3` | number of terminals/tabs, each its own virtio console and shell (1..7, or 1..8 with `kernel=term`) |
| `kernel=term` | old layout: kernel messages in Terminal 1 with `quiet`; default is the kernel console (Debug > Kernel) |
| `with=a,b` / `without=a,b` / `cpio=/a.cpio,/b.cpio` / `base=/x.cpio.xz` | overlay selection (section 4); `without=terms` drops either terms overlay |
| `full=1` | same as `with=python` (the Python overlay is NOT in this package, see section 4) |
| `verbose=1` | systemd at info level, to the kernel console (or Terminal 1 with `kernel=term`) |
| `fs=14` | font size |
| `boot=0` | load the page without booting |
| `bridge=..&fp=..&cache=..` / `mode=ws\|webrtc` / `webtor=<dir>` / `fetchports=80` / `hostmap=name=host` / `allowprivate=1` | network layer, see `dual-net.js` |

`index.html` in `sdnetweb/` just redirects to `terminal.html` and keeps the query string, so a folder URL such as `https://host/sdnetweb/` works.

## 3. CPUs, scheduling and known kernel behaviour

* The kernel is SMP-capable (`NR_CPUS` 64, `HZ=100`); the page decides the vCPU count (previously hard-coded to 1). Each vCPU is a Web Worker. You reported 8 CPUs booting; I booted 1, 4 and 8 vCPUs
  in headless (all reached the prompt), on a single physical core.
* **Scheduling is cooperative for user code (from source, `arch/wasm/kernel/irq.c`).** A running wasm user program cannot be interrupted; timers are polled on kernel entry or when a CPU goes idle.
  A CPU-bound job that makes no syscalls (e.g. an `awk` loop) therefore starves the kernel's own threads. Run for longer than the RCU stall timeout (21 s here) and the kernel prints
  `rcu: INFO: rcu_sched detected stalls ... kthread starved`. **Verified**: 8 and 7 long hogs on 8 vCPUs gave 2 such reports in total; 15 s runs gave none. These are warnings, not a kernel panic.
  Leaving a vCPU free did not prevent it in my (single-core) test. Short jobs are fine.
* **Workers scale with vCPUs (measured, headless Chrome 138, 1-core sandbox).** Every task is a Web Worker: 41 workers at the idle prompt with 1 vCPU, 103 with 8 vCPUs (about 9 more per extra vCPU: per-CPU kernel threads);
  running python/ensurepip adds about 3. A phone's thread/memory limits may bite long before a desktop's. One user run (Android, 8 vCPUs, DoT default) ended with `[machine crashed: worker failed]`
  during `python3 -m ensurepip` after `apk add python git`, while 1-vCPU runs of the same steps had worked. That message is the runtime's fallback for a Worker `error` event that carries no text (`runtime/dist/endpoint.js`);
  the page was still alive to print it, which to me looks like a worker failing rather than the whole tab being killed (my reading, unverified). Not reproduced: `ensurepip --upgrade` took 3 s on 8 vCPUs here.
  Cause unknown (worker/thread limit, memory, or an SMP bug are all possible). On phones try `?cpus=2` or `?cpus=4`.
* One early 4-vCPU boot of yours stalled with RCU messages before reaching the prompt; I could not reproduce that and do not know the cause (browser thread starvation is my guess, unverified).
* `sh: vfork: Not supported` appeared once in your 8-CPU run. **Not reproduced** (no `vfork` errors in any of my runs); cause unknown.
* Every boot logs 10 `error running user module: RangeError: WebAssembly.Table.get(): invalid address 268435473 ...` in the browser console (from `switch_entry` in `runtime/dist/worker.js`, the clone-callback path),
  and 9 zombie `(systemd-journ/netwo/resol/login x6)` processes remain, as in your `top`. Probably related; not proven. Harmless so far: all services run.
* **Kernel design (from source, tombl/linux `arch/wasm` at the revision distro pins; this package's kernel is a different build with the same strings):** no MMU (`config MMU def_bool n`); one shared wasm memory
  for the kernel; every task is its own Web Worker and a virtual CPU is a token handed between them; each user process is a separate wasm instance with its own memory; `fork` copies the parent's memory (no copy-on-write),
  threads and `vfork` share it. The kernel image is byte-identical to `images/vmlinux-systemd-rd.wasm` in `systemd-wasm-port` (same md5). `CONFIG_RD_XZ=y`: the kernel unpacks the `.xz` initramfs itself.
  systemd reports `-XZ` because it was built without liblzma; that is unrelated to initramfs loading.
* `mmap`: the lowland guide says it returns ENOSYS in the official kernel; `extra-pyshim.cpio` carries a shim for Python. Not re-checked for this kernel.

## 4. Overlays (initramfs parts appended after the base, each NUL-padded to 4 bytes so xz and raw cpio mix; later parts win)

| name | file | what |
|---|---|---|
| base | `initramfs-systemd2.cpio.xz` | the systemd image (xz, 44 MiB unpacked) |
| netcfg-adguard (**default**) | `extra-netcfg-adguard.cpio` | eth0 192.0.2.2/24, gateway 192.0.2.1, `DNS=94.140.14.14#dns.adguard-dns.com`, `94.140.15.15#...`, `DNSOverTLS=yes`, `Domains=~.` (rebuild: `python scripts/make_adguard_overlay.py`) |
| netcfg (opt-in) | `extra-netcfg.cpio` | the previous default: same address, `DNS=192.0.2.1` (the page's synthetic DNS). Use `?without=netcfg-adguard&with=netcfg` |
| netcfg-dot (opt-in) | `extra-netcfg-dot.cpio` | Cloudflare + Quad9 over DoT (`?with=netcfg-dot`) |
| nofixtures | `extra-nofixtures.cpio` | masks the image's test units and veth/dummy netdevs |
| net | `extra-net.cpio` (14 MB) | curl, openssl, apk-tools, CA store, trust env, default repo `https://assets.low.land/...` |
| keys | `extra-keys.cpio` | apk public key (`scripts/site.rsa.pub`) |
| terms-kc (**default**) | `extra-terms-kc.cpio` | kernel-console layout: shells on hvc1..hvc7 (probed by `terms-start.sh`, which now RETRIES `systemctl start` for up to ~2 min), the image's `shell.service` (which runs on `/dev/console` = hvc0) is masked. Rebuild: `python scripts/make_terms_kc_overlay.py` |
| terms (opt-in) | `extra-terms.cpio` | the old layout for `?kernel=term`: shell on hvc0 plus one per extra console |
| pyshim | `extra-pyshim.cpio` | mmap shim for `apk add python` |
| sysext | `extra-sysext.cpio` | tmpfs-backed mutable /usr that survives `systemd-sysext refresh`, plus `sysext-load/unload/list/apk` |
| python | **not included** | `extra-python.cpio` (72.5 MB, preinstalled python + pip) was removed to keep the package small. `full=1` / `with=python` will 404 until you add it |

## 5. DNS

Default: resolved queries AdGuard over DNS-over-TLS (port 853, reached by literal IP through the raw Tor path), so answers are real IPs.
* **Verified here:** the file is applied; `resolvectl status eth0` shows `+DNSOverTLS`, both servers and `Domains=~.`; the opt-out gives `DNS=192.0.2.1`.
* **Not verified by me:** an actual DoT lookup (no Tor access from my sandbox). Your pasted notes report it working (TLS 1.3, `Verification: OK`), first query about 28 s (cold Tor circuit + TLS).
* A user log (8 vCPUs, Android): `resolvectl query` of a new name took 7.8 s the first time, 0.5 s for the next new name, ~18 ms from cache; an `apk add` of a not-yet-resolved name then failed once with
  `DNS: transient error (try again later)` and worked on retry. My reading: a cold DoT lookup through Tor can take longer than the libc resolver's patience (musl's default is about 5 s per try; unverified for apk). Resolve the name first
  (`resolvectl query assets.low.land`) or retry. `/etc/resolv.conf` is the stub symlink and has no `options timeout:`; I did not change that.
* Trade-offs: AdGuard sees every name you look up (not your IP); the old default let the Tor exit resolve names. A command run right after boot can time out while the first DoT query is cold:
  run `resolvectl query example.com` first. AAAA records are returned although there is no IPv6 route (connections fall back to IPv4; curl did in your notes). Port-80 traffic is still sent by name through `webtor.request()` (unverified whether the name reaches AdGuard).
* Other DoT facts (verified earlier against a local server): a wrong name in `DNS=IP#name` is refused (needs the CA store from `net`); `DNSOverTLS=yes` pointed at the adapter 192.0.2.1 fails closed; after changing DoT mode at runtime restart resolved;
  `resolvectl dns/dnsovertls` setters fail (networkd is not on D-Bus), configure the `.network` file and `networkctl reload`; the raw path refuses private/reserved literal IPs unless `allowprivate=1` or `hostmap`.

## 6. sysext layering with BusyBox only
    sysext-load NAME URL_or_PATH [SHA256]    sysext-unload NAME    sysext-list    sysext-apk NAME [apk opts] PKG...
    scripts/build-sysext-cpio.sh DIR NAME    # host side
Layers stack by NAME, later names win. Only /usr and /opt are layered. The image's `ephemeral` mode drops the writable layer on every refresh; the `sysext` overlay mounts a tmpfs at
`/var/lib/extensions.mutable` and uses `mutable=yes`, which persists (verified earlier).

## 7. Upload fix
`webtor-fix` = webtor patches 1-5 + 7: uploads of 150 KB - 5 MB byte-exact (all failed before). See `patches/UPSTREAM-ISSUE-webtor-subtle-tls.md`; how the Webtor wasm was built: `patches/BUILD-WEBTOR.md` (both kept unchanged).

## 8. Known problems seen on real devices (user-reported)
* **8 vCPUs on a phone:** one boot printed RCU stalls for minutes with PID 1 itself the stalled task on one CPU, and `systemctl: Failed to start shell@hvc1.service: Socket not connected` while PID 1 did not answer; with the old helper (no retry) that tab got no shell. That is why `terms-start.sh` retries; **verified** by forcing three failures per console (all shells active after 11 s). The stall itself is unexplained; `?cpus=2` or `?cpus=4` is the first thing to try (unverified).
* **DNS episode:** one session had `resolvectl query` failing and `apk add` giving `DNS: transient error` several times, `openssl s_client 94.140.14.14:853` ending in `Connection refused` while `curl https://1.1.1.1` (443) worked in the same minute; later lookups worked. The guest sees `Connection refused` for any failed Tor connect, so the reason (circuit, exit policy, timeout) is unknown. Try **Tor ↻** (new circuit; untested against live Tor) or `with=netcfg` for the old synthetic DNS.
* **uBlock Origin "ClickFix" banner** after pressing a Copy-view button: those buttons write terminal text (which contained shell commands) to the clipboard. My reading, unverified: that heuristic fired. Long-press selecting in the Copy view and using the system copy menu does not call the clipboard API.

## 9. Not done / limits
* No IPv6 (from source: `runtime/guest/network.js` knows only the Ethernet types IPv4 and ARP). ICMP: the adapter's packet dispatcher has TCP and UDP branches and no ICMP one, so I expect `ping` to get no reply (from source; I did not run it): use `curl -w '%{time_connect}'`. Tor carries TCP only.
* Real Snowflake was only verified through your phone logs (curl, git, pip, apk, DNS); no 7-day soak.
* `tests/` and `scripts/` are from earlier work and were not re-run for this version. `RUNTIME-MANIFEST.md5` lists the runtime JS; I found no license file for it (it comes from the lowland/tombl runtime): check upstream before redistributing.
