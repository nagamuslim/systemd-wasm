#!/usr/bin/env python3
"""Statically link any systemd target for wasm: reuse meson's object list, swap .so -> static archives."""
import subprocess, sys, os, shlex
B = "/home/claude/work/systemd/build-wasm"; S = "/home/claude/work/sysroot"
def link(t, out=None):
    cmd = subprocess.check_output(["ninja", "-C", B, "-t", "commands", t], text=True).strip().split("\n")[-1]
    toks = shlex.split(cmd)
    objs = [x for x in toks if x.endswith(".o") and ".p/" in x]
    arch = [x for x in toks if x.endswith(".a")]
    for x in toks:
        if x.endswith(".so"):
            a = x[:-3] + ".a"
            if os.path.exists(os.path.join(B, a)): arch.append(a)
            elif "libsystemd-shared" in x or "libsystemd-core" in x: arch.append(x.replace(".so", ".a"))
    std = ["src/shared/libsystemd-shared-262.a", "src/libsystemd/libsystemd_static.a", "src/libc/libc-wrapper.a", "src/basic/libbasic.a"]
    seen = []; [seen.append(a) for a in arch + std if a not in seen]
    c = ["/home/claude/work/compat/wasmcc-meson", "-o", out or t] + objs + ["-Wl,--gc-sections", "-Wl,--wrap=ftruncate", "-Wl,--wrap=fsync", "-Wl,--wrap=fdatasync",
         "/home/claude/work/compat/mmap_shim.o", "/home/claude/work/compat/wasm_compat.o"] + seen + ["-lm",
         S+"/lib/libmount-min.a", S+"/lib/libblkid-min.a", S+"/lib/libpam-static.a", S+"/lib/libpam.a", S+"/lib/libucontext.a"]
    if t == "systemd-resolved":  # DNS-over-TLS: pull OpenSSL in (all other binaries bind it weakly and report "not supported")
        c = c[:5] + ["/home/claude/work/compat/openssl-force.o"] + c[5:] + [S+"/lib/libssl.a", S+"/lib/libcrypto.a"]
    env = dict(os.environ, SYSROOT=S)
    r = subprocess.run(c, cwd=B, env=env, capture_output=True, text=True)
    if r.returncode: print("LINK FAIL", t, "\n", r.stderr[-1500:]); return False
    print("ok", t, os.path.getsize(os.path.join(B, out or t))); return True
if __name__ == "__main__":
    ok = [link(t) for t in sys.argv[1:]]; sys.exit(0 if all(ok) else 1)
