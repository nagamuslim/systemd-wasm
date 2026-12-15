// nodevm.mjs WEBDIR [NET]  -- boots the image found in WEBDIR (a `web` checkout with initramfs-systemd3.cpio.xz in it) in Node,
// no browser, and answers JSON lines {cmd, timeout} on stdin with {out, code} on stdout.
import readline from 'node:readline';
const [web, net = 'host'] = process.argv.slice(2);
const { boot } = await import(`${web}/node/index.mjs`);
const vm = await boot({ net });
const rl = readline.createInterface({ input: process.stdin });
for await (const line of rl) {
  const { cmd, timeout = 30 } = JSON.parse(line);
  let msg;
  try { const r = await vm.exec(cmd, { timeout: timeout * 1000 }); msg = { out: String(r.output ?? r.stdout ?? ''), code: r.code }; }
  catch (e) { msg = { out: '', code: -1, error: String(e.message || e) }; }
  process.stdout.write(JSON.stringify(msg) + '\n');
}
await vm.close(); process.exit(0);
