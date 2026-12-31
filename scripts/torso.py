"""How far the dressed torso reaches in every direction and height, so that hanging cloth can stay outside it in every pose.

Worked out at rest. In a pose a point is turned back into the rest pose through the bones that hold the torso at its height,
pushed out along the table and turned forward again. The page does the same in viewer/beside_torso.ts."""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
FILE = HERE / "out" / "torso.json"
BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]
LOW, STEP, ROWS, TURNS = 0.92, 0.01, 64, 72
AXIS = -0.015
FADE = 0.04
NEAREST, LOOSE = (0.0, 0.0, 0.015), (0.030, 0.009, 0.022)
COARSE = 0.012


def measured(points, shares):
    """`points` cover the torso and what lies tight on it; `shares` are their weights on BONES, not summing to one where other bones pull too."""
    row = np.round((points[:, 1] - LOW) / STEP).astype(int)
    inside = (row >= 0) & (row < ROWS)
    points, shares, row = points[inside], shares[inside], row[inside]
    x, z = points[:, 0], points[:, 2] - AXIS
    turn = np.round(np.arctan2(x, z) / (2 * np.pi) * TURNS).astype(int) % TURNS
    reach, share = np.zeros((ROWS, TURNS)), np.zeros((ROWS, len(BONES)))
    np.maximum.at(reach, (row, turn), np.hypot(x, z))
    np.add.at(share, row, shares)
    for _ in range(TURNS):
        empty = reach == 0
        if not empty.any():
            break
        reach = np.where(empty, np.maximum(np.roll(reach, 1, 1), np.roll(reach, -1, 1)), reach)
    wide = np.max([np.roll(reach, k, 1) for k in (-1, 0, 1)], 0)
    wide = np.maximum(wide, np.maximum(np.vstack([wide[:1], wide[:-1]]), np.vstack([wide[1:], wide[-1:]])))
    for _ in range(2):
        wide = 0.5 * wide + 0.25 * (np.roll(wide, 1, 1) + np.roll(wide, -1, 1))
    share /= share.sum(1, keepdims=True)
    for _ in range(4):
        share = 0.5 * share + 0.25 * (np.vstack([share[:1], share[:-1]]) + np.vstack([share[1:], share[-1:]]))
    return {"bones": BONES, "low": LOW, "step": STEP, "axis": AXIS, "fade": FADE, "nearest": NEAREST, "loose": LOOSE, "coarse": COARSE, "reach": np.round(wide, 4).tolist(), "share": np.round(share, 4).tolist()}


def covering(entries):
    """Points spread over the faces of bound parts, with their weights."""
    spots, held = [], []
    for entry in entries:
        mesh = entry.data
        mesh.calc_loop_triangles()
        at = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", at)
        at = at.reshape(-1, 3)
        own = np.zeros((len(at), len(BONES)))
        slots = {entry.vertex_groups[name].index: k for k, name in enumerate(BONES) if name in entry.vertex_groups}
        for i, vertex in enumerate(mesh.vertices):
            for group in vertex.groups:
                if group.group in slots:
                    own[i, slots[group.group]] = group.weight
        corners = np.array([t.vertices[:] for t in mesh.loop_triangles])
        for a, b in ((0, 0), (0.5, 0), (0, 0.5), (0.5, 0.5), (1, 0), (0, 1), (1 / 3, 1 / 3)):
            mix = np.array([1 - a - b, a, b])
            spots.append(np.einsum("k,tkj->tj", mix, at[corners]))
            held.append(np.einsum("k,tkj->tj", mix, own[corners]))
    return np.concatenate(spots), np.concatenate(held)


def save(entries):
    points, shares = covering(entries)
    trunk = shares.sum(1) > 0.5
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(json.dumps(measured(points[trunk], shares[trunk])))


def outside(rest, now, layer, joints, matrices):
    """The same push as on the page. `layer`: 0 single cloth, 1 the lower and 2 the upper of two; the upper one always stays further out. Four more marks its inner side. `matrices`: rest to pose, one for each of `joints`."""
    table = json.loads(FILE.read_text())
    reach, share = np.array(table["reach"]), np.array(table["share"])
    bones = matrices[[joints.index(name) for name in table["bones"]]]

    def place(y):
        r = np.clip((y - table["low"]) / table["step"], 0, len(reach) - 1.001)
        return r.astype(int), r - r.astype(int)

    def holding(y):
        i, f = place(y)
        return np.einsum("vb,bij->vij", share[i] * (1 - f)[:, None] + share[i + 1] * f[:, None], bones)

    def reached(p):
        i, f = place(p[:, 1])
        turn = np.arctan2(p[:, 0], p[:, 2] - table["axis"]) / (2 * np.pi) % 1 * reach.shape[1]
        a = turn.astype(int) % reach.shape[1]
        b, s = (a + 1) % reach.shape[1], turn - turn.astype(int)
        return (reach[i, a] * (1 - s) + reach[i, b] * s) * (1 - f) + (reach[i + 1, a] * (1 - s) + reach[i + 1, b] * s) * f

    far = lambda p: np.hypot(p[:, 0], p[:, 2] - table["axis"])
    y = np.full(len(now), 1.25)
    for _ in range(3):
        held = holding(y)
        back = np.linalg.solve(held[:, :3, :3], (now - held[:, :3, 3])[:, :, None])[:, :, 0]
        y = back[:, 1]
    free = far(rest) - reached(rest)
    near, loose = np.array(table["nearest"])[layer % 4], np.array(table["loose"])[layer % 4]
    gap = np.where(free > near, near + loose * (1 - np.exp(-np.maximum(free - near, 0) / loose)), free)
    ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    high = table["low"] + table["step"] * (len(reach) - 1)
    on = ease((y - table["low"]) / table["fade"]) * ease((high - y) / table["fade"])
    r = np.maximum(far(back), 1e-4)
    push = np.maximum(reached(back) + gap - r, 0) * on
    back[:, 0] += back[:, 0] / r * push
    back[:, 2] += (back[:, 2] - table["axis"]) / r * push
    return np.einsum("vij,vj->vi", held[:, :3, :3], back) + held[:, :3, 3], push
