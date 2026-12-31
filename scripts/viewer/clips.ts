import { Bone, Euler, Quaternion, type Object3D } from "three";

type Turn = (bone: string, x: number, y: number, z: number) => void;
interface Clip { readonly seconds: number; readonly forward: number; pose(share: number, turn: Turn): number }

const CIRCLE = Math.PI * 2;
const SIDES = [["l", 1], ["r", -1]] as const;
const wave = (share: number, late = 0): number => Math.sin((share - late) * CIRCLE);

/** Sample moves made in code, so that the page holds no bought clips. A clip turns bones about the world's axes at rest and returns how far the hips rise. */
export const CLIPS: Readonly<Record<string, Clip>> = {
  "Rest pose": { seconds: 1, forward: 0, pose: () => 0 },
  Idle: {
    seconds: 4, forward: 0,
    pose(share, turn) {
      for (const [side, way] of SIDES) { turn(`upperarm_${side}`, 0.05, 0, way * (-0.52 + 0.02 * wave(share))); turn(`lowerarm_${side}`, -0.25, way * -0.1, way * -0.1); }
      turn("spine_03", 0.02 * wave(share, 0.1), 0.02 * wave(share), 0);
      turn("head", 0.03 * wave(share, 0.2), 0.10 * wave(share, 0.4), 0);
      return -0.004;
    },
  },
  Walk: {
    seconds: 1.05, forward: 0.3,
    pose(share, turn) {
      for (const [side, way] of SIDES) {
        const phase = side === "l" ? share : share + 0.5, swing = wave(phase);
        turn(`thigh_${side}`, -0.36 * swing - 0.05, 0, 0);
        turn(`calf_${side}`, 0.12 + 0.75 * Math.max(0, wave(phase, -0.22)), 0, 0);
        turn(`foot_${side}`, 0.16 * wave(phase, 0.25), 0, 0);
        turn(`upperarm_${side}`, 0.36 * swing, 0, way * -0.50);
        turn(`lowerarm_${side}`, -0.38 + 0.16 * swing, 0, 0);
      }
      turn("pelvis", 0.03, -0.10 * wave(share), 0);
      turn("spine_03", 0.03, 0.17 * wave(share), 0);
      turn("head", 0, -0.07 * wave(share), 0);
      return -0.014 + 0.010 * Math.cos(share * 2 * CIRCLE);
    },
  },
  "Wide poses": {
    seconds: 6, forward: 0,
    pose(share, turn) {
      const up = Math.max(0, wave(share)), across = Math.max(0, wave(share, 0.5)), bend = 0.5 - 0.5 * Math.cos(share * 2 * CIRCLE);
      for (const [side, way] of SIDES) {
        turn(`clavicle_${side}`, 0, 0, way * 0.30 * up);
        turn(`upperarm_${side}`, 0, way * -1.05 * across, way * (1.15 * up + 0.45 * across - 0.45 * (1 - up - across)));
        turn(`lowerarm_${side}`, 0, way * -0.75 * across, 0);
        turn(`thigh_${side}`, -0.85 * bend, 0, way * 0.12 * bend);
        turn(`calf_${side}`, 1.35 * bend, 0, 0);
        turn(`foot_${side}`, -0.50 * bend, 0, 0);
      }
      turn("spine_02", 0.22 * bend, 0.30 * wave(share, 0.25), 0);
      return -0.21 * bend;
    },
  },
};

const BREATH_SECONDS = 4;

export class Playing {
  private readonly bones = new Map<string, Bone>();
  private readonly hips: number;
  private readonly turn = new Quaternion();
  private readonly angles = new Euler();
  name = "Rest pose";
  seconds = 0;

  constructor(body: Object3D) {
    body.traverse((entry) => { if (entry instanceof Bone) this.bones.set(entry.name, entry); });
    this.hips = this.bones.get("pelvis")!.position.y;
  }

  get forward(): number { return CLIPS[this.name]!.forward; }

  get breath(): number { return this.name === "Rest pose" ? 0 : 0.5 - 0.5 * Math.cos((this.seconds / BREATH_SECONDS) * CIRCLE); }

  apply(): void {
    const clip = CLIPS[this.name]!;
    for (const [name, bone] of this.bones) if (!name.startsWith("swing_")) bone.quaternion.identity();
    const rise = clip.pose((this.seconds / clip.seconds) % 1, (name, x, y, z) => { this.bones.get(name)!.quaternion.copy(this.turn.setFromEuler(this.angles.set(x, y, z))); });
    this.bones.get("pelvis")!.position.y = this.hips + rise;
  }
}
