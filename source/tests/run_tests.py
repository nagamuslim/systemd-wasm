#!/usr/bin/env python3
"""Unified tests for initramfs-systemd3 in Node (no browser).
    python3 source/tests/run_tests.py [--web WEBDIR] [--list] [group ...]        (default: all groups)
Groups (each boots its own VM, so they cannot disturb each other):
    core    service manager + core daemons, no fixtures           (suite_core.py)
    extras  busybox-runit and the extra systemd programs, net=host (extras_checks.py, was t9)
    net     eth0 / networkd / resolved on net=host                (suite_net.py, assertion form of tests/cmds/cmds1+3)
    dbus    system bus checks (identity, names, credentials, policy, activation, monitor, reload/restart); dbus-broker extras if installed (suite_dbus.py)
    t7      journald, tmpfiles, sysusers, dbus, logind, PAM, networkd, sysext, resolved, DoT; boots with extra-testfixtures.cpio.xz
Needs Node >= 22.3 and a `web` checkout (WEB_DIR or ../../web) whose lowland.js has the `overlays` option for the t7 group.
Browser backend (same suites, real browser): python3 source/tests/run_tests.py --backend browser [group ...]
    env BRIDGE_FP (fingerprint printed by the local Tor testbed's run-local.sh), WEB_URL (default http://127.0.0.1:8765, a server for web/ with
    COOP/COEP, e.g. the testbed's servers/isolated_static_server.py).  Needs selenium + a headless browser (the selenium-browser-testing skill).
    eth0 then goes through the Tor testbed with the synthetic-DNS overlay; there is always a NIC (a group's net=none is not possible in the page).
Env: RESULTS_DIR (default: this directory) gets last_results_<group>.json.  The browser/Tor scenarios in tests/cmds are separate (tests/testN3.py)."""
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ANSI = re.compile(r"\x1b\[[0-9;:?]*[a-zA-Z]|\x1b[PX^_].*?\x1b\\|\x1b\][^\x07]*\x07")
BACKEND = 'node'
GROUPS = {'core': dict(net='none', overlays=[]), 'extras': dict(net='host', overlays=[]),
          'net': dict(net='host', overlays=[]), 't7': dict(net='none', overlays=['extra-testfixtures.cpio.xz']),
          'dbus': dict(net='none', overlays=[])}

class Node:
    def __init__(self, web, net, overlays):
        cmd = ['node', os.path.join(HERE, 'nodevm.mjs'), '--web', web, '--net', net] + [x for o in overlays for x in ('--overlay', o)]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)   # keep stderr: it carries the kernel panic / Node error
    def ask(self, **m):
        self.p.stdin.write(json.dumps(m) + '\n'); self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line: raise RuntimeError('VM process died')
        return json.loads(line)
    def sh(self, cmd, timeout=30):
        m = self.ask(cmd=cmd, timeout=timeout)
        return ANSI.sub('', m.get('out', '')).replace('\r', '').strip()
    def bootlog(self): return ANSI.sub('', self.ask(op='bootlog')['log']).replace('\r', '')
    def close(self):
        try: self.p.stdin.close(); self.p.terminate()
        except Exception: pass

class Browser:
    """Same interface as Node (sh, bootlog, close) on top of terminal.html, driven with Selenium."""
    def __init__(self, base, fp, withs):
        sys.path.insert(0, os.environ.get('SELENIUM_SKILL', '/mnt/skills/plugins/selenium-browser-testing/scripts'))
        from quick_check import build_driver
        self.d = build_driver(); self.d.set_script_timeout(30); self.n = 0
        self.d.get(f"{base}/terminal.html?terms=1&bridge=ws://127.0.0.1:9443/&fp={fp}&cache=http://127.0.0.1:8041&hostmap=loop.test=127.0.0.1"
                   f"&without=netcfg-adguard&with={','.join(withs)}&kernel=term")   # kernel=term: boot console (journald forwarding) into terminal 1, as the Node backend sees it
    def _out(self): return ANSI.sub('', self.d.execute_script('return __t.out(0)')).replace('\r', '')
    def _wait(self, needle, timeout, start=0):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if needle in self._out()[start:]: return True
            except Exception: pass
            time.sleep(0.5)
        return False
    def boot(self):
        if not self._wait('# ', 150): raise RuntimeError('no shell prompt in the page')
        time.sleep(3)
        for _ in range(8):   # a slow boot can swallow the first stty: switch echo off and PROVE it (output must not contain the typed command)
            self.d.execute_script('__t.type(0, arguments[0])', "stty -echo; PS2=''\n"); time.sleep(2)
            if self.sh('echo PROBE_$((20+22))', 15) == 'PROBE_42': break
        else: raise RuntimeError('could not switch terminal echo off')
        self.sh('echo 1 > /proc/sys/kernel/printk', 15)
    def sh(self, cmd, timeout=30):
        self.n += 1; tag = 'MK%d_' % self.n; n = len(self._out())
        self.d.execute_script('__t.type(0, arguments[0])', cmd + '\necho ' + tag + '$((1+1))\n')
        self._wait(tag + '2', timeout, n)
        return self._out()[n:].split(tag + '2')[0].replace('SD#', '').strip()
    def bootlog(self): return self._out()
    def close(self):
        try: self.d.quit()
        except Exception: pass

