NET="/etc/systemd/network/40-eth0.network"
def cfg(extra): return "sed -i '/^DNSOverTLS=/d' "+NET+"; "+("sed -i 's/^DNS=.*/&\\n"+extra+"/' "+NET+"; " if extra else "")+"networkctl reload; sleep 3; resolvectl flush-caches; "
show("C1) adapter DNS + DoT=opportunistic (should fall back to plain)", run(cfg("DNSOverTLS=opportunistic")+"resolvectl status eth0 | grep -E 'Protocols|DNS Servers'; time resolvectl query -4 pypi.org 2>&1 | head -2; time resolvectl query -4 github.com 2>&1 | head -1","C1",90))
show("C2) adapter DNS + DoT=yes (strict: expected to FAIL CLOSED)", run(cfg("DNSOverTLS=yes")+"resolvectl flush-caches; resolvectl query -4 example.org 2>&1 | head -2","C2",90))
show("C3) back to DoT off", run(cfg("")+"resolvectl query -4 example.net 2>&1 | head -1","C3",60))
