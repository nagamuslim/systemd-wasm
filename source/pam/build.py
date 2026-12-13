#!/usr/bin/env python3
import json, subprocess, os, shlex, re
P="/home/claude/work/linux-pam"; O="/home/claude/work/pamstatic"; S="/home/claude/work/sysroot"
env=dict(os.environ, SYSROOT=S)
SYMS=["authenticate","setcred","acct_mgmt","open_session","close_session","chauthtok"]
cc=json.load(open(P+"/build-wasm/compile_commands.json"))
mods={"pam_permit":"permit","pam_deny":"deny"}
objs=[]
for m,pfx in mods.items():
    e=[x for x in cc if x["file"].endswith("modules/%s/%s.c"%(m,m)) and ".so.p" in x["output"]][0]
    toks=shlex.split(e["command"]); out=O+"/%s.o"%m
    i=toks.index("-o"); toks[i+1]=out
    toks=[t for t in toks if t not in ("-MD",)]; 
    j=[k for k,t in enumerate(toks) if t in ("-MF","-MQ")]
    for k in sorted(j,reverse=True): del toks[k:k+2]
    toks+=["-D pam_sm_%s=pam_%s_sm_%s"%(s,pfx,s) for s in SYMS]
    toks=[t.replace("-D pam","-Dpam") for t in toks]
    subprocess.run(toks,cwd=P+"/build-wasm",env=env,check=True); objs.append(out)
def defined(o): return set(re.findall(r" T (\S+)", subprocess.check_output(["llvm-nm-19",o],text=True)))
tab=[]; decl=[]
for m,pfx in mods.items():
    d=defined(O+"/%s.o"%m); rows=[]
    for s in SYMS:
        n="pam_%s_sm_%s"%(pfx,s)
        if n in d: decl.append("extern int %s(void*,int,int,const char**);"%n); rows.append('{"pam_sm_%s",(servicefn)%s}'%(s,n))
    tab.append((m+".so",rows))
sd="/home/claude/work/systemd/build-wasm/pam_systemd.so.p/src_login_pam_systemd.c.o"; d=defined(sd); rows=[]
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
subprocess.run(["llvm-ar-19","rcs",S+"/lib/libpam-static.a",O+"/glue.o"]+objs+[sd],check=True)
print("registry:",[(n,len(r)) for n,r in tab])
