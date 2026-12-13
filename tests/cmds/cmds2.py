show("resolved link eth0", run("resolvectl status eth0 2>&1 | grep -E 'Scopes|DNS Servers|Current DNS|Protocols|Default Route'","D1",30))
show("curl real TLS through resolved", run("curl -sS -o /dev/null -w 'verify=%{ssl_verify_result} http=%{http_code} ip=%{remote_ip}\\n' https://pypi.org/simple/six/","C1",60))
show("set-hostname", run("hostnamectl set-hostname test-box 2>&1 | grep -v dbus; hostname; cat /etc/hostname; hostnamectl set-hostname systemd-wasm 2>&1 | grep -v dbus; hostname","H2",40))
R="apk add --allow-untrusted --repositories-file /dev/null -X https://loop.test/apk/wasm32/Packages.adb"
show("apk add git (local repo, /usr writable)", run(R+" git 2>&1 | tr '\\r' '\\n' | grep -E 'ERROR|Installing|OK:' | head -3; git --version","A1",90))
show("git clone from github", run("git clone -q --depth 1 https://github.com/alpinelinux/apk-tools /tmp/x && git --no-pager -C /tmp/x log --oneline -1","G1",90))
show("resolved journal", run("journalctl -u systemd-resolved --no-pager 2>&1 | tail -6 | cut -c1-160","J1",30))
show("resolved stats", run("resolvectl statistics 2>&1 | grep -E 'Current Transactions|Total Transactions|Cache|Hits|Misses|Failure' | head -8","J2",30))
