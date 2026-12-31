import { Color, DirectionalLight, HemisphereLight, Mesh, MeshDepthMaterial, PCFShadowMap, PerspectiveCamera, PlaneGeometry, RGBADepthPacking, Scene, ShadowMaterial, SkinnedMesh, Vector3, WebGLRenderer, type Material, type Object3D } from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { clone } from "three/examples/jsm/utils/SkeletonUtils.js";
import { BesideTorso, type Torso } from "./beside_torso";
import { CLIPS, Playing } from "./clips";
import { Gauges } from "./gauges";
import { everyPose } from "./sample";
import { Swinging } from "./swinging";
import { chooseBone, pickBone, showLines, weightsOf } from "./weights";
import { wireframeOf } from "./wireframe";

declare const ASSETS: { readonly models: Readonly<Record<"full" | "light", string>>; readonly torso: Torso };

interface Piece { readonly name: string; readonly light: boolean; readonly mesh: SkinnedMesh; readonly wire: Mesh; readonly weights: Mesh }
interface Figure { readonly root: Object3D; readonly playing: Playing; readonly swinging: Swinging; readonly pieces: readonly Piece[] }

const PART_NAMES: Readonly<Record<string, string>> = { skin: "Body", vest: "Vest", cape: "Cape" };
const LINED = "cape", BARE = "skin";
const options = new URLSearchParams(location.hash.slice(1));
const views = options.get("views")?.split(";").map((view) => view.split(",").map(Number));

const renderer = new WebGLRenderer({ antialias: true, preserveDrawingBuffer: views !== undefined });
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = PCFShadowMap;
document.body.prepend(renderer.domElement);
const scene = new Scene();
scene.background = new Color("#d9d5cc");
scene.add(new HemisphereLight("#fff8f0", "#a39a90", 1.5));
for (const [color, power, x, y, z] of [["#fff1e0", 2.2, -2.8, 5.2, 4.8], ["#f2f4ff", 1.0, 4.6, 2.2, 3.6], ["#fff4ec", 1.1, 1.2, 3.4, -5.4]] as const) {
  const light = new DirectionalLight(color, power);
  light.position.set(x, y, z);
  if (z > 4) {
    light.castShadow = true;
    light.shadow.mapSize.set(2048, 2048);
    light.shadow.radius = 3;
    light.shadow.normalBias = 0.02;
    light.shadow.bias = -0.0005;
    Object.assign(light.shadow.camera, { left: -1.6, right: 1.6, top: 1.8, bottom: -1.6, near: 0.5, far: 14 });
  }
  scene.add(light);
}
const floor = new Mesh(new PlaneGeometry(40, 40).rotateX(-Math.PI / 2), new ShadowMaterial({ opacity: 0.28 }));
floor.receiveShadow = true;
scene.add(floor);
const camera = new PerspectiveCamera(14, 1, 0.1, 100);
camera.position.set(0, 1.1, 9);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0.92, 0);
controls.enableDamping = true;
controls.minDistance = 1.5;
controls.maxDistance = 20;

const shown = { dressed: options.has("dressed"), light: options.has("light"), wire: options.has("wire"), weights: options.has("weights"), turning: false, paused: false };

async function figure(light: boolean): Promise<Figure> {
  const bytes = Uint8Array.from(atob(ASSETS.models[light ? "light" : "full"]), (c) => c.charCodeAt(0));
  const root = (await new GLTFLoader().parseAsync(bytes.buffer, "")).scene;
  const meshes: SkinnedMesh[] = [];
  root.traverse((entry) => { if (entry instanceof SkinnedMesh) meshes.push(entry); });
  const pieces = meshes.map((mesh): Piece => {
    const name = (mesh.material as Material).name;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    const wire = wireframeOf(mesh, !light), weights = weightsOf(wire);
    if (name === LINED) {
      const torso = new BesideTorso(ASSETS.torso, mesh.skeleton, light);
      for (const one of [mesh, wire, weights]) torso.hold(one.material as Material);
      mesh.customDepthMaterial = torso.hold(new MeshDepthMaterial({ depthPacking: RGBADepthPacking }));
    }
    for (const one of [wire, weights]) { one.morphTargetInfluences = mesh.morphTargetInfluences; one.morphTargetDictionary = mesh.morphTargetDictionary; }
    return { name, light, mesh, wire, weights };
  });
  scene.add(root);
  root.updateMatrixWorld(true);
  return { root, pieces, playing: new Playing(root), swinging: new Swinging(root) };
}

