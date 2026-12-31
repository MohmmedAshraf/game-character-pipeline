import { Bone, Quaternion, Vector3, type Object3D } from "three";

interface Link { readonly bone: Bone; readonly rest: Quaternion; readonly tip: Vector3; readonly length: number; readonly at: Vector3; readonly speed: Vector3; readonly stiff: number; readonly bend: number; }

const STRAIGHT = new Quaternion();
const DAMPING = 0.62;
const STEP = 1 / 120;
const FLOOR = 0.03;
const KINDS: Readonly<Record<string, readonly [number, number, number]>> = { cape: [13, 0.9, 5], hair: [24, 0.35, 1.5] };

/** Bones named swing_<kind>_<chain>_<index> follow the body late, as springs. */
export class Swinging {
  private readonly links: Link[] = [];
  private readonly capsules: { a: Object3D; b: Object3D; radius: number }[] = [];
  private fresh = true;

  constructor(body: Object3D) {
    body.updateMatrixWorld(true);
    body.traverse((entry) => {
      if (!(entry instanceof Bone) || !entry.name.startsWith("swing_")) return;
      const child = entry.children.find((c) => c instanceof Bone);
      const tip = child ? child.position.clone() : new Vector3(0, 0.1, 0);
      const [stiff, bend] = KINDS[entry.name.split("_")[1]!]!;
      this.links.push({ bone: entry, rest: entry.quaternion.clone(), tip, length: tip.length(), at: new Vector3(), speed: new Vector3(), stiff, bend });
    });
    const find = (name: string): Object3D | undefined => body.getObjectByName(name);
    for (const [a, b, radius] of [["thigh_l", "calf_l", 0.185], ["calf_l", "foot_l", 0.165], ["thigh_r", "calf_r", 0.185], ["calf_r", "foot_r", 0.165], ["pelvis", "spine_03", 0.14], ["spine_03", "spine_05", 0.15]] as const) {
      const from = find(a), to = find(b);
      if (from && to) this.capsules.push({ a: from, b: to, radius });
    }
  }

  step(seconds: number, forward: number, time = performance.now() / 1000): void {
    if (this.fresh) {
      for (const link of this.links) { link.bone.quaternion.copy(link.rest); link.bone.updateMatrixWorld(true); link.at.copy(link.tip).applyMatrix4(link.bone.matrixWorld); link.speed.set(0, 0, 0); }
      this.fresh = false;
    }
    const steps = Math.min(8, Math.ceil(seconds / STEP));
    for (let i = 0; i < steps; i += 1) this.advance(seconds / steps, forward, time);
  }

  private advance(dt: number, forward: number, time: number): void {
    const spot = new Vector3(), goal = new Vector3(), pull = new Vector3(), turn = new Quaternion(), above = new Quaternion(), a = new Vector3(), b = new Vector3(), way = new Vector3(), now = new Vector3();
    for (const link of this.links) {
      const { bone } = link;
      bone.quaternion.copy(link.rest);
      bone.updateMatrixWorld(true);
      spot.setFromMatrixPosition(bone.matrixWorld);
      goal.copy(link.tip).applyMatrix4(bone.matrixWorld);
      const wind = KINDS[bone.name.split("_")[1]!]![2];
      const gust = 0.5 + 0.5 * Math.sin(time * 1.7 + spot.y * 3) * Math.sin(time * 0.9 + spot.x * 4);
      pull.copy(goal).sub(link.at).multiplyScalar(link.stiff * link.stiff);
      pull.addScaledVector(link.speed, -2 * DAMPING * link.stiff);
      pull.z -= wind * forward * (1 + 0.25 * gust);
      pull.x += wind * 0.10 * (gust - 0.4);
      link.speed.addScaledVector(pull, dt);
      link.at.addScaledVector(link.speed, dt);
      for (const capsule of this.capsules) {
        a.setFromMatrixPosition(capsule.a.matrixWorld); b.setFromMatrixPosition(capsule.b.matrixWorld);
        way.copy(b).sub(a);
        const t = Math.min(1, Math.max(0, now.copy(link.at).sub(a).dot(way) / way.lengthSq()));
        a.addScaledVector(way, t);
        now.copy(link.at).sub(a);
        const inside = capsule.radius - now.length();
        const rest = capsule.radius - goal.distanceTo(a);
        const push = inside - Math.max(0, rest);
        if (push > 0) { now.normalize(); link.at.addScaledVector(now, push); const into = link.speed.dot(now); if (into < 0) link.speed.addScaledVector(now, -into); }
      }
      way.copy(goal).sub(spot).normalize();
      now.copy(link.at).sub(spot).normalize();
      const angle = way.angleTo(now);
      const most = link.bend;
      turn.setFromUnitVectors(way, now);
      if (angle > 1e-4) { const soft = most * Math.tanh(angle / most); turn.slerp(STRAIGHT, 1 - soft / angle); }
      now.copy(way).applyQuaternion(turn);
      if (spot.y + now.y * link.length < FLOOR) {
        const down = Math.min(1, Math.max(-1, (FLOOR - spot.y) / link.length)), across = Math.hypot(now.x, now.z);
        if (across > 1e-3) now.set(now.x / across, 0, now.z / across); else now.set(0, 0, -1);
        now.multiplyScalar(Math.sqrt(1 - down * down)).setY(down);
        turn.setFromUnitVectors(way, now);
        link.speed.y = Math.max(0, link.speed.y);
      }
      link.at.copy(spot).addScaledVector(now, link.length);
      bone.parent!.getWorldQuaternion(above);
      bone.quaternion.copy(above).invert().multiply(turn).multiply(above).multiply(link.rest);
      bone.updateMatrixWorld(true);
    }
  }
}
