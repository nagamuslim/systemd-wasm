import sys,time,subprocess,re,os
sys.path.insert(0,"/mnt/skills/plugins/selenium-browser-testing/scripts")
from quick_check import build_driver
from selenium.webdriver.common.by import By
# Config (env): BRIDGE_FP = bridge fingerprint printed by the local Tor testbed's run-local.sh;
# WEB_URL = a running server for web/ with COOP/COEP (the testbed's servers/isolated_static_server.py does it);
# Q = extra query string; CMDS = scenario file (tests/cmds/cmdsN.py), exec'd below with run()/show().
# The default Q picks synthetic DNS, which a private Tor network needs (the page default is AdGuard DoT).
FP=os.environ["BRIDGE_FP"]
WEB_URL=os.environ.get("WEB_URL","http://127.0.0.1:8765").rstrip("/")
Q=os.environ.get("Q","&without=netcfg-adguard&with=netcfg")
URL=(WEB_URL+"/terminal.html?terms=2&bridge=ws://127.0.0.1:9443/&fp="+FP+"&cache=http://127.0.0.1:8041&hostmap="+os.environ.get("HM","loop.test=127.0.0.1")+Q)
d=build_driver(); d.set_window_size(1000,800); t0=time.time()
def P(*a): print("[%3.0fs]"%(time.time()-t0),*a,flush=True)
ANSI=re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[=>]|\x1b\].*?(\x07|\x1b\\)|\r")
def out(i=0): return ANSI.sub("",d.execute_script("return __t.out(%d)"%i))
def typ(t): d.find_element(By.CSS_SELECTOR,".pane.on .xterm-helper-textarea").send_keys(t)
def run(cmd,tag,to=60):
    n=len(out()); typ(cmd+"; echo "+tag+"_$?\n"); e=time.time()+to
    while time.time()<e:
        m=re.search(tag+r"_(\d+)",out()[n:])
        if m: return int(m.group(1)),[l for l in out()[n:].split("\n") if l.strip() and tag not in l and not l.startswith("SD#")]
        time.sleep(1)
    return None,out()[n:].split("\n")
def show(title,res,keep=14):
    rc,lines=res; print("--- %s (rc=%s)"%(title,rc)); [print("   ",l[:170]) for l in lines[(0 if os.environ.get('ALL') else 1):keep+1]]
try:
    d.get(URL)
    tb=time.time()
    while not d.execute_script("return __t.booted"):
        time.sleep(0.5)
        if time.time()-tb>120: break
    while "SD#" not in out() and time.time()-tb<150: time.sleep(0.5)
    P("overlays:",[l.split("overlays: ")[1][:200] for l in d.execute_script("return __t.log()") if "overlays:" in l][:1])
    P("prompt after %.1fs"%(time.time()-tb))
    boot=out(); P("boot log: WARNING lines:",len([l for l in boot.split("\n") if "WARNING" in l]),"| Failed lines:",[l[:110] for l in boot.split("\n") if "Failed" in l][:4])
    exec(open(os.environ["CMDS"]).read())
finally:
    d.quit()
