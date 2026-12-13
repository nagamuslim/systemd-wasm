"""Selenium driver for the wasm-linux harness (uses the selenium-browser-testing skill's build_driver)."""
import sys, time, json
sys.path.insert(0, "/mnt/skills/plugins/selenium-browser-testing/scripts")
from quick_check import build_driver

class VM:
    def __init__(self, url="http://127.0.0.1:8765/", initramfs="/initramfs.cpio", cpus=1, args=None):
        self.d = build_driver()
        self.d.set_script_timeout(30)
        self.d.get(url)
        self.d.set_page_load_timeout(60)
        self.t0 = time.time()
        self.d.execute_script("globalThis.vm.start(arguments[0])", {"initramfs": initramfs, "cpus": cpus, "args": args or []})
    def js(self, expr): return self.d.execute_script("return " + expr)
    @property
    def state(self): return self.js("vm.state")
    @property
    def out(self): return self.js("vm.out")
    @property
    def early(self): return self.js("vm.early")
    @property
    def error(self): return self.js("vm.error")
    def send(self, s): self.d.execute_script("vm.send(arguments[0])", s)
    def wait_for(self, needle, timeout=120, poll=0.5):
        t = time.time()
        while time.time() - t < timeout:
            o = self.out
            if needle in o: return True
            if self.state in ("failed", "crashed", "closed"): return False
            time.sleep(poll)
        return False
    def run(self, cmd, until, timeout=60):
        n = len(self.out); self.send(cmd + "\n")
        ok = self.wait_for(until, timeout) if until else (time.sleep(timeout), True)[1]
        return ok, self.out[n:]
    def console_log(self):
        try: return self.d.get_log("browser")
        except Exception as e: return [str(e)]
    def close(self):
        try: self.d.execute_script("vm.stop()")
        except Exception: pass
        self.d.quit()
