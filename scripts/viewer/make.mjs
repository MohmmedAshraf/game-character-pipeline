import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "vite";

const here = path.dirname(fileURLToPath(import.meta.url)), out = path.join(here, "../out");
const model = (name) => fs.readFileSync(path.join(out, `${name}.glb`)).toString("base64");
const assets = { models: { full: model("champion"), light: model("champion-light") }, torso: JSON.parse(fs.readFileSync(path.join(out, "torso.json"), "utf8")) };
const result = await build({
  root: here, configFile: false, logLevel: "error",
  build: { write: false, minify: true, target: "esnext", lib: { entry: path.join(here, "main.ts"), formats: ["es"], fileName: "viewer" } },
});
const code = [result].flat()[0].output.find(({ type }) => type === "chunk").code.replaceAll("</script", "<\\/script");
const threeRoot = path.resolve(path.dirname(fileURLToPath(import.meta.resolve("three"))), "..");
const notices = [path.join(here, "../../LICENSE"), path.join(threeRoot, "LICENSE")]
  .map(file => fs.readFileSync(file, "utf8").trim()).join("\n\n");
const page = fs.readFileSync(path.join(here, "page.html"), "utf8").replace("<!--SCRIPT-->", () => `<!--\n${notices}\n-->\n<script>const ASSETS=${JSON.stringify(assets)};</script>\n<script type="module">${code}</script>`);
fs.writeFileSync(path.join(out, "champion.html"), page);
console.log("out/champion.html", (page.length / 1e6).toFixed(1), "MB");
