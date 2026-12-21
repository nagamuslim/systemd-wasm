"""dbus group: the system bus itself, independent of which implementation runs (dbus-daemon or dbus-broker); broker-specific checks run when
/usr/bin/dbus-broker exists. Boots like `core` (no fixtures). Uses only busctl + busybox."""
import re
DB = "org.freedesktop.DBus"
def call(sh, member, sig="", *args, dest=DB, path="/org/freedesktop/DBus", iface=DB, user=None):
    cmd = "busctl --system --no-pager call %s %s %s %s %s %s 2>&1" % (dest, path, iface, member, sig, " ".join(args))
    return sh(("su -s /bin/sh %s -c '%s'" % (user, cmd)) if user else cmd)

def run(sh, check):
    broker = sh("test -x /usr/bin/dbus-broker && echo yes || echo no") == "yes"
    o = sh("systemctl is-active dbus.service dbus.socket | tr '\\n' ' '"); check("dbus.service and dbus.socket active", o.split() == ["active", "active"], o)
    o = sh("systemctl show dbus.service -p ExecStart --value"); check("dbus.service runs %s" % ("dbus-broker-launch" if broker else "dbus-daemon"), ("dbus-broker-launch" if broker else "dbus-daemon") in o, o[:120])
    if broker:
        o = sh("ps | grep -E 'dbus-broker( |$)' | grep -v grep | grep -c -- '--controller'"); check("broker process started by the launcher (--controller)", o.strip() == "1", o)
        o = sh("ps -o user,args | grep -E 'dbus-broker --log' | grep -v grep | head -1"); check("broker drops to the messagebus user", o.split()[:1] == ["messageb"] or o.startswith("messagebus"), o)
    o = call(sh, "GetId"); check("GetId returns a 32-hex bus id", re.search(r's "[0-9a-f]{32}"', o) is not None, o)
    o = sh("busctl --system --no-pager --full list --acquired 2>&1"); check("names on the bus: systemd1, login1, resolve1", all(n in o for n in ("org.freedesktop.systemd1", "org.freedesktop.login1", "org.freedesktop.resolve1")), o[:300])
    o = sh("busctl --system --no-pager --full list --activatable 2>&1"); check("activatable names include hostname1 (service file + SystemdService=)", "org.freedesktop.hostname1" in o, o[:300])
    o = call(sh, "GetConnectionUnixUser", "s", "org.freedesktop.systemd1"); check("GetConnectionUnixUser(systemd1) = 0 (peer credentials)", re.search(r"u 0\b", o) is not None, o)
    o = call(sh, "GetNameOwner", "s", "org.freedesktop.login1"); check("GetNameOwner(login1)", re.search(r's ":1\.\d+"', o) is not None, o)
    o = sh("busctl --system --no-pager introspect org.freedesktop.systemd1 /org/freedesktop/systemd1 2>&1 | grep -c 'org.freedesktop.systemd1.Manager'"); check("introspect systemd1 over the bus", o.strip().isdigit() and int(o) > 0, o)
    o = sh("busctl --system --no-pager get-property org.freedesktop.systemd1 /org/freedesktop/systemd1 org.freedesktop.systemd1.Manager Version 2>&1"); check("get-property systemd1 Version", re.search(r's "\d+', o) is not None, o)
    # message round trip with a large reply (needs fd/size handling: ListUnits is several KiB)
    o = sh("busctl --system --no-pager call org.freedesktop.systemd1 /org/freedesktop/systemd1 org.freedesktop.systemd1.Manager ListUnits 2>&1 | wc -c"); check("large reply (ListUnits) arrives intact", o.strip().isdigit() and int(o) > 4000, o)
    # policy: an unprivileged user must not be allowed to reload the manager, root is
    o = call(sh, "Reload", dest="org.freedesktop.systemd1", path="/org/freedesktop/systemd1", iface="org.freedesktop.systemd1.Manager", user="nobody")
    check("policy: nobody may not call Manager.Reload", "Access denied" in o or "denied" in o.lower() or "authentication" in o.lower() or "Permission" in o, o)
    o = call(sh, "Reload", dest="org.freedesktop.systemd1", path="/org/freedesktop/systemd1", iface="org.freedesktop.systemd1.Manager"); check("root may call Manager.Reload", "Failed" not in o and "denied" not in o.lower(), o)
    o = sh("busctl --system --no-pager call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus StartServiceByName su org.freedesktop.hostname1 0 2>&1; busctl --system --no-pager --full list | grep -c hostname1")
    check("StartServiceByName activates hostname1 (via systemd, no fork)", "u 1" in o or "u 2" in o or o.strip().splitlines()[-1] not in ("", "0"), o)
    # monitoring: BecomeMonitor
    o = sh("rm -f /tmp/mon.txt; (timeout 6 busctl --system --no-pager monitor > /tmp/mon.txt 2>&1 &); sleep 2; busctl --system call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus GetId >/dev/null 2>&1; sleep 5; grep -c 'GetId' /tmp/mon.txt")
    check("busctl monitor (BecomeMonitor) sees traffic", o.strip().isdigit() and int(o) >= 1, o + " | " + sh("head -3 /tmp/mon.txt"))
    if broker:
        o = call(sh, "GetStats", dest=DB, path="/org/freedesktop/DBus", iface="org.freedesktop.DBus.Debug.Stats"); check("broker: Debug.Stats.GetStats answers", "a{sv}" in o or "serial" in o.lower(), o[:200])
    o = call(sh, "ReloadConfig"); check("ReloadConfig succeeds", "Failed" not in o, o)
    o = sh("systemctl is-active dbus.service"); check("bus still active after ReloadConfig", o.strip() == "active", o)
    # restart: PID 1 and logind must reconnect to the new bus
    sh("systemctl restart dbus.service; sleep 3", 40)
    o = sh("busctl --system --no-pager --full list --acquired 2>&1 | grep -c 'org.freedesktop.systemd1'"); check("after `systemctl restart dbus`: PID 1 is back on the bus", o.strip() == "1", o + " | " + sh("busctl --system --no-pager --full list 2>&1 | head -6"))
    # (a running logind does not re-register on its own after the bus restarts - same on the dbus-daemon baseline - so it is restarted explicitly)
    sh("systemctl restart systemd-logind; sleep 3", 40)
    o = sh("loginctl --no-pager list-seats"); check("logind works over the new bus after its own restart", "seat0" in o, o)
    o = sh("systemctl is-system-running; systemctl --failed --no-legend | wc -l"); check("no failed units after the restart", o.splitlines()[-1].strip() == "0", o)