def run_group(name, web):
    g = GROUPS[name]; results = []
    def check(n, ok, detail=''):
        ok = None if ok is None else bool(ok)   # None = skipped (reported, never counted as a pass)
        results.append((n, ok, detail)); print(('SKIP ' if ok is None else 'PASS ' if ok else 'FAIL ') + n + ((' :: ' + detail[:240].replace('\n', ' | ')) if detail and not ok else ''), flush=True)
    t0 = time.time()
    if BACKEND == 'browser':
        vm = Browser(os.environ.get('WEB_URL', 'http://127.0.0.1:8765').rstrip('/'), os.environ['BRIDGE_FP'], ['netcfg'] + (['testfixtures'] if g['overlays'] else []))
        vm.boot()
    else: vm = Node(web, g['net'], g['overlays'])
    try:
        vm.sh('echo up', 150)
        # boot may still be settling: wait for the first systemd state that is not "starting"
        vm.sh('for i in $(seq 1 60); do s=$(systemctl --no-pager is-system-running); [ "$s" = starting ] || break; sleep 1; done', 90)
        print(f'--- {name}: booted in {time.time() - t0:.0f}s ({BACKEND}; net={g["net"]}, overlays={g["overlays"] or "-"})', flush=True)
        if name == 'core': import suite_core; suite_core.run(vm.sh, check)
        elif name == 'extras': import extras_checks; extras_checks.run(vm.sh, check, net=True)
        elif name == 'net': import suite_net; suite_net.run(vm.sh, check)
        elif name == 't7': import suite_t7; suite_t7.run(vm.sh, check, vm.bootlog)
        elif name == 'dbus': import suite_dbus; suite_dbus.run(vm.sh, check)
    except Exception as e:
        check(f'{name}: runner crashed', False, f'{type(e).__name__}: {e}')
    finally:
        vm.close()
    ok = sum(1 for _, o, _ in results if o); skip = sum(1 for _, o, _ in results if o is None)
    json.dump(results, open(os.path.join(os.environ.get('RESULTS_DIR', HERE), f'last_results_{name}.json'), 'w'), indent=1)
    print(f'--- {name}: {ok}/{len(results) - skip} passed' + (f', {skip} skipped' if skip else '') + f' in {time.time() - t0:.0f}s\n', flush=True)
    return ok, len(results) - skip

if __name__ == '__main__':
    a = sys.argv[1:]
    if '--backend' in a: BACKEND = a[a.index('--backend') + 1]; del a[a.index('--backend'):a.index('--backend') + 2]
    if '--list' in a: print(' '.join(GROUPS)); sys.exit(0)
    web = os.path.abspath(a[a.index('--web') + 1]) if '--web' in a else os.path.abspath(os.environ.get('WEB_DIR', os.path.join(HERE, '../../web')))
    if '--web' in a: del a[a.index('--web'):a.index('--web') + 2]
    groups = a or list(GROUPS)
    bad = [g for g in groups if g not in GROUPS]
    if bad: sys.exit('unknown group(s): %s (have: %s)' % (bad, ' '.join(GROUPS)))
    tot = [run_group(g, web) for g in groups]
    ok, n = sum(x for x, _ in tot), sum(y for _, y in tot)
    print(f'TOTAL {ok}/{n}', ' '.join(f'{g}={a}/{b}' for g, (a, b) in zip(groups, tot))); sys.exit(0 if ok == n else 1)
