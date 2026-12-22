#!/usr/bin/env python3
"""link-extras.py BUILDDIR OUTDIR LIBS_FILE target...  -- static wasm32 link of meson targets without libsystemd-shared.so
(the port's link-static.py approach: compile the target's objects + the static archives, then link with the compat objects)."""
import os, shlex, subprocess, sys
B, OUT, libs_file, targets = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
env = dict(os.environ, WASMCC_LINUX_DEFS='1')
compat = os.environ['COMPAT']
libs = open(libs_file).read().split(); os.makedirs(OUT, exist_ok=True)
for t in targets:
    toks = shlex.split(subprocess.check_output(['ninja', '-C', B, '-t', 'commands', t], text=True).strip().split('\n')[-1])
    objs = [x for x in toks if x.endswith('.o') and '.p/' in x]
    arch = [x for x in toks if x.endswith('.a') and not x.startswith('/')]
    arch += [x[:-3] + '.a' for x in toks if x.endswith('.so') and 'libsystemd-shared' not in x]
    seen = []; [seen.append(a) for a in arch + libs[::-1] if a not in seen]
    r = subprocess.run(['ninja', '-C', B] + objs + seen, capture_output=True, text=True, env=env)
    if r.returncode: sys.exit(f'COMPILE FAIL {t}: ' + '\n'.join(l for l in r.stdout.split('\n') if 'error' in l)[:600])
    cmd = [f'{compat}/wasmcc-meson', '-o', f'{OUT}/{t}'] + objs + ['-Wl,--gc-sections', '-Wl,--wrap=ftruncate', '-Wl,--wrap=fsync',
           '-Wl,--wrap=fdatasync', f'{compat}/mmap_shim.o', f'{compat}/wasm_compat.o'] + os.environ.get('EXTRA_OBJS', '').split() + seen + ['-lm'] + os.environ.get('EXTRA_LIBS', '').split() + [f'{compat}/libucontext.a']
    r = subprocess.run(cmd, cwd=B, capture_output=True, text=True, env=env)
    if r.returncode: sys.exit(f'LINK FAIL {t}: ' + r.stderr[-900:])
    print('ok', t, os.path.getsize(f'{OUT}/{t}') // 1024, 'K', flush=True)
