#!/bin/bash
# meson configure for the stripped wasm32/musl systemd (PID1 + executor + systemctl)
export SYSROOT=/home/claude/work/sysroot PKG_CONFIG_LIBDIR=/home/claude/work/sysroot/lib/pkgconfig PKG_CONFIG_SYSROOT_DIR=
cd /home/claude/work/systemd
rm -rf build-wasm
meson setup build-wasm --cross-file /home/claude/work/wasm32.cross \
  -Dbuildtype=release -Db_pie=false -Db_lundef=false -Dmode=release -Dlibc=musl -Dtests=false -Dfuzz-tests=false -Dman=disabled -Dhtml=disabled -Dtranslations=false \
  -Dauto_features=disabled -Dlibmount=enabled -Dbpf-framework=disabled -Dvmlinux-h=disabled \
  -Dsplit-bin=false -Dinitrd=false -Dkernel-install=false -Danalyze=false -Dukify=disabled \
  -Dlink-udev-shared=false -Dlink-executor-shared=false -Dlink-systemctl-shared=false -Dlink-networkd-shared=false \
  -Dlink-timesyncd-shared=false -Dlink-journalctl-shared=false -Dlink-boot-shared=false -Dlink-portabled-shared=false \
  -Dstatic-libsystemd=true -Dstatic-libudev=true \
  -Dresolve=false -Dlogind=false -Dhostnamed=false -Dlocaled=false -Dmachined=false -Dportabled=false -Dsysext=false \
  -Dmountfsd=false -Duserdb=false -Dnetworkd=false -Dtimedated=false -Dtimesyncd=false -Dcoredump=false -Doomd=false \
  -Dpstore=false -Dbinfmt=false -Dvconsole=false -Dfirstboot=false -Drandomseed=false -Dbacklight=false -Dquotacheck=false \
  -Dsysusers=false -Dstoragetm=false -Dtmpfiles=false -Dhwdb=false -Drfkill=false -Dxdg-autostart=false -Denvironment-d=false \
  -Dnsresourced=false -Dnss-myhostname=false -Dnss-systemd=false -Defi=false -Dtpm=false -Dsysinstall=false -Dutmp=false \
  -Dhibernate=false -Dldconfig=false -Dgshadow=false -Dpam=disabled -Dseccomp=disabled -Dselinux=disabled -Dacl=disabled \
  -Daudit=disabled -Dkmod=disabled -Dblkid=disabled -Dopenssl=disabled -Dzlib=disabled -Dxz=disabled -Dlz4=disabled -Dzstd=disabled \
  -Ddbus=disabled -Dlibcrypt=disabled -Dremote=disabled -Dimds=disabled -Dimportd=disabled -Dnspawn=disabled -Dvmspawn=disabled \
  -Drepart=disabled -Dsysupdate=disabled -Dhomed=disabled -Dbootloader=disabled -Dcreate-log-dirs=false -Dbump-proc-sys-fs-nr-open=false -Dbump-proc-sys-fs-file-max=false "$@"
