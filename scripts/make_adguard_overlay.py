#!/usr/bin/env python3
# Writes extra-netcfg-adguard.cpio (newc format): /etc/systemd/network/40-eth0.network with AdGuard DNS-over-TLS.
# Pure Python: no cpio binary, no shell pipes.
import sys, time

NETWORK = """[Match]
Name=eth0

[Network]
Address=192.0.2.2/24
Gateway=192.0.2.1
DNS=94.140.14.14#dns.adguard-dns.com
DNS=94.140.15.15#dns.adguard-dns.com
DNSOverTLS=yes
Domains=~.
IPv6AcceptRA=no
LinkLocalAddressing=no
"""

def pad4(n): return (4 - n % 4) % 4

def entry(ino, name, mode, data=b""):
    nm = name.encode() + b"\0"
    hdr = "070701" + "".join("%08X" % v for v in (
        ino, mode, 0, 0, 2 if mode & 0o040000 else 1, int(time.time()),
        len(data), 0, 0, 0, 0, len(nm), 0))
    out = hdr.encode() + nm
    out += b"\0" * pad4(len(out))
    out += data
    out += b"\0" * pad4(len(data))
    return out

out_path = sys.argv[1] if len(sys.argv) > 1 else "extra-netcfg-adguard.cpio"
blob = b""
blob += entry(1, "etc", 0o040755)
blob += entry(2, "etc/systemd", 0o040755)
blob += entry(3, "etc/systemd/network", 0o040755)
blob += entry(4, "etc/systemd/network/40-eth0.network", 0o100644, NETWORK.encode())
blob += entry(0, "TRAILER!!!", 0)
blob += b"\0" * pad4(len(blob))
open(out_path, "wb").write(blob)
print("wrote", out_path, len(blob), "bytes")
