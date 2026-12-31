"""Cuts cloth on the flesh and lets it fall: every piece is a mesh of quads that is refined for the fall."""
import os
import shlex
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import kit
from figure import CELL, FACES, REST, TRIANGLES
from kit import unit
from skin import over

WORK = HERE.parent / "out" / "tailor"
WORK.mkdir(parents=True, exist_ok=True)


def sides_of(quads):
    pairs = np.concatenate([quads[:, [k, (k + 1) % 4]] for k in range(4)])
    pairs = np.sort(pairs[pairs[:, 0] != pairs[:, 1]], 1)
    pairs, count = np.unique(pairs, axis=0, return_counts=True)
    return pairs, count


def finer(quads, *channels):
    """Every quad in four. The old corners keep their numbers."""
    pairs, _ = sides_of(quads)
    n = int(quads.max()) + 1
    key = pairs[:, 0] * n + pairs[:, 1]
    flat = quads[:, 2] == quads[:, 3]
    middle = lambda a, b: n + np.searchsorted(key, np.minimum(a, b) * n + np.maximum(a, b))
    centre = n + len(pairs) + np.arange(len(quads))
    out = []
    for k in range(4):
        keep = ~flat | (k < 3)
        a, b, c = quads[:, k], quads[:, (k + 1) % 4], quads[:, (k - 1) % 4]
        b = np.where(flat & (k == 2), quads[:, 0], b)
        c = np.where(flat & (k == 0), quads[:, 2], c)
        rows = np.flatnonzero(keep)
        a, b, c = a[rows], b[rows], c[rows]
        out.append(np.stack([a, middle(a, b), centre[rows], middle(a, c)], 1))
    made = []
    for values in channels:
        middles = np.where(flat[:, None], values[quads[:, :3]].mean(1), values[quads].mean(1))
        made.append(np.concatenate([values, values[pairs].mean(1), middles]))
    return np.concatenate(out), *made


def rim_of(quads):
    pairs, count = sides_of(quads)
    return np.unique(pairs[count == 1])


def halves(quads, *shapes):
    """Two triangles of every quad, cut along the diagonal that leaves no sliver in any of the shapes."""
    def slimmest(*rings):
        out = np.full(len(quads), np.inf)
        for p in shapes:
            for ring in rings:
                a, b, c = (p[quads[:, k]] for k in ring)
                longest = np.maximum.reduce([np.linalg.norm(x - y, axis=1) for x, y in ((a, b), (b, c), (c, a))])
                out = np.minimum(out, np.linalg.norm(np.cross(b - a, c - a), axis=1) / np.maximum(longest, 1e-9))
        return out
    first = (quads[:, 2] == quads[:, 3]) | (slimmest((0, 1, 2), (0, 2, 3)) >= slimmest((0, 1, 3), (1, 2, 3)))
    out = np.concatenate([quads[first][:, [0, 1, 2]], quads[first][:, [0, 2, 3]], quads[~first][:, [0, 1, 3]], quads[~first][:, [1, 2, 3]]])
    return out[(out[:, 0] != out[:, 2]) & (out[:, 1] != out[:, 2])]


def outside(points, gap, field=over, rounds=8):
    """Lifts whatever lies closer to the skin than the gap."""
    points = np.asarray(points, float)
    for _ in range(rounds):
        lack = np.maximum(gap - field(points), 0)
        points = points + unit(kit.gradient(field, points.astype(np.float32), 0.004)) * np.asarray(lack)[:, None]
    return points


def welded(p, quads, near):
    """Draws corners closer than `near` together, so that no face is a sliver."""
    now = np.arange(len(p))
    pairs, _ = sides_of(quads)
    long = np.linalg.norm(p[pairs[:, 0]] - p[pairs[:, 1]], axis=1)
    rim = np.zeros(len(p), bool)
    rim[rim_of(quads)] = True
    taken = np.zeros(len(p), bool)
    for i in np.argsort(long):
        a, b = pairs[i]
        if long[i] > near:
            break
        if taken[a] or taken[b]:
            continue
        keep, drop = (a, b) if rim[a] or not rim[b] else (b, a)
        now[drop] = keep
        taken[a] = taken[b] = True
    out = []
    for quad in now[quads].tolist():
        ring = list(dict.fromkeys(quad))
        if len(ring) == 4:
            out.append(ring)
        elif len(ring) == 3:
            out.append([*ring, ring[2]])
    used, index = np.unique(np.array(out), return_inverse=True)
    return p[used], index.reshape(-1, 4)


