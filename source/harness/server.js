import { createReadStream, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize } from "node:path";
const root = process.cwd();
const types = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".wasm": "application/wasm", ".cpio": "application/octet-stream" };
createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  const rel = normalize(p === "/" ? "index.html" : p.slice(1));
  if (rel.includes("..")) return res.writeHead(403).end();
  let path = join(root, rel), st;
  try { st = statSync(path); if (!st.isFile()) throw 0; } catch { return res.writeHead(404).end(); }
  res.writeHead(200, { "Content-Type": types[extname(path)] ?? "application/octet-stream", "Content-Length": st.size,
    "Cross-Origin-Embedder-Policy": "require-corp", "Cross-Origin-Opener-Policy": "same-origin", "Cross-Origin-Resource-Policy": "same-origin", "Cache-Control": "no-store" });
  if (req.method === "HEAD") res.end(); else createReadStream(path).pipe(res);
}).listen(8765, "127.0.0.1", () => console.log("listening 8765"));
