"""The clothes as bound and painted meshes: tight cloth rides on the skin, hanging cloth is lined and swings."""
import base64
import sys
import zlib
from pathlib import Path

import numpy as np

import kit
import rig
import riding
from figure import BONES, MOVES, body_weights
from kit import fbm, mix, rgb, smooth

sys.path.append(str(Path(__file__).parent / "tailor"))
import cape as cape_cut
import cloth_shape
import vest as vest_cut
from fitted import evened, outside_faces, outward

THICK, INNER = 0.003, 4
PLACES = {}


def piece(name):
    def numbers(text, columns):
        return np.frombuffer(zlib.decompress(base64.b85decode(text)), "<i4").reshape(-1, columns)

    points, quads = cloth_shape.PIECES[name]
    return np.cumsum(numbers(points, 3), 0) / 20000, numbers(quads, 4)


def faces_of(quads):
    return [q if q[2] != q[3] else q[:3] for q in quads.tolist()]


def vest():
    p, quads = piece("vest")
    quads = outside_faces(p, quads)
    place = riding.place_on_skin(p)
    # Add ease to the armhole after binding so the rim stays on the trunk during arm swing.
    armhole = smooth(0.135, 0.165, np.abs(p[:, 0])) * smooth(0.060, 0.015, np.abs(p[:, 1] - 1.31))
    p += outward(p, quads) * (0.004 * armhole[:, None])
    entry = kit.mesh_object("vest", p, faces_of(quads))
    rig.bind(entry, rig.four_bones(riding.ride(body_weights(), place)), BONES)
    PLACES["vest"] = place
    return entry


def ride_moves(entry):
    """The corrective shapes of the skin, on the cloth over it. The skin itself takes them as they are."""
    if not entry.data.shape_keys:
        entry.shape_key_add(name="Basis", from_mix=False)
    at = kit.corners_of(entry)
    for name, moves in MOVES.items():
        own = moves if entry.name == "skin" else riding.ride(moves, PLACES[entry.name])
        key = entry.shape_key_add(name=name, from_mix=False)
        key.data.foreach_set("co", (at + own).astype(np.float32).ravel())


CHAINS, LINKS = 3, 5


def hung(p, v):
    """Held by the flesh at the collar and by swinging bones further down."""
    table = riding.ride(body_weights(), riding.place_on_skin(p))
    trunk = [i for i, name in enumerate(BONES) if name.startswith(("spine", "neck", "clavicle"))]
    table = table[:, trunk] / np.maximum(table[:, trunk].sum(1, keepdims=True), 1e-6)
    net = p.reshape(cape_cut.DOWN, cape_cut.ACROSS, 3)
    columns, rows = np.linspace(4, cape_cut.ACROSS - 5, CHAINS).round().astype(int), np.linspace(4, cape_cut.DOWN - 1, LINKS + 1).round().astype(int)
    bones, swung = [BONES[i] for i in trunk], np.zeros((len(p), CHAINS * LINKS))
    side = np.clip((np.tile(np.arange(cape_cut.ACROSS), cape_cut.DOWN) - columns[0]) / (columns[1] - columns[0]), 0, CHAINS - 1)
    high = np.clip(np.interp(v * (cape_cut.DOWN - 1), rows, np.arange(LINKS + 1)) - 0.5, 0, LINKS - 1)
    for c, column in enumerate(columns):
        bones += rig.swing("cape", c, net[rows, column], "spine_05")
        for k in range(LINKS):
            swung[:, c * LINKS + k] = np.maximum(1 - np.abs(side - c), 0) * np.maximum(1 - np.abs(high - k), 0)
    share = cape_cut.on_swing(v)[:, None]
    return rig.four_bones(np.concatenate([table * (1 - share), swung * share], 1)), bones