def patch(cut):
    """The quads of the body inside a cut, their rim drawn on to the cut."""
    far = cut(REST)
    chosen = FACES[(far[FACES].mean(1) < 0) & (far[FACES].max(1) < 0.75 * CELL)]
    used, quads = np.unique(chosen, return_inverse=True)
    quads, p = quads.reshape(-1, 4), REST[used].copy()
    rim = rim_of(quads)
    pairs, count = sides_of(quads)
    beside, all_sides = pairs[count == 1], np.concatenate([pairs, pairs[:, ::-1]])
    beside = np.concatenate([beside, beside[:, ::-1]])
    many = np.maximum(np.bincount(all_sides[:, 0], minlength=len(p)), 1)[:, None]
    beside_many = np.maximum(np.bincount(beside[:, 0], minlength=len(p)), 1)
    inner = np.setdiff1d(np.arange(len(p)), rim)
    for _ in range(40):
        slope = kit.gradient(cut, p[rim].astype(np.float32), 0.002)
        p[rim] -= (cut(p[rim]) / np.maximum((slope * slope).sum(1), 0.2))[:, None] * slope * 0.7
        around = np.zeros_like(p)
        np.add.at(around, beside[:, 0], p[beside[:, 1]])
        p[rim] = p[rim] * 0.6 + around[rim] / beside_many[rim, None] * 0.4
        around = np.zeros_like(p)
        np.add.at(around, all_sides[:, 0], p[all_sides[:, 1]])
        p[inner] = p[inner] * 0.6 + around[inner] / many[inner] * 0.4
        way = unit(kit.gradient(over, p.astype(np.float32), 0.004))
        p = p - way * over(p)[:, None]
    return welded(p, quads, 0.4 * CELL)


def grid(down, across):
    at = np.arange(down * across).reshape(down, across)
    return np.stack([at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]], -1).reshape(-1, 4)


def capped(points, triangles):
    """The same surface with every opening closed: solvers count crossings to tell inside from outside."""
    ways = np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]])
    known = set(map(tuple, ways.tolist()))
    after = {}
    for a, b in ways.tolist():
        if (b, a) not in known:
            after.setdefault(b, []).append(a)
    points, triangles = [points], [triangles]
    count = len(points[0])
    while after:
        first = next(iter(after))
        ring, at = [first], first
        while True:
            onward = after[at].pop()
            if not after[at]:
                del after[at]
            if onward == first:
                break
            ring.append(onward)
            at = onward
        ring = np.array(ring)
        points.append(points[0][ring].mean(0)[None])
        triangles.append(np.stack([ring, np.roll(ring, -1), np.full(len(ring), count)], 1))
        count += 1
    return np.concatenate(points), np.concatenate(triangles)


class Scene:
    """Pieces that fall together, so that they lie on each other and not in each other."""

    def __init__(self, name, seconds, still=0.3):
        self.name, self.seconds, self.still, self.pieces, self.walls, self.count = name, seconds, still, [], [], 0

    def add(self, name, points, rest, quads, held, onward=None):
        """`rest` is the cloth's own size, `held` marks corners that hands hold, `onward` is where those hands go."""
        points = np.asarray(points, float)
        self.pieces.append(dict(name=name, first=self.count, size=len(points), quads=quads, start=points, rest=rest, held=held, goal=points if onward is None else onward))
        self.count += len(points)

    def wall(self, name, points, quads):
        """A garment already worn, an obstacle of its own: as part of the body it would leave the body open."""
        self.walls.append((name, points, quads))

    def hand_over(self, near, body):
        """`near(p)`: which part of the body the cloth can touch."""
        chosen = TRIANGLES[near(REST)[TRIANGLES].all(1)]
        used, faces = np.unique(chosen, return_inverse=True)
        body, faces = capped(body[used], faces.reshape(-1, 3))
        put = lambda key: np.concatenate([piece[key] for piece in self.pieces])
        triangles = np.concatenate([halves(p["quads"], p["start"], p["rest"]) + p["first"] for p in self.pieces])
        walls = {f"wall_{name}": points for name, points, _ in self.walls} | {f"wall_{name}_faces": halves(quads, points) for name, points, quads in self.walls}
        np.savez(WORK / f"{self.name}_cut.npz", **walls, start=put("start"), rest=put("rest"), goal=put("goal"), held=put("held"), faces=triangles, body=body, body_faces=faces, seconds=self.seconds, still=self.still)
        print(f"{self.name}: {self.count} corners of cloth, {len(faces)} triangles of body", flush=True)

    def fall(self):
        """CLOTH_SOLVER="command" swaps the solver: it gets the paths of <name>_cut.npz and <name>_worn.npz and writes the second."""
        paths = [str(WORK / f"{self.name}_{step}.npz") for step in ("cut", "worn")]
        if "CLOTH_SOLVER" in os.environ:
            subprocess.run([*shlex.split(os.environ["CLOTH_SOLVER"]), *paths], check=True)
        else:
            import drape
            drape.drape(*paths)

    def worn(self):
        x = np.load(WORK / f"{self.name}_worn.npz")["worn"]
        return {p["name"]: dict(points=x[p["first"]:p["first"] + p["size"]], fine=p["quads"]) for p in self.pieces}
