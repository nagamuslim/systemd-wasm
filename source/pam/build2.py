#!/usr/bin/env python3
"""Build a static PAM module registry: compile every module with renamed globals so they can coexist in one binary."""
import json, subprocess, os, shlex, re, sys, collections
P="/home/claude/work/linux-pam"; O="/home/claude/work/pamstatic/obj"; S="/home/claude/work/sysroot"
env=dict(os.environ, SYSROOT=S); os.makedirs(O,exist_ok=True)
SYMS=["authenticate","setcred","acct_mgmt","open_session","close_session","chauthtok"]
MODS=sys.argv[1].split(",") if len(sys.argv)>1 else ["pam_permit","pam_deny","pam_unix","pam_env","pam_limits","pam_umask","pam_nologin","pam_shells","pam_succeed_if","pam_rootok","pam_localuser","pam_warn","pam_wheel","pam_faildelay","pam_listfile","pam_time","pam_group","pam_motd","pam_mail","pam_echo","pam_loginuid","pam_faillock","pam_access","pam_usertype","pam_issue","pam_debug"]
cc=json.load(open(P+"/build-wasm/compile_commands.json"))
def entries(m): return [x for x in cc if ("modules/%s/"%m) in x["file"] and ".so.p" in x["output"] and "/tst-" not in x["output"]]
def compile_mod(m, extra):
    outs=[]
    for e in entries(m):
        toks=shlex.split(e["command"]); out=O+"/%s__%s.o"%(m,os.path.basename(e["file"]).replace(".c",""))
        toks[toks.index("-o")+1]=out
        for k in sorted([k for k,t in enumerate(toks) if t in ("-MF","-MQ")],reverse=True): del toks[k:k+2]
        toks=[t for t in toks if t!="-MD"]
        pfx=m.replace("pam_","")
        if m=="pam_unix": toks+=["-DPAM_UNIX_TRY_GETSPNAM"]  # read /etc/shadow directly (we run as root; no fork for the unix_chkpwd helper)
        toks+=["-Dpam_sm_%s=pam_%s_sm_%s"%(s,pfx,s) for s in SYMS]+["-D%s=%s_%s"%(x,pfx,x) for x in extra]
        r=subprocess.run(toks,cwd=P+"/build-wasm",env=env,capture_output=True,text=True)
        if r.returncode: print("COMPILE FAIL",m,e["file"],r.stderr[-300:]); return None
        outs.append(out)
    return outs
def defs(objs):
    d=set()
    for o in objs:
        for l in subprocess.check_output(["llvm-nm-19","--defined-only","--extern-only",o],text=True).splitlines():
            p=l.split()
            if len(p)==3 and p[1] in "TDBRV": d.add(p[2])
    return d
objs={}; ok=[]
for m in MODS:
    o=compile_mod(m,[]); 
    if o: objs[m]=o; ok.append(m)
# collision pass: names defined by >1 module, or by libpam
libpam=set()
for l in subprocess.check_output(["llvm-nm-19","--defined-only","--extern-only",S+"/lib/libpam.a"],text=True).splitlines():
    p=l.split()
    if len(p)==3 and p[1] in "TDBRV": libpam.add(p[2])
owner=collections.defaultdict(set)
for m in ok:
    for x in defs(objs[m]):
        if not x.startswith("pam_%s_sm_"%m.replace("pam_","")): owner[x].add(m)
conf={m:[] for m in ok}
for x,ms in owner.items():
    if len(ms)>1 or x in libpam:
        for m in ms: conf[m].append(x)
for m in ok:
    if conf[m]:
        o=compile_mod(m,conf[m]); objs[m]=o
        print("renamed in",m,":",len(conf[m]),"symbols")
# generate registry
SD="/home/claude/work/systemd/build-wasm/pam_systemd.so.p/src_login_pam_systemd.c.o"
tab=[]; decl=[]
for m in ok:
    d=defs(objs[m]); pfx=m.replace("pam_",""); rows=[]
    for s in SYMS:
        n="pam_%s_sm_%s"%(pfx,s)
        if n in d: decl.append("extern int %s(void*,int,int,const char**);"%n); rows.append('{"pam_sm_%s",(servicefn)%s}'%(s,n))
    tab.append((m+".so",rows))
d=defs([SD]); rows=[]
for s in SYMS:
    if "pam_sm_"+s in d: decl.append("extern int pam_sm_%s(void*,int,int,const char**);"%s); rows.append('{"pam_sm_%s",(servicefn)pam_sm_%s}'%(s,s))
tab.append(("pam_systemd.so",rows))
g='#include <string.h>\n#include <stddef.h>\ntypedef int (*servicefn)(void*,int,int,const char**);\n'+"\n".join(decl)+'\nstruct sym{const char*n;servicefn f;};struct mod{const char*name;const struct sym*s;int n;};\n'
for i,(n,r) in enumerate(tab): g+='static const struct sym t%d[]={%s};\n'%(i,",".join(r) if r else '{0,0}')
g+='static const struct mod mods[]={'+",".join('{"%s",t%d,%d}'%(n,i,len(r)) for i,(n,r) in enumerate(tab))+'};\n'
g+='''void *_pam_dlopen(const char *p){const char*b=strrchr(p,'/');b=b?b+1:p;for(size_t i=0;i<sizeof mods/sizeof*mods;i++)if(!strcmp(b,mods[i].name))return (void*)&mods[i];return NULL;}
servicefn _pam_dlsym(void*h,const char*s){const struct mod*m=h;for(int i=0;i<m->n;i++)if(!strcmp(s,m->s[i].n))return m->s[i].f;return NULL;}
void _pam_dlclose(void*h){(void)h;}
const char*_pam_dlerror(void){return "module not built in (static PAM registry)";}
'''
open(O+"/pam_static_glue.c","w").write(g)
subprocess.run(["/home/claude/work/compat/wasmcc-meson","-Os","-c",O+"/pam_static_glue.c","-o",O+"/glue.o"],env=env,check=True)
if os.path.exists(S+"/lib/libpam-static.a"): os.remove(S+"/lib/libpam-static.a")
allobjs=[O+"/glue.o"]+[x for m in ok for x in objs[m]]+[SD]
subprocess.run(["llvm-ar-19","rcs",S+"/lib/libpam-static.a"]+allobjs,check=True)
print("modules:",[(n,len(r)) for n,r in tab])
