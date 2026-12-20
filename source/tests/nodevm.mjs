// nodevm.mjs --web WEBDIR [--net host|none] [--overlay FILE]...
// Boots the image of a `web` checkout in Node (no browser) and answers JSON lines on stdin:
//   {cmd, timeout}  -> {out, code}        run a shell command, timeout in seconds
//   {op: "bootlog"} -> {log}              everything the guest printed on the console since boot
// Needs a `web` with `overlays` support in lowland.js (see web-node-tcp-fix.patch) to load --overlay files such as extra-testfixtures.cpio.xz.
import readline from 'node:readline';
import path from 'node:path';
const a = process.argv.slice(2); const opt = (n, d) => { const i = a.indexOf(n); return i < 0 ? d : a[i + 1]; };
const web = path.resolve(opt('--web', '../../web')); const net = opt('--net', 'none');
const overlays = a.flatMap((x, i) => x === '--overlay' ? [a[i + 1]] : []);
process.chdir(web);
const { boot } = await import(path.join(web, 'node/index.mjs'));
let log = ''; const dec = new TextDecoder(); const add = c => { log = (log + dec.decode(c)).slice(-2_000_000); };
const vm = await boot({ net, overlays, onData: add, onKernel: add });
const rl = readline.createInterface({ input: process.stdin });
for await (const line of rl) {
  const m = JSON.parse(line); let msg;
  if (m.op === 'bootlog') msg = { log };
  else {
    try { const r = await vm.exec(m.cmd, { timeoutMs: (m.timeout ?? 30) * 1000 }); msg = { out: String(r.output ?? ''), code: r.code }; }   // exec() reads timeoutMs, not timeout
    catch (e) { msg = { out: '', code: -1, error: String(e.message || e) }; }
  }
  process.stdout.write(JSON.stringify(msg) + '\n');
}
await vm.close(); process.exit(0);
