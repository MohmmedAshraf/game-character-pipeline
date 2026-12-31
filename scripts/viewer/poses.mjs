import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { MeshBasicMaterial } from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { runnerImport } from "vite";

const out = join(import.meta.dirname, "../out");
const model = join(out, "champion.glb");
if (!existsSync(model)) throw new Error("Missing out/champion.glb. Run ./build.sh first.");

// Only the rig is needed. Skip image decoding so the loader works without a DOM.
const loader = new GLTFLoader().register(() => ({
  name: "PoseMaterials",
  loadMaterial: async () => new MeshBasicMaterial(),
}));
const { scene } = await loader.parseAsync(new Uint8Array(readFileSync(model)).buffer, "");
const { module: { everyPose } } = await runnerImport(join(import.meta.dirname, "sample.ts"));
const data = everyPose(scene, 6);
mkdirSync(join(out, "pictures"), { recursive: true });
writeFileSync(join(out, "pictures/poses.json"), JSON.stringify(data));
console.log("out/pictures/poses.json", data.poses.length, "poses,", data.bones.length, "bones");
