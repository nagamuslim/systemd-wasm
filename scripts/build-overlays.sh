#!/bin/bash
# Build extra-net.cpio (curl, openssl, apk, CA store) and extra-python.cpio (python 3.13 + pip + mmap shim)
# to append after systemd-net-test.cpio. Needs: a native apk-tools 3.0.5 binary, the wasm32 .apk files, cpio, openssl, python3.
#   APK=/path/to/apk PKGS=/dir/with/apks OUT=./out ./build-overlays.sh
set -euo pipefail
APK=${APK:?native apk 3.0.5 binary}; PKGS=${PKGS:?dir with wasm32 .apk files}; OUT=${OUT:-$PWD/out}
HERE=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); mkdir -p "$OUT"
mkroot(){ local r=$1; shift; mkdir -p "$r"
  (cd "$PKGS" && "$APK" --root "$r" --initdb --arch wasm32 --allow-untrusted --no-scripts --no-network --no-cache add "$@" >/dev/null)
  # the systemd image ships its own busybox: keep apk's database entry but drop busybox's files
  "$APK" --root "$r" info -L busybox | grep -v ' contains:' | grep -v '^$' | while read -r f; do rm -f "$r/$f"; done
  rm -rf "$r/include" "$r/lib/pkgconfig"; find "$r" -name '*.a' -delete; }
pack(){ (cd "$1" && sed 's#^\./##' "$2" | sort -u | cpio -o -H newc --owner=0:0 --quiet) > "$3"; }
NET="busybox-1.37.0-r0.apk ca-certificates-3.125-r0.apk curl-8.21.0-r0.apk apk-tools-3.0.5-r0.apk openssl-3.5.7-r0.apk"
NETPK="$NET${WITH_GIT:+ git-2.55.0-r0.apk}"   # git is normally installed at runtime: apk add git
mkroot "$W/net" $NETPK
cd "$W/net"
# apk's post-install hook (skipped by --no-scripts) normally fills /etc/ssl/certs; curl here has NO built-in CA path,
# so we create the hashed dir + bundle copy and point SSL_CERT_FILE/DIR (openssl, curl tool, python), CURL_CA_BUNDLE (requests) and GIT_SSL_CAINFO (git's libcurl ignores the others) at them system-wide.
python3 - <<'PY'
import re,subprocess,os
pem=open('etc/ssl/cert.pem').read(); seen={}
os.makedirs('etc/ssl/certs',exist_ok=True)
for b in re.findall(r'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----\n',pem,re.S):
    h=subprocess.run(['openssl','x509','-hash','-noout'],input=b.encode(),capture_output=True).stdout.decode().strip()
    n=seen.get(h,0); seen[h]=n+1; open(f'etc/ssl/certs/{h}.{n}','w').write(b)
open('etc/ssl/certs/ca-certificates.crt','w').write(pem)
PY
mkdir -p etc/systemd/system.conf.d etc/profile.d
printf '[Manager]\nDefaultEnvironment=PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin SSL_CERT_FILE=/etc/ssl/cert.pem SSL_CERT_DIR=/etc/ssl/certs CURL_CA_BUNDLE=/etc/ssl/cert.pem GIT_SSL_CAINFO=/etc/ssl/cert.pem\n' > etc/systemd/system.conf.d/10-tls-trust.conf
printf 'export SSL_CERT_FILE=/etc/ssl/cert.pem SSL_CERT_DIR=/etc/ssl/certs CURL_CA_BUNDLE=/etc/ssl/cert.pem GIT_SSL_CAINFO=/etc/ssl/cert.pem\n' > etc/profile.d/tls-trust.sh
printf 'https://assets.low.land/apk/wasm32/Packages.adb\n' > etc/apk/repositories   # https = guest-side TLS over a raw Tor stream (streams big downloads)
find . -mindepth 1 | sort > "$W/net.lst"; pack "$W/net" "$W/net.lst" "$OUT/extra-net.cpio"
# keys are their own overlay so they can be swapped/added: tombl/distro site/keys/site.rsa.pub (index signing key; matching the live index is unverified)
"$HERE/make-keys-overlay.sh" "$OUT/extra-keys.cpio" "$HERE/site.rsa.pub"
# netcfg overlay: eth0 static config for the browser-side network (192.0.2.2/24, gateway + DNS 192.0.2.1).
# DNS= is pushed by networkd to systemd-resolved (stub 127.0.0.53), so no /etc/resolv.conf is shipped anywhere.
N="$W/netcfg"; mkdir -p "$N/etc/systemd/network"
cat > "$N/etc/systemd/network/40-eth0.network" <<'U'
[Match]
Name=eth0

