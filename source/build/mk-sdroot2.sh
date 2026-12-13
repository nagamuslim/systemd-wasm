#!/bin/bash
set -e
SD=/home/claude/work/systemd; B=$SD/build-wasm; R=/home/claude/sdroot2
rm -rf $R; cp -a /home/claude/sdroot $R
rm -rf $R/etc/systemd/system/*; mkdir -p $R/usr/lib/systemd/system $R/usr/lib/tmpfiles.d $R/usr/lib/sysusers.d $R/etc/systemd/system/{sysinit.target.wants,sockets.target.wants,multi-user.target.wants} $R/etc/systemd/journald.conf.d $R/etc/tmpfiles.d $R/etc/sysusers.d $R/var/log $R/home $R/usr/sbin
# upstream units: static source files first (keep symlinks), then generated ones override
(cd $SD/units && find . -maxdepth 2 \( -type f -o -type l \) ! -name '*.in' ! -name meson.build | cpio -pdmu --quiet $R/usr/lib/systemd/system 2>/dev/null) || true
cp -a $B/units/*.service $B/units/*.socket $B/units/*.target $B/units/*.slice $B/units/*.mount $B/units/*.path $B/units/*.timer $R/usr/lib/systemd/system/ 2>/dev/null || true
cp -a $B/tmpfiles.d/*.conf $R/usr/lib/tmpfiles.d/ 2>/dev/null || true; cp -a $B/sysusers.d/*.conf $R/usr/lib/sysusers.d/ 2>/dev/null || true
(cd $SD && for f in tmpfiles.d/*.conf; do cp $f $R/usr/lib/tmpfiles.d/; done; for f in sysusers.d/*.conf; do cp $f $R/usr/lib/sysusers.d/; done) 2>/dev/null || true
# RM-WANTS: drop upstream's static *.wants/*.requires so networkd/udev/etc are not pulled in; we enable explicitly below
find $R/usr/lib/systemd/system -maxdepth 1 \( -name '*.wants' -o -name '*.requires' \) -exec rm -rf {} +
O=/home/claude/out/systemd-262.2-wasm32
for x in systemd-journald systemd-logind; do install -m755 $B/$x $R/usr/lib/systemd/$x; cp $B/$x $O/; done
for x in journalctl loginctl systemd-tmpfiles systemd-sysusers systemd-run systemd-cat systemd-notify systemd-analyze systemd-escape; do install -m755 $B/$x $R/usr/bin/$x; cp $B/$x $O/; done
# identity files so sysusers/logind have something sane to start from
printf 'root:x:0:0:root:/root:/bin/sh\n' > $R/etc/passwd; printf 'root:x:0:\n' > $R/etc/group
# my test units (kept in /etc), default target = upstream multi-user.target
cp /home/claude/work/test-units/* $R/etc/systemd/system/
ln -sf /usr/lib/systemd/system/multi-user.target $R/etc/systemd/system/default.target
S=/usr/lib/systemd/system
for u in systemd-sysusers.service systemd-tmpfiles-setup.service; do ln -sf $S/$u $R/etc/systemd/system/sysinit.target.wants/$u; done
for u in systemd-journald.socket systemd-journald-dev-log.socket; do ln -sf $S/$u $R/etc/systemd/system/sockets.target.wants/$u; done
for u in shell hello sleeper; do ln -sf /etc/systemd/system/$u.service $R/etc/systemd/system/multi-user.target.wants/$u.service; done
for u in jtest; do ln -sf /etc/systemd/system/$u.service $R/etc/systemd/system/multi-user.target.wants/$u.service; done
ln -sf $S/systemd-logind.service $R/etc/systemd/system/multi-user.target.wants/systemd-logind.service
printf 'd /run/tmptest 0755 root root -\nf /run/tmptest/file 0644 root root - TMPFILES-OK\n' > $R/etc/tmpfiles.d/wasm-test.conf
printf 'g wasmgrp 4243\nu wasmuser 4242:wasmgrp "Wasm Test User" /home/wasmuser /bin/sh\n' > $R/etc/sysusers.d/wasm-test.conf
printf '[Journal]\nStorage=volatile\nRuntimeMaxUse=8M\nForwardToConsole=yes\nTTYPath=/dev/console\nMaxLevelConsole=info\n' > $R/etc/systemd/journald.conf.d/wasm.conf
# MASK-UNBUILT: units for daemons that are not part of this port (would only fail)
(cd $R/usr/lib/systemd/system && for u in systemd-oomd* systemd-timesyncd* systemd-time-wait-sync* systemd-journal-upload* systemd-journal-remote* systemd-journalctl-metrics* systemd-udev* systemd-userdb* proc-sys-fs-binfmt_misc.* tmp.mount modprobe@.service systemd-modules-load.service; do for f in $u; do [ -e "$f" ] && ln -sf /dev/null $R/etc/systemd/system/$f; done; done)
# USER-UNITS: upstream units for the per-user manager (systemd --user); without default.target it exits at once
mkdir -p $R/usr/lib/systemd/user
(cd $SD/units/user && find . -maxdepth 2 \( -type f -o -type l \) ! -name '*.in' ! -name meson.build | cpio -pdmu --quiet $R/usr/lib/systemd/user 2>/dev/null) || true
cp -a $B/units/user/*.service $B/units/user/*.socket $B/units/user/*.target $B/units/user/*.timer $B/units/user/*.path $R/usr/lib/systemd/user/ 2>/dev/null || true
# USER-DROPIN
mkdir -p $R/etc/systemd/system/user@.service.d; cp /home/claude/work/dropins/user@.service.d-runtime.conf $R/etc/systemd/system/user@.service.d/10-wasm-runtime-dir.conf
# USER-SESSIONS-ON: removes /run/nologin once boot is done (otherwise pam_nologin blocks non-root logins)
ln -sf $S/systemd-user-sessions.service $R/etc/systemd/system/multi-user.target.wants/systemd-user-sessions.service
# PAMUNIX-ADD: test account for pam_unix (password: wasmpass)
cat /home/claude/work/pam-files/passwd.extra >> $R/etc/passwd; cat /home/claude/work/pam-files/group.extra >> $R/etc/group
install -m600 /home/claude/work/pam-files/shadow.extra $R/etc/shadow
# RESOLVE-HOSTNAME-ADD
install -m755 $B/systemd-resolved $B/systemd-hostnamed $R/usr/lib/systemd/; install -m755 $B/resolvectl $B/hostnamectl $R/usr/bin/
for x in systemd-resolved systemd-hostnamed resolvectl hostnamectl; do cp $B/$x $O/; done
install -m755 /home/claude/out/minidns $R/usr/bin/minidns
mkdir -p $R/etc/dbus-1/system.d $R/usr/share/dbus-1/system.d $R/usr/share/dbus-1/system-services $R/etc/systemd/resolved.conf.d $R/etc/systemd/system/systemd-sysext.service.d $R/etc/systemd/system/systemd-confext.service.d
for f in hostname/org.freedesktop.hostname1 resolve/org.freedesktop.resolve1; do cp $SD/src/$f.conf $R/etc/dbus-1/system.d/; cp $SD/src/$f.conf $R/usr/share/dbus-1/system.d/; cp $SD/src/$f.service $R/usr/share/dbus-1/system-services/; done
ln -sf $S/systemd-hostnamed.service $R/etc/systemd/system/dbus-org.freedesktop.hostname1.service
if [ "${WITH_RESOLVED:-1}" = 1 ]; then ln -sf $S/systemd-resolved.service $R/etc/systemd/system/dbus-org.freedesktop.resolve1.service; fi
if [ "${WITH_RESOLVED:-1}" = 1 ]; then ln -sf $S/systemd-resolved.service $R/etc/systemd/system/multi-user.target.wants/systemd-resolved.service; fi
if [ "${WITH_RESOLVED:-1}" = 1 ]; then for u in systemd-resolved-varlink.socket systemd-resolved-monitor.socket; do [ -e $R/usr/lib/systemd/system/$u ] && ln -sf $S/$u $R/etc/systemd/system/sockets.target.wants/$u; done; fi
cp /home/claude/work/dropins/resolved-wasm.conf $R/etc/systemd/resolved.conf.d/10-wasm.conf
cp /home/claude/work/sysext-files/10-mutable.conf $R/etc/systemd/system/systemd-sysext.service.d/; cp /home/claude/work/sysext-files/10-mutable.conf $R/etc/systemd/system/systemd-confext.service.d/
echo systemd-wasm > $R/etc/hostname
printf '127.0.0.1 localhost\n::1 localhost\n127.0.1.1 systemd-wasm\n' > $R/etc/hosts
if [ "${WITH_RESOLVED:-1}" = 1 ]; then rm -f $R/etc/resolv.conf; ln -s ../run/systemd/resolve/stub-resolv.conf $R/etc/resolv.conf; else printf "nameserver 192.0.2.1\noptions timeout:2 attempts:2\n" > $R/etc/resolv.conf; fi
# DOT-TEST-ADD: test-only DNS-over-TLS responder + self-signed cert (resolved DoT is OFF by default)
install -m755 /home/claude/out/minidot $R/usr/bin/minidot; mkdir -p $R/etc/ssl/dot-test; cp /home/claude/work/dot-files/cert.pem /home/claude/work/dot-files/key.pem $R/etc/ssl/dot-test/
# SYSEXT-ADD
install -m755 $B/systemd-sysext $R/usr/bin/systemd-sysext; cp $B/systemd-sysext $O/; ln -sf systemd-sysext $R/usr/bin/systemd-confext
# sysext at boot (as in the user's base image); the drop-in below keeps /usr writable (ephemeral upper layer)
ln -sf $S/systemd-sysext.service $R/etc/systemd/system/sysinit.target.wants/systemd-sysext.service
mkdir -p $R/var/lib/extensions/hello/usr/bin $R/var/lib/extensions/hello/usr/lib/extension-release.d $R/var/lib/confexts/cfg/etc/extension-release.d $R/run/extensions $R/run/confexts
printf '#!/bin/sh\necho SYSEXT-HELLO-FROM-EXTENSION\n' > $R/var/lib/extensions/hello/usr/bin/sysext-hello; chmod 755 $R/var/lib/extensions/hello/usr/bin/sysext-hello
printf 'ID=_any\n' > $R/var/lib/extensions/hello/usr/lib/extension-release.d/extension-release.hello
printf 'CONFEXT-VALUE=1\n' > $R/var/lib/confexts/cfg/etc/hello.conf
printf 'ID=_any\n' > $R/var/lib/confexts/cfg/etc/extension-release.d/extension-release.cfg
# PAM-ADD
install -m755 /home/claude/out/pamtest $R/usr/bin/pamtest; mkdir -p $R/etc/pam.d; cp /home/claude/work/pam-files/* $R/etc/pam.d/
install -m755 $B/systemd-user-runtime-dir $B/systemd-user-sessions $R/usr/lib/systemd/; cp $B/systemd-user-runtime-dir $B/systemd-user-sessions $O/
# NETWORKD-ADD
B2=$B
install -m755 $B2/systemd-networkd $B2/systemd-network-generator $B2/systemd-networkd-wait-online $R/usr/lib/systemd/; install -m755 $B2/networkctl $R/usr/bin/
for x in systemd-networkd systemd-network-generator systemd-networkd-wait-online networkctl; do cp $B2/$x $O/; done
mkdir -p $R/etc/systemd/network
cp /home/claude/work/net-files/*.netdev /home/claude/work/net-files/*.network $R/etc/systemd/network/
ln -sf $S/systemd-networkd.service $R/etc/systemd/system/multi-user.target.wants/systemd-networkd.service
ln -sf $S/systemd-networkd.socket $R/etc/systemd/system/sockets.target.wants/systemd-networkd.socket
# DBUS-ADD
DB=/home/claude/out/dbus-1.14.10-wasm32
install -m755 $DB/dbus-daemon $DB/dbus-send $R/usr/bin/
mkdir -p $R/etc/dbus-1/system.d $R/usr/share/dbus-1/system-services $R/usr/share/dbus-1/system.d $R/run/dbus $R/etc/systemd/system/systemd-logind.service.d
cp $DB/system.conf $R/usr/share/dbus-1/system.conf; cp $DB/org.freedesktop.login1.conf $R/usr/share/dbus-1/system.d/; cp $DB/org.freedesktop.login1.conf $R/etc/dbus-1/system.d/
cp /home/claude/work/dbus-files/dbus.socket $R/etc/systemd/system/; if [ "${WITH_RESOLVED:-1}" = 1 ]; then cp /home/claude/work/dbus-files/dbus-activation.service $R/etc/systemd/system/dbus.service; else cp /home/claude/work/dbus-files/dbus.service $R/etc/systemd/system/dbus.service; fi; ln -sf /etc/systemd/system/dbus.socket $R/etc/systemd/system/sockets.target.wants/dbus.socket; cp /home/claude/work/dbus-files/logind.d/*.conf $R/etc/systemd/system/systemd-logind.service.d/
ln -sf /etc/systemd/system/dbus.service $R/etc/systemd/system/multi-user.target.wants/dbus.service
# SYSTEMD1-POLICY: let PID1 own org.freedesktop.systemd1; non-empty machine-id => not 'first boot' => no auto-enable-everything preset run
cp $DB/org.freedesktop.systemd1.conf $R/etc/dbus-1/system.d/; cp $DB/org.freedesktop.systemd1.conf $R/usr/share/dbus-1/system.d/
echo 0123456789abcdef0123456789abcdef > $R/etc/machine-id
(cd $R/usr/lib/systemd/system && for f in systemd-homed* systemd-userdbd*; do [ -e "$f" ] && ln -sf /dev/null $R/etc/systemd/system/$f; done) || true
printf 'u messagebus 81 "System Message Bus" /run/dbus /bin/false\n' > $R/etc/sysusers.d/dbus.conf
printf 'd /run/dbus 0755 root root -\n' > $R/etc/tmpfiles.d/dbus.conf
python3 /home/claude/kw/buildkit/scripts/mkcpio.py $R /home/claude/site/initramfs-systemd2.cpio
echo units: $(ls $R/usr/lib/systemd/system | wc -l)
