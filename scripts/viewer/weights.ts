import { Mesh, Raycaster, ShaderMaterial, SkinnedMesh, Vector2, type Camera } from "three";

const HUE = `vec3 hue(float h) { return clamp(abs(fract(h + vec3(0.0, 2.0, 1.0) / 3.0) * 6.0 - 3.0) - 1.0, 0.0, 1.0); }`;
const VERTEX = `
#include <common>
#include <skinning_pars_vertex>
#include <morphtarget_pars_vertex>
attribute vec3 edge;
uniform float bone;
varying vec3 vEdge;
varying vec3 vN;
varying vec3 vTint;
${HUE}
vec3 colorOf(float index) { return mix(vec3(0.95), hue(fract(index * 0.61803 + 0.08)), 0.45 + 0.35 * mod(index, 2.0)) * (0.72 + 0.28 * mod(floor(index / 2.0), 2.0)); }
void main() {
  vEdge = edge;
  #include <beginnormal_vertex>
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <begin_vertex>
  #include <morphtarget_vertex>
  #include <skinning_vertex>
  #include <project_vertex>
  vN = normalize(normalMatrix * objectNormal);
  vTint = vec3(0.6);
  #ifdef USE_SKINNING
    if (bone < 0.0) vTint = colorOf(skinIndex.x) * skinWeight.x + colorOf(skinIndex.y) * skinWeight.y + colorOf(skinIndex.z) * skinWeight.z + colorOf(skinIndex.w) * skinWeight.w;
    else vTint = vec3(dot(skinWeight, vec4(equal(skinIndex, vec4(bone)))));
  #endif
}`;

const FRAGMENT = `
varying vec3 vEdge;
varying vec3 vN;
varying vec3 vTint;
uniform float lines;
uniform float bone;
${HUE}
vec3 heat(float w) { return w < 0.002 ? vec3(0.02, 0.03, 0.30) : hue(0.66 * (1.0 - w)); }
void main() {
  vec3 wide = fwidth(vEdge);
  vec3 near = smoothstep(wide * 0.2, wide * 1.0, vEdge);
  float line = 1.0 - min(near.x, min(near.y, near.z));
  float light = 0.70 + 0.30 * max(dot(normalize(vN) * (gl_FrontFacing ? 1.0 : -1.0), normalize(vec3(-0.4, 0.6, 0.7))), 0.0);
  vec3 tint = bone < 0.0 ? vTint : heat(vTint.x);
  gl_FragColor = linearToOutputTexel(vec4(mix(tint * light, vec3(0.02), line * 0.75 * lines), 1.0));
}`;

const ALL_BONES = -1;
const chosen = { value: ALL_BONES }, lines = { value: 1 };
const uniforms = { bone: chosen, lines };
const weightsMaterial = (): ShaderMaterial => new ShaderMaterial({ vertexShader: VERTEX, fragmentShader: FRAGMENT, uniforms });

export function weightsOf(wire: Mesh): Mesh {
  const material = weightsMaterial();
  const shown = wire instanceof SkinnedMesh ? new SkinnedMesh(wire.geometry, material) : new Mesh(wire.geometry, material);
  if (shown instanceof SkinnedMesh && wire instanceof SkinnedMesh) shown.bind(wire.skeleton, wire.bindMatrix);
  shown.frustumCulled = false;
  shown.position.copy(wire.position); shown.quaternion.copy(wire.quaternion); shown.scale.copy(wire.scale);
  wire.parent!.add(shown);
  return shown;
}

export function showLines(on: boolean): void {
  lines.value = on ? 1 : 0;
}

export function chooseBone(index: number): void {
  chosen.value = index;
}

const ray = new Raycaster(), spot = new Vector2();

/** Shows the pull of the bone that holds the pressed place most; a press beside the body shows all bones again. */
export function pickBone(x: number, y: number, camera: Camera, meshes: readonly Mesh[]): string | undefined {
  ray.setFromCamera(spot.set((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), camera);
  for (const mesh of meshes) if (mesh instanceof SkinnedMesh) mesh.computeBoundingSphere();
  const hit = ray.intersectObjects([...meshes], false)[0];
  if (!hit?.face || !(hit.object instanceof SkinnedMesh)) { chooseBone(ALL_BONES); return undefined; }
  const { skinIndex, skinWeight } = hit.object.geometry.attributes as Record<string, { getComponent(i: number, k: number): number }>;
  let strongest = 0;
  for (let k = 1; k < 4; k += 1) if (skinWeight!.getComponent(hit.face.a, k) > skinWeight!.getComponent(hit.face.a, strongest)) strongest = k;
  const index = skinIndex!.getComponent(hit.face.a, strongest);
  chooseBone(index);
  return hit.object.skeleton.bones[index]!.name;
}
