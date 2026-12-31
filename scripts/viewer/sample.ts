import { Matrix4, SkinnedMesh, type Object3D } from "three";
import { CLIPS, Playing } from "./clips";
import { Swinging } from "./swinging";

/** Sample rest-to-pose bone matrices for tailor/through.py on a private copy of the rig. */
export function everyPose(root: Object3D, moments: number) {
  const mesh = root.getObjectByProperty("isSkinnedMesh", true);
  if (!(mesh instanceof SkinnedMesh)) throw new Error("No skinned mesh found");
  mesh.skeleton.pose();
  const { bones, boneInverses } = mesh.skeleton, matrix = new Matrix4();
  const playing = new Playing(root), swinging = new Swinging(root);
  const poses = Object.entries(CLIPS).flatMap(([clip, { seconds }]) => Array.from({ length: clip === "Rest pose" ? 1 : moments }, (_, i) => {
    const at = (i / moments) * seconds;
    playing.name = clip;
    playing.seconds = at;
    playing.apply();
    root.updateMatrixWorld(true);
    // Hold wind at the clip time so identical builds give repeatable measurements.
    for (let settle = 0; settle < 40; settle += 1) swinging.step(1 / 30, playing.forward, at);
    root.updateMatrixWorld(true);
    const matrices = bones.flatMap((bone, k) => {
      matrix.multiplyMatrices(bone.matrixWorld, boneInverses[k]!);
      return matrix.toArray().map((value) => +value.toFixed(6));
    });
    return { clip, at, breath: playing.breath, bones: matrices };
  }));
  return { bones: bones.map(({ name }) => name), poses };
}
