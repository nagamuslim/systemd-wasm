"""Network checks on net=host (eth0 192.0.2.2/24 via the netcfg overlay, DNS 192.0.2.1 answered by the host adapter).
Assertion form of what tests/cmds/cmds1.py and cmds3.py only print (those run in the browser over a private Tor testbed).
run(sh, check) -- same interface as extras_checks.run."""
import re
SC = "systemctl --no-pager --no-ask-password "

def run(sh, check):
    o = sh("ip -4 -o addr show eth0"); check("eth0 has 192.0.2.2/24", "192.0.2.2/24" in o, o)
    o = sh("networkctl --no-pager list | grep eth0"); check("networkd: eth0 is configured and routable", "configured" in o and "routable" in o, o)
    o = sh("ip route"); check("default route via 192.0.2.1", "default via 192.0.2.1" in o, o)
    o = sh("cat /etc/resolv.conf | grep -v '^#'"); check("/etc/resolv.conf points at the resolved stub", "127.0.0.53" in o, o)
    o = sh("resolvectl status eth0 2>&1 | grep -E 'DNS Server|Current Scopes'"); check("resolved learned DNS 192.0.2.1 from networkd for eth0", "192.0.2.1" in o, o)
    o = sh("resolvectl query github.com 2>&1 | head -3", 40); check("resolved resolves a public name through the adapter", bool(re.search(r"github\.com: \d+\.\d+\.\d+\.\d+", o)), o)
    sh("resolvectl query github.com >/dev/null 2>&1")
    o = sh("resolvectl statistics 2>&1 | grep -E 'Cache Hits'"); m = re.search(r"Cache Hits\s*:?\s*(\d+)", o); check("resolved caches the answer (cache hits > 0)", bool(m) and int(m.group(1)) > 0, o)
    o = sh("resolvectl query nonexistent-zzzz.invalid >/dev/null 2>&1; echo rc=$?"); check("an unknown name fails (rc != 0)", "rc=0" not in o, o)
    o = sh("nslookup github.com 127.0.0.53 2>&1 | grep Address | grep -v '#53'"); check("libc/busybox clients resolve through the stub", re.search(r"Address.*\d+\.\d+\.\d+\.\d+", o) is not None, o)
    o = sh(SC + "--failed --no-legend; echo end"); check("no failed units with a NIC attached", o.strip() == "end", o)
