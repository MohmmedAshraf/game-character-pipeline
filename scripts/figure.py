"""The sample body: a plain mannequin made from a few solids, so that every script here runs on its own.

Replace this file for a real character. The other scripts only need these names:
REST corners in the rest pose, DRAWN the same corners in the pose of the drawings, FACING the way out at each corner,
FACES four corners a face, TRIANGLES, BONES, body_weights() and MOVES, the changes of shape that bones cannot do."""
import numpy as np

import kit
import rig
from kit import ball, egg, fbm, melt, mix, rgb, rod, smooth, unit

CELL = 0.020
BONES = [name for name in rig.PARENT if name != "root"]


def solid(p):
    q = np.asarray(p, np.float32) * [1, 1, 1]
    q[:, 0] = np.abs(q[:, 0])
    trunk = melt(egg(q, (0, 0.975, 0), (0.160, 0.115, 0.112)), egg(q, (0, 1.12, 0), (0.140, 0.170, 0.102)), 0.06)
    trunk = melt(trunk, egg(q, (0, 1.315, -0.005), (0.172, 0.165, 0.118)), 0.06)
    trunk = melt(trunk, ball(q, (0.160, 1.408, -0.010), 0.060), 0.05)
    head = melt(egg(q, (0, 1.672, 0.012), (0.077, 0.108, 0.096)), egg(q, (0, 1.610, 0.034), (0.052, 0.050, 0.058)), 0.04)
    head = melt(head, rod(q, (0, 1.42, -0.020), (0, 1.58, 0.0), 0.060, 0.052), 0.03)
    arm = melt(rod(q, rig.J["upperarm_l"], rig.J["lowerarm_l"], 0.051, 0.041), rod(q, rig.J["lowerarm_l"], rig.J["hand_l"], 0.041, 0.028), 0.03)
    hand = melt(rod(q, (0.560, 1.045, 0.010), (0.632, 0.968, 0.018), 0.031, 0.021), rod(q, (0.566, 1.030, 0.030), (0.592, 0.985, 0.064), 0.018, 0.016), 0.02)
    leg = melt(rod(q, rig.J["thigh_l"], rig.J["calf_l"], 0.086, 0.056), rod(q, rig.J["calf_l"], rig.J["foot_l"], 0.056, 0.037), 0.04)
    leg = melt(leg, egg(q, (0.113, 0.36, -0.026), (0.050, 0.110, 0.050)), 0.04)
    foot = rod(q, (0.115, 0.046, -0.030), (0.126, 0.036, 0.130), 0.043, 0.035)
    out = melt(melt(trunk, head, 0.04), melt(arm, hand, 0.03), 0.045)
    return melt(out, melt(leg, foot, 0.04), 0.05).astype(np.float32)


REST, FACES = kit.surface(solid, (-0.70, -0.04, -0.26), (0.70, 1.84, 0.26), CELL)
REST = REST.astype(float)
FACING = unit(kit.gradient(solid, REST.astype(np.float32), 0.003))
if (np.cross(REST[FACES[:, 2]] - REST[FACES[:, 0]], REST[FACES[:, 3]] - REST[FACES[:, 1]]) * FACING[FACES[:, 0]]).sum() < 0:
    FACES = FACES[:, ::-1]
DRAWN = REST
TRIANGLES = np.concatenate([FACES[:, [0, 1, 2]], FACES[:, [0, 2, 3]]])


def body_weights():
    """One row of bones for every corner."""
    return rig.weights(REST, BONES)


def swelling():
    """How far the chest moves out with a full breath."""
    x, y, z = REST.T
    return FACING * (0.012 * np.exp(-((y - 1.30) / 0.10) ** 2 - (x / 0.13) ** 4) * smooth(-0.06, 0.05, z))[:, None]


MOVES = {"breath": swelling()}


def in_shorts(p):
    """Metres inside the shorts, negative outside."""
    return np.minimum(np.minimum(1.030 - p[:, 1], p[:, 1] - 0.740), 0.30 - np.abs(p[:, 0]))


def paint(t):
    p = t.at
    tone = fbm(p * 14, 3) - 0.5
    color = mix(rgb("c9a58e"), rgb("b98a72"), smooth(-0.25, 0.35, tone + 0.25 * smooth(0.2, -0.6, t.facing[:, 1])))
    color = mix(color, rgb("3b4048") * (1 + 0.10 * tone[:, None]), smooth(-0.0015, 0.0015, in_shorts(p)))
    t.height, t.metres = 0.0004 * tone + 0.0016 * smooth(-0.001, 0.003, in_shorts(p)), 0.0022
    return color


def build():
    entry = kit.mesh_object("skin", REST, FACES)
    entry.data.normals_split_custom_set_from_vertices([tuple(v) for v in FACING])
    rig.bind(entry, body_weights(), BONES)
    return entry