const figures = await Promise.all([figure(false), figure(true)]);
const now = (): Figure => figures[shown.light ? 1 : 0]!;
const isWorn = ({ name, light }: Piece): boolean => light === shown.light && (shown.dressed || name === BARE);
const gauges = new Gauges(renderer, () => now().pieces.filter(isWorn).map(({ name, mesh }) => ({ name: PART_NAMES[name] ?? name, mesh, champion: true })));

function refresh(): void {
  showLines(shown.wire);
  for (const { root, pieces } of figures) {
    root.visible = root === now().root;
    for (const piece of pieces) {
      const worn = isWorn(piece);
      piece.mesh.visible = worn && !shown.wire && !shown.weights;
      piece.wire.visible = worn && shown.wire && !shown.weights;
      piece.weights.visible = worn && shown.weights;
    }
  }
  for (const button of document.querySelectorAll<HTMLButtonElement>("[data-clip]")) button.ariaPressed = String(button.dataset.clip === now().playing.name);
}

function choose(name: string): void {
  for (const { playing } of figures) { playing.name = name; playing.seconds = 0; }
  refresh();
}

function step(seconds: number): void {
  for (const { playing } of figures) playing.seconds += seconds;
  const { root, playing, swinging, pieces } = now();
  playing.apply();
  root.updateMatrixWorld(true);
  swinging.step(seconds, playing.forward);
  for (const { mesh } of pieces) {
    const breath = mesh.morphTargetDictionary?.breath;
    if (breath !== undefined) mesh.morphTargetInfluences![breath] = playing.breath;
  }
  root.updateMatrixWorld(true);
}

function button(home: string, text: string, press: (it: HTMLButtonElement) => void, pressed?: boolean): HTMLButtonElement {
  const it = document.createElement("button");
  it.textContent = text;
  if (pressed !== undefined) it.ariaPressed = String(pressed);
  it.addEventListener("click", () => press(it));
  document.querySelector(home)!.append(it);
  return it;
}
for (const name of Object.keys(CLIPS)) button("#clips", name, () => choose(name)).dataset.clip = name;
for (const [key, text] of [["dressed", "Clothes"], ["light", "Lighter"], ["wire", "Wireframe"], ["weights", "Weights"], ["turning", "Turn"], ["paused", "Pause"]] as const) {
  button("#views", text, (it) => { shown[key] = !shown[key]; it.ariaPressed = String(shown[key]); refresh(); }, shown[key]);
}
button("#views", "Performance", (it) => { it.ariaPressed = String(gauges.toggle()); }, false);
renderer.domElement.addEventListener("dblclick", ({ clientX, clientY }) => {
  if (shown.weights) document.querySelector("#bone")!.textContent = pickBone(clientX, clientY, camera, now().pieces.filter(isWorn).map(({ weights }) => weights)) ?? "";
});
if (options.get("weights")) chooseBone(Number(options.get("weights")));

// Leave the current animation and spring state untouched while sampling.
Object.assign(globalThis, { everyPose: (moments: number) => everyPose(clone(now().root), moments) });

function picture(all: readonly (readonly number[])[]): void {
  const across = Number(options.get("across") ?? all.length), down = Math.ceil(all.length / across), wide = innerWidth / across, high = innerHeight / down, target = new Vector3();
  renderer.setScissorTest(true);
  all.forEach(([turn = 0, up = 0, x = 0, y = 0.92, z = 0, tall = 2.1], i) => {
    const far = tall / 2 / Math.tan((camera.fov * Math.PI) / 360), a = (turn * Math.PI) / 180, b = (up * Math.PI) / 180;
    camera.aspect = wide / high;
    camera.updateProjectionMatrix();
    camera.position.set(Math.sin(a) * Math.cos(b), Math.sin(b), Math.cos(a) * Math.cos(b)).multiplyScalar(far).add(target.set(x, y, z));
    camera.lookAt(target);
    const box = [(i % across) * wide, innerHeight - (Math.floor(i / across) + 1) * high, wide, high] as const;
    renderer.setViewport(...box);
    renderer.setScissor(...box);
    renderer.render(scene, camera);
  });
}

function resize(): void {
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();
choose(options.get("clip") ?? "Rest pose");

if (views) {
  document.body.classList.add("shot");
  for (const { playing } of figures) playing.seconds = Number(options.get("t") ?? 0);
  for (let i = 0; i < Number(options.get("settle") ?? 1.5) * 60; i += 1) { step(0); now().swinging.step(1 / 60, now().playing.forward); }
  now().root.updateMatrixWorld(true);
  picture(views);
} else {
  let before = performance.now();
  renderer.setAnimationLoop((time) => {
    const between = time - before;
    before = time;
    gauges.frame(between, () => {
      controls.autoRotate = shown.turning;
      controls.update();
      if (!shown.paused) step(Math.min(between / 1000, 0.05));
    }, () => renderer.render(scene, camera));
  });
}
