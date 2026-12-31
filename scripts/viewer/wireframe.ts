import { BufferAttribute, BufferGeometry, Mesh, ShaderMaterial, SkinnedMesh } from "three";

const VERTEX = `
#include <common>
#include <skinning_pars_vertex>
#include <morphtarget_pars_vertex>
attribute vec3 edge;
varying vec3 vEdge;
varying vec3 vN;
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
}`;

const FRAGMENT = `
varying vec3 vEdge;
varying vec3 vN;
void main() {
  vec3 wide = fwidth(vEdge);
  vec3 near = smoothstep(wide * 0.35, wide * 1.25, vEdge);
  float line = 1.0 - min(near.x, min(near.y, near.z));
  float light = 0.62 + 0.38 * max(dot(normalize(vN) * (gl_FrontFacing ? 1.0 : -1.0), normalize(vec3(-0.4, 0.6, 0.7))), 0.0);
  gl_FragColor = linearToOutputTexel(vec4(mix(vec3(0.72, 0.62, 0.54) * light, vec3(0.03, 0.02, 0.02), line * 0.9), 1.0));
}`;

const wireMaterial = (): ShaderMaterial => new ShaderMaterial({ vertexShader: VERTEX, fragmentShader: FRAGMENT, polygonOffset: true, polygonOffsetFactor: 1 });

function sharedCorners(a: readonly number[], b: readonly number[]): readonly number[] {
  return a.filter((corner) => b.includes(corner));
}

function withEdges(source: BufferGeometry, quads: boolean): BufferGeometry {
  const index = source.getIndex()!;
  const flat = source.toNonIndexed();
  const count = index.count / 3;
  const edge = new Float32Array(index.count * 3);
  const corners = (t: number): number[] => [0, 1, 2].map((k) => index.getX(t * 3 + k));
  const draw = (t: number, hidden: readonly number[]): void => {
    const own = corners(t);
    for (let k = 0; k < 3; k += 1) {
      const isHidden = hidden.length === 2 && hidden.every((corner) => corner !== own[k]);
      for (let v = 0; v < 3; v += 1) edge[(t * 3 + v) * 3 + k] = isHidden || v === k ? 1 : 0;
    }
  };
  for (let t = 0; t < count; t += 1) {
    const shared = quads && t + 1 < count ? sharedCorners(corners(t), corners(t + 1)) : [];
    draw(t, shared);
    if (shared.length === 2) { t += 1; draw(t, shared); }
  }
  flat.setAttribute("edge", new BufferAttribute(edge, 3));
  return flat;
}

export function wireframeOf(mesh: Mesh, quads = true): Mesh {
  const geometry = withEdges(mesh.geometry, quads), material = wireMaterial();
  const wire = mesh instanceof SkinnedMesh ? new SkinnedMesh(geometry, material) : new Mesh(geometry, material);
  if (wire instanceof SkinnedMesh && mesh instanceof SkinnedMesh) wire.bind(mesh.skeleton, mesh.bindMatrix);
  wire.frustumCulled = false;
  wire.position.copy(mesh.position); wire.quaternion.copy(mesh.quaternion); wire.scale.copy(mesh.scale);
  mesh.parent!.add(wire);
  return wire;
}
