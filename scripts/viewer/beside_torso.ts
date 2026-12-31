import { DataTexture, FloatType, NearestFilter, RedFormat, type Material, type SkinnedMesh } from "three";

export interface Torso { readonly bones: readonly string[]; readonly low: number; readonly step: number; readonly axis: number; readonly fade: number; readonly nearest: readonly number[]; readonly loose: readonly number[]; readonly coarse: number; readonly reach: readonly (readonly number[])[]; readonly share: readonly (readonly number[])[] }

const DECLARED = "#include <skinning_pars_vertex>", BENT = "#include <skinning_vertex>";

function table(rows: readonly (readonly number[])[]): DataTexture {
  const picture = new DataTexture(Float32Array.from(rows.flat()), rows[0]!.length, rows.length, RedFormat, FloatType);
  picture.minFilter = picture.magFilter = NearestFilter;
  picture.needsUpdate = true;
  return picture;
}

const real = (value: number): string => value.toFixed(5);

/** Keeps hanging cloth outside the dressed torso in every pose: the same steps as `outside` in torso.py. */
export class BesideTorso {
  private readonly reach: DataTexture;
  private readonly share: DataTexture;
  private readonly code: string;
  private readonly key: string;

  constructor(torso: Torso, skeleton: SkinnedMesh["skeleton"], coarse: boolean) {
    const more = coarse ? torso.coarse : 0;
    this.key = `beside torso ${more}`;
    this.reach = table(torso.reach);
    this.share = table(torso.share);
    const rows = torso.reach.length, turns = torso.reach[0]!.length;
    const bones = torso.bones.map((name) => skeleton.bones.findIndex((bone) => bone.name === name));
    if (bones.includes(-1)) throw new Error("the torso hangs on a bone the skeleton does not have");
    const holding = bones.map((bone, k) => `getBoneMatrix(${real(bone)}) * mix(texelFetch(torsoShare, ivec2(${k}, i), 0).r, texelFetch(torsoShare, ivec2(${k}, i + 1), 0).r, f)`).join(" + ");
    this.code = `
attribute float _layer;
uniform highp sampler2D torsoReach;
uniform highp sampler2D torsoShare;
float torsoRow(float y) { return clamp((y - ${real(torso.low)}) / ${real(torso.step)}, 0.0, ${real(rows - 1.001)}); }
mat4 torsoHolding(float y) { float r = torsoRow(y); int i = int(r); float f = fract(r); return ${holding}; }
float torsoReached(vec3 p) {
  float r = torsoRow(p.y), t = fract(atan(p.x, p.z - ${real(torso.axis)}) / 6.2831853) * ${real(turns)};
  int i = int(r), a = int(t) % ${turns}, b = (a + 1) % ${turns};
  float s = fract(t);
  return mix(mix(texelFetch(torsoReach, ivec2(a, i), 0).r, texelFetch(torsoReach, ivec2(b, i), 0).r, s), mix(texelFetch(torsoReach, ivec2(a, i + 1), 0).r, texelFetch(torsoReach, ivec2(b, i + 1), 0).r, s), fract(r));
}
vec3 besideTorso(vec3 rest, vec3 now) {
  vec2 middle = vec2(0.0, ${real(torso.axis)});
  mat4 held;
  vec3 back = vec3(0.0, 1.25, 0.0);
  for (int k = 0; k < 3; k += 1) { held = torsoHolding(back.y); back = (inverse(held) * vec4(now, 1.0)).xyz; }
  float free = length(rest.xz - middle) - torsoReached(rest);
  int layer = int(_layer + 0.5) % 4;
  float near = vec3(${torso.nearest.map((far) => real(far && far + more)).join(", ")})[layer], loose = vec3(${torso.loose.map((far) => real(far + more)).join(", ")})[layer];
  float gap = free > near ? near + loose * (1.0 - exp((near - free) / loose)) : free;
  float on = smoothstep(${real(torso.low)}, ${real(torso.low + torso.fade)}, back.y) * (1.0 - smoothstep(${real(torso.low + torso.step * (rows - 1) - torso.fade)}, ${real(torso.low + torso.step * (rows - 1))}, back.y));
  float r = max(length(back.xz - middle), 0.0001);
  float push = max(torsoReached(back) + gap - r, 0.0) * on;
  if (push <= 0.0) return now;
  back.xz += (back.xz - middle) / r * push;
  return (held * vec4(back, 1.0)).xyz;
}`;
  }

  hold<T extends Material>(material: T): T {
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { torsoReach: { value: this.reach }, torsoShare: { value: this.share } });
      shader.vertexShader = shader.vertexShader.replace(DECLARED, `${DECLARED}\n${this.code}`).replace(BENT, `${BENT}\ntransformed = besideTorso(position, transformed);`);
    };
    material.customProgramCacheKey = () => this.key;
    return material;
  }
}
