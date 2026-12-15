"""t9_extras_node.py WEBDIR [net]  -- runs extras_checks.py against the image in WEBDIR/initramfs-systemd3.cpio.xz with the Node
runtime (no browser needed). Same checks as t9_extras.py, which drives the browser harness the way t7_suite.py does."""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extras_checks
web = sys.argv[1]; net = sys.argv[2] if len(sys.argv) > 2 else 'host'
ANSI = re.compile(r"\x1b\[[0-9;:?]*[a-zA-Z]")
p = subprocess.Popen(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nodevm.mjs'), web, net], stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
def sh(cmd, timeout=30):
    p.stdin.write(json.dumps(dict(cmd=cmd, timeout=timeout)) + '\n'); p.stdin.flush()
    m = json.loads(p.stdout.readline())
    return ANSI.sub('', m['out']).replace('\r', '').strip() + ('' if m['code'] == -1 else '')
results = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail)); print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + detail[:240].replace('\n', ' | ')) if detail and not ok else ''), flush=True)
try:
    sh('echo up', 120)
    extras_checks.run(sh, check, net=(net == 'host'))
finally:
    p.stdin.close(); p.terminate()
ok = sum(1 for _, o, _ in results if o); print('\nSUMMARY: %d/%d passed' % (ok, len(results)))
json.dump(results, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'last_results_t9.json'), 'w'), indent=1)
sys.exit(0 if ok == len(results) else 1)
