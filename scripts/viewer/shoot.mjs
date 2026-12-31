import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const [page, folder, size, ...shots] = process.argv.slice(2);
const [width, height] = size.split("x").map(Number);
if (!existsSync(page)) { console.error(`${page} is missing: run ./build.sh first`); process.exit(1); }
const profile = mkdtempSync(join(tmpdir(), "shoot-"));
const CHROMES = { darwin: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", win32: "C:/Program Files/Google/Chrome/Application/chrome.exe", linux: "google-chrome" };
const chrome = spawn(process.env.CHROME ?? CHROMES[process.platform], ["--headless=new", `--user-data-dir=${profile}`, "--no-first-run", ...(process.platform === "darwin" ? ["--use-angle=metal"] : []), "--enable-gpu", "--hide-scrollbars", `--window-size=${width},${height}`, "--remote-debugging-port=0", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const stop = setTimeout(() => { console.log("TIMEOUT"); chrome.kill(); process.exit(1); }, 20000 + shots.length * 14000);
const port = await new Promise((done) => chrome.stderr.on("data", (text) => { const hit = /127\.0\.0\.1:(\d+)/.exec(text); if (hit) done(hit[1]); }));
const target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((it) => it.type === "page");
const socket = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((done) => { socket.onopen = done; });
let id = 0;
const waiting = new Map();
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data);
  if (message.id) waiting.get(message.id)?.(message.result ?? message.error);
  if (message.method === "Runtime.consoleAPICalled") console.log("page:", message.params.args.map((it) => it.value ?? it.description).join(" ").slice(0, 600));
  if (message.method === "Runtime.exceptionThrown") console.log("page error:", (message.params.exceptionDetails.exception?.description ?? message.params.exceptionDetails.text).slice(0, 600));
};
const send = (method, params = {}) => new Promise((done) => { waiting.set(++id, done); socket.send(JSON.stringify({ id, method, params })); });
await send("Runtime.enable");
await send("Page.enable");
await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
for (const shot of shots) {
  const [name, hash] = shot.split("::");
  const began = performance.now();
  await send("Page.navigate", { url: "about:blank" });
  await send("Page.navigate", { url: `file://${resolve(page)}#${hash}` });
  let ready = false;
  while (!ready && performance.now() - began < 12000) {
    await new Promise((done) => setTimeout(done, 100));
    ready = (await send("Runtime.evaluate", { expression: "document.querySelectorAll('[data-clip]').length > 0" })).result?.value === true;
  }
  const loaded = Math.round(performance.now() - began);
  await new Promise((done) => setTimeout(done, 500));
  if (name.endsWith(".json")) {
    const { result, exceptionDetails } = await send("Runtime.evaluate", { expression: "JSON.stringify(everyPose(6))", returnByValue: true });
    if (exceptionDetails) console.log("page error:", exceptionDetails.exception?.description);
    writeFileSync(join(folder, name), result.value ?? "");
    console.log(name, "written");
    continue;
  }
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(join(folder, name), Buffer.from(data, "base64"));
  console.log(name, ready ? "ready" : "NOT READY", loaded, "ms");
}
clearTimeout(stop);
chrome.kill();
await new Promise((done) => chrome.on("exit", done));
rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
