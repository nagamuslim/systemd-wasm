import { bootMachine, bootConsole, consoleDevice } from "@lowland/kernel";

const dec = new TextDecoder();
const enc = new TextEncoder();
const vm = (globalThis.vm = { out: "", early: "", state: "idle", error: null, machine: null, ctl: null });

function sink(field) {
  return new WritableStream({
    write(chunk) { vm[field] += dec.decode(Uint8Array.from(chunk), { stream: true }); },
  });
}

vm.start = async ({ initramfs, cpus = 1, args = [] }) => {
  try {
    vm.state = "booting";
    const initcpio = new Uint8Array(await (await fetch(initramfs)).arrayBuffer());
    const input = new ReadableStream({ start(c) { vm.ctl = c; } });
    vm.machine = await bootMachine({
      cpus, args, initcpio,
      plugins: [bootConsole(sink("early")), consoleDevice(input, sink("out"))],
    });
    vm.state = "running";
    vm.machine.closed.then(() => { vm.state = "closed"; }, (e) => { vm.state = "crashed"; vm.error = String(e && e.stack || e); });
  } catch (e) { vm.state = "failed"; vm.error = String(e && e.stack || e); }
};
vm.send = (s) => vm.ctl.enqueue(enc.encode(s));
vm.stop = async () => { try { vm.machine?.close(); await vm.machine?.closed; } catch {} };
window.addEventListener("error", (e) => { vm.error = (vm.error || "") + "\nwindow.error: " + e.message; });
window.addEventListener("unhandledrejection", (e) => { vm.error = (vm.error || "") + "\nunhandled: " + (e.reason?.stack || e.reason); });
document.getElementById("log").textContent = "harness ready";
