#!/usr/bin/env python3
"""Serve web/ from one or more zips. The FIRST zip that has a file wins, so a newer image zip goes first.
  python serve_zip_multi.py systemd-wasm-networking.zip                 # self-contained
  python serve_zip_multi.py image-v5.zip systemd-wasm-networking.zip    # a newer kernel/initramfs overrides the bundled ones
"/" opens terminal.html. Optional: --port 8765, --index /path/to/page.html (served for "/" instead), --quiet (do not print 404s)."""
import mimetypes, os, sys, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
PORT = int(opt("--port", "8765"))
_ci = opt("--index", ""); CUSTOM_INDEX = Path(_ci) if _ci else None
QUIET = "--quiet" in args
if QUIET: args.remove("--quiet")
ZIPS = [zipfile.ZipFile(p) for p in args]
if not ZIPS: sys.exit(__doc__)
PREFIX = "web/"
EXTRA = {".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".wasm": "application/wasm",
         ".html": "text/html; charset=utf-8", ".cpio": "application/octet-stream", ".json": "application/json"}
def ctype(p):
    for e, t in EXTRA.items():
        if p.endswith(e): return t
    return mimetypes.guess_type(p)[0] or "application/octet-stream"
def find(rel):
    for z in ZIPS:
        try:
            i = z.getinfo(PREFIX + rel)
            if not i.is_dir(): return z, i
        except KeyError: pass
    return None, None

class H(BaseHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def serve(self, head):
        rel = self.path.split("?", 1)[0].lstrip("/") or "terminal.html"
        if CUSTOM_INDEX and self.path.split("?", 1)[0] in ("/", "/index.html") and CUSTOM_INDEX.is_file():
            data = CUSTOM_INDEX.read_bytes()
            self.send_response(200); self.send_header("Content-Type", ctype(rel)); self.send_header("Content-Length", str(len(data))); self.end_headers()
            if not head: self.wfile.write(data)
            return
        z, info = find(rel)
        if info is None:
            if not QUIET: print("404", self.path, flush=True)
            return self.send_error(404)
        size, start, end = info.file_size, 0, info.file_size - 1
        rh = self.headers.get("Range")
        if rh and rh.startswith("bytes="):
            try:
                a, b = rh[6:].split("-", 1); start = int(a); end = min(int(b) if b else size - 1, size - 1)
                if start < 0 or end < start or start >= size: raise ValueError
            except Exception:
                self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); return self.end_headers()
            self.send_response(206); self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype(rel)); self.send_header("Content-Length", str(end - start + 1)); self.end_headers()
        if not head: self.wfile.write(z.read(info)[start:end + 1])
    def do_GET(self): self.serve(False)
    def do_HEAD(self): self.serve(True)
    def log_message(self, *a): pass

if __name__ == "__main__":
    print(f"Serving web from {len(ZIPS)} zip(s) at http://127.0.0.1:{PORT}/", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