[Network]
Address=192.0.2.2/24
Gateway=192.0.2.1
DNS=192.0.2.1
IPv6AcceptRA=no
LinkLocalAddressing=no
U
(cd "$N" && find . -mindepth 1 | sed 's#^\./##' | sort | cpio -o -H newc --owner=0:0 --quiet) > "$OUT/extra-netcfg.cpio"
# nofixtures overlay: mask the image's test fixtures (units hello/jtest/sleeper, veth0/veth1/dum0 netdevs). The dummy link's DNS=10.88.0.1 makes
# systemd-resolved probe a dead server and spam "degraded feature set" lines. A /dev/null symlink replaces the file = masked. (hello sysext, pamuser untouched.)
F="$W/nofix"; mkdir -p "$F/etc/systemd/system" "$F/etc/systemd/network"
for u in hello jtest sleeper; do ln -s /dev/null "$F/etc/systemd/system/$u.service"; done
for n in 10-veth0.netdev 20-veth0.network 21-veth1.network 30-dum0.netdev 31-dum0.network; do ln -s /dev/null "$F/etc/systemd/network/$n"; done
(cd "$F" && find . -mindepth 1 | sed 's#^\./##' | sort | cpio -o -H newc --owner=0:0 --quiet) > "$OUT/extra-nofixtures.cpio"
# sysext/confext helpers are plain files in scripts/sysext/ (build_base.py copies them into the image).
# netcfg-dot overlay (OPT-IN, needs a systemd-resolved built with OpenSSL): real DNS-over-TLS through Tor instead of the adapter's synthetic DNS.
# Release 4+ (resolved built with OpenSSL). Load AFTER netcfg:  ?with=netcfg-dot . Strict (DNSOverTLS=yes) fails closed: never combine it with DNS=192.0.2.1
# (the adapter speaks plain DNS only). Verified with a local DoT server; the public servers below are untested from the sandbox.
# resolved then returns REAL IPs; the raw path connects to public literal IPs (private/reserved ranges are refused).
D="$W/netcfgdot"; mkdir -p "$D/etc/systemd/network"
cat > "$D/etc/systemd/network/40-eth0.network" <<'U'
[Match]
Name=eth0

[Network]
Address=192.0.2.2/24
Gateway=192.0.2.1
DNS=1.1.1.1#cloudflare-dns.com
DNS=9.9.9.9#dns.quad9.net
DNSOverTLS=yes
Domains=~.
IPv6AcceptRA=no
LinkLocalAddressing=no
U
(cd "$D" && find . -mindepth 1 | sed 's#^\./##' | sort | cpio -o -H newc --owner=0:0 --quiet) > "$OUT/extra-netcfg-dot.cpio"
# python shim only (for python installed at runtime with apk add python): mmap(2) is ENOSYS on this kernel
P="$W/pyshim"; mkdir -p "$P/usr/lib/python3.13/site-packages"; cp "$HERE/mmap.py" "$P/usr/lib/python3.13/site-packages/mmap.py"
(cd "$P" && find . -mindepth 1 | sed 's#^\./##' | sort | cpio -o -H newc --owner=0:0 --quiet) > "$OUT/extra-pyshim.cpio"
# terminals overlay: the page creates N virtio consoles (/dev/hvc0..); the kernel registers hvc0-7 regardless, so a boot-time
# probe starts one shell per console that really opens (ENODEV otherwise). hvc0 is /dev/console (shell.service).
T="$W/terms"; mkdir -p "$T/etc/systemd/system/multi-user.target.wants" "$T/usr/lib"

cat > "$T/etc/systemd/system/shell@.service" <<'U'
[Unit]
Description=Shell on /dev/%I
StartLimitIntervalSec=0
[Service]
Type=simple
ExecStart=/bin/sh
Environment=PATH=/bin:/sbin:/usr/bin:/usr/sbin HOME=/root TERM=xterm-256color "PS1=SD# "
StandardInput=tty-force
StandardOutput=tty
StandardError=tty
TTYPath=/dev/%I
TTYReset=yes
Restart=always
RestartSec=0.3
U
sed 's#/dev/%I#/dev/console#; s#Shell on /dev/console#Shell on the console#' "$T/etc/systemd/system/shell@.service" > "$T/etc/systemd/system/shell.service"
cat > "$T/etc/systemd/system/terms.service" <<'U'
[Unit]
Description=Start a shell on every extra virtio console
After=basic.target
[Service]
Type=oneshot
Environment=PATH=/bin:/sbin:/usr/bin:/usr/sbin
ExecStart=/bin/sh /usr/lib/terms-start.sh
U
cat > "$T/usr/lib/terms-start.sh" <<'U'
for i in 1 2 3 4 5 6 7; do
  if ( : < /dev/hvc$i ) 2>/dev/null; then systemctl start --no-block shell@hvc$i.service; fi
done
U
ln -s /etc/systemd/system/terms.service "$T/etc/systemd/system/multi-user.target.wants/terms.service"
(cd "$T" && find . -mindepth 1 | sed 's#^\./##' | sort | cpio -o -H newc --owner=0:0 --quiet) > "$OUT/extra-terms.cpio"
# python overlay: only what the net overlay lacks, plus the (superset) apk database
mkroot "$W/full" $NETPK ncurses-6.6-r0.apk python-3.13.14-r0.apk
cd "$W/full"
whl=$(ls usr/lib/python3.13/ensurepip/_bundled/pip-*.whl)          # pre-bake pip (ensurepip also works at runtime)
python3 -c "import zipfile,sys;zipfile.ZipFile(sys.argv[1]).extractall('usr/lib/python3.13/site-packages')" "$whl"
cp "$HERE/mmap.py" usr/lib/python3.13/site-packages/mmap.py          # mmap(2) is ENOSYS on this kernel; pip's cachecontrol imports mmap
for n in pip pip3 pip3.13; do printf '#!/usr/bin/python3\nimport sys\nfrom pip._internal.cli.main import main\nif __name__ == "__main__":\n    sys.exit(main())\n' > usr/bin/$n; chmod 755 usr/bin/$n; done
{ comm -23 <(find . -mindepth 1 | sort) "$W/net.lst"; find lib/apk etc/apk -mindepth 1; } | sort -u > "$W/py.lst"
pack "$W/full" "$W/py.lst" "$OUT/extra-python.cpio"
ls -l "$OUT"
