set -e
fetch() { git init -q "$3"; git -C "$3" remote add origin "$1" 2>/dev/null || true; git -C "$3" fetch -q --depth 1 origin "$2"; git -C "$3" checkout -q FETCH_HEAD; }
fetch https://github.com/tombl/linux d1911fddcb0169823f16089daf4bb6a904515f36 linux && echo linux-ok
fetch https://github.com/tombl/musl 637b0d25dafa7e4740357f25fb0b5e3949f1ed1f musl && echo musl-ok
fetch https://github.com/tombl/busybox 4ad91c87e7efeff15628bea7240b6055b2737644 busybox && echo busybox-ok