def cape():
    """A lined sheet: outer and inner side THICK apart, closed by a hem, drawn from the front only."""
    p, quads = piece("cape")
    p = evened(p, quads, 0.3)
    # Let the hem clear the calves during a squat without lifting the shoulder seam.
    p[:, 2] -= 0.004 * smooth(0.76, cape_cut.LOW, p[:, 1])
    n = kit.unit(kit.sheet_normals(p.reshape(cape_cut.DOWN, cape_cut.ACROSS, 3)).reshape(-1, 3))
    if n[:, 2].mean() > 0:
        n = -n
    a, b, c, d = (p[quads[:, k]] for k in range(4))
    if (np.cross(c - a, d - b) * n[quads[:, 0]]).sum() < 0:
        quads = quads[:, ::-1]
    half, down, across = len(p), cape_cut.DOWN, cape_cut.ACROSS
    ring = np.concatenate([np.arange(across), np.arange(1, down) * across + across - 1, (down - 1) * across + np.arange(across - 2, -1, -1), np.arange(down - 2, 0, -1) * across])
    after = np.roll(ring, -1)
    sides = {tuple(side) for k in range(4) for side in quads[:, [k, (k + 1) % 4]].tolist()}
    if (int(ring[0]), int(after[0])) not in sides:
        ring, after = after, ring
    hem = np.stack([after, ring, ring + half, after + half], 1)
    faces = np.concatenate([quads, quads[:, ::-1] + half, hem])
    entry = kit.mesh_object("cape", np.concatenate([p, p - n * THICK]), faces, np.repeat([0, 1, 0], [len(quads), len(quads), len(hem)]))
    v = cape_cut.along(p)
    table, bones = hung(p, v)
    rig.bind(entry, np.concatenate([table, table]), bones)
    entry.data.attributes.new("_layer", "FLOAT", "POINT").data.foreach_set("value", np.repeat([0.0, float(INNER)], half).astype(np.float32))
    lay_flat(entry, np.tile(np.linspace(0, 1, across), down), v, half)
    return entry


def lay_flat(entry, u, v, half):
    """The two sides beside each other on the picture, like a sewing pattern. The hem runs on past the edge of the outer side."""
    layer = entry.data.uv_layers.new(name="paint")
    place = np.concatenate([np.stack([0.03 + 0.42 * u, 0.03 + 0.94 * v], 1), np.stack([0.55 + 0.42 * u, 0.03 + 0.94 * v], 1)])
    past = np.stack([0.03 + 0.42 * u + 0.012 * (np.sign(u - 0.5) * (np.abs(u - 0.5) > 0.4999)), 0.03 + 0.94 * v + 0.012 * (np.sign(v - 0.5) * (np.abs(v - 0.5) > 0.4999))], 1)
    count = len(entry.data.polygons)
    first_hem = count - 2 * (cape_cut.ACROSS + cape_cut.DOWN - 2)
    for polygon in entry.data.polygons:
        for loop in polygon.loop_indices:
            corner = entry.data.loops[loop].vertex_index
            layer.data[loop].uv = past[corner - half] if polygon.index >= first_hem and corner >= half else place[corner]


def woven(p, along, across, tone):
    return tone * (0.5 + 0.5 * np.sin(p[:, along] * 2600)) * (0.5 + 0.5 * np.sin(p[:, across] * 2600))


def paint_vest(t):
    p = t.at
    high, crease = vest_cut.folds(p, p, 0.004)
    tone = fbm(p * 22, 3) - 0.5
    color = mix(rgb("dcd3c3") * (1 + 0.10 * tone[:, None]), rgb("7d6f62"), 0.75 * np.clip(crease, 0, 1))
    color = mix(color, rgb("f3ece0"), 0.35 * smooth(0.002, 0.006, high))
    t.height, t.metres = 0.35 * high + woven(p, 0, 1, 0.00008), 0.0012
    return color


def paint_cape(t):
    p = t.at
    tone = fbm(p * [9, 5, 9], 3) - 0.5
    color = np.where((t.tag == 1)[:, None], rgb("4b2a26"), rgb("9c3b2a")) * (1 + 0.22 * tone[:, None])
    t.height, t.metres = woven(p, 0, 1, 0.0001), 0.0012
    return color


def unwrap_vest(entry):
    """Front and back are two pattern pieces, cut along the sides."""
    middle = np.empty(len(entry.data.polygons) * 3, np.float32)
    entry.data.polygons.foreach_get("center", middle)
    kit.unwrap(entry, cloth=(middle.reshape(-1, 3)[:, 2] < 0).astype(int))
