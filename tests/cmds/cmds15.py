NET="/etc/systemd/network/40-eth0.network"
show("strict DoT=yes with adapter DNS, fresh boot", run("sed -i 's/^DNS=.*/&\\nDNSOverTLS=yes/' "+NET+"; networkctl reload; sleep 3; resolvectl status eth0 | grep -E 'Protocols|DNS Servers'; resolvectl flush-caches; resolvectl query -4 example.org 2>&1 | head -2; resolvectl query -4 example.com 2>&1 | head -1","S1",90))
show("journal", run("journalctl -u systemd-resolved --no-pager 2>&1 | tail -5 | cut -c1-200","S2",30))
