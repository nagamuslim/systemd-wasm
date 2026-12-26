#!/usr/bin/env python3
"""Verify an xz-compressed newc image and the expected variant-specific paths."""
import lzma
import sys


def read(path):
    data = lzma.decompress(open(path, "rb").read())
    offset = 0
    entries = {}
    while True:
        if offset + 110 > len(data) or data[offset:offset + 6] != b"070701":
            sys.exit(f"{path}: bad newc magic at offset {offset}")
        field = lambda index: int(data[offset + 6 + 8 * index:offset + 14 + 8 * index], 16)
        mode, size, name_size = field(1), field(6), field(11)
        name_end = offset + 110 + name_size
        name = data[offset + 110:name_end - 1].decode()
        payload_start = (name_end + 3) & ~3
        payload_end = payload_start + size
        if name == "TRAILER!!!":
            return entries
        if payload_end > len(data):
            sys.exit(f"{path}: truncated entry {name}")
        entries[name] = (mode, data[payload_start:payload_end])
        offset = (payload_end + 3) & ~3


import os
variant, path = sys.argv[1], sys.argv[2]
broker = bool(os.environ.get("BIN"))        # ci-build-variants.sh: freshly built systemd + dbus-broker
entries = read(path)
bad = []


def need(name, cond=True):
    if (name in entries) != cond:
        bad.append(("missing " if cond else "unexpected ") + name)


for name in ("init", "usr/lib/systemd/systemd", "bin/busybox") + (
        () if variant == "runit-terms" else ("usr/lib/terms-start.sh", "etc/systemd/system/terms.service")):
    need(name)

if broker:
    for name, present in (("usr/bin/dbus-broker", True), ("usr/bin/dbus-broker-launch", True), ("usr/bin/dbus-daemon", False),
                          ("etc/systemd/system/dbus.service.d/10-dbus-broker.conf", True)):
        if (name in entries) != present:
            bad.append(("missing " if present else "unexpected ") + name)

S_IFMT, S_IFLNK = 0o170000, 0o120000
terms_service = entries.get("etc/systemd/system/terms.service")
masked = (
    terms_service is not None
    and terms_service[0] & S_IFMT == S_IFLNK
    and terms_service[1] == b"/dev/null"
)

if variant == "no-extras":
    need("usr/bin/runsvdir", False)
    need("usr/lib/runit/shell-run", False)
elif variant in ("default", "runit-terms"):
    need("usr/bin/runsvdir")
    need("usr/lib/runit/shell-run", variant == "runit-terms")
    if variant == "runit-terms":
        for name in (
            "usr/lib/runit/provision-terms",
            "etc/systemd/system/busybox-runit.service.d/terms.conf",
        ):
            need(name)
        if terms_service is not None:
            bad.append("terms.service must be absent in the runit-terms image (it is removed at build time, not masked)")
        if "etc/systemd/system/multi-user.target.wants/terms.service" in entries:
            bad.append("dangling multi-user.target.wants/terms.service link")
    elif masked:
        bad.append("default image must not mask terms.service")
else:
    sys.exit(f"unknown variant {variant}")

if len(entries) < 1000:
    bad.append(f"only {len(entries)} entries")
if bad:
    sys.exit(f"{path} ({variant}): " + "; ".join(bad))
print(f"ok  {variant:12s} {len(entries)} entries  {path}")
