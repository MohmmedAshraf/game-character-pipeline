"""How far any place is from the skin. Everything the character wears is laid on this."""
import hashlib
from pathlib import Path

import numpy as np

from figure import REST, TRIANGLES

CELL, LOW = 0.010, np.array([0.0, -0.05, -0.27])
SIZE = (78, 216, 60)


def measured():
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(REST.tolist(), TRIANGLES.tolist())
    spots = np.stack(np.meshgrid(*[np.arange(n) for n in SIZE], indexing="ij"), -1).reshape(-1, 3) * CELL + LOW
    out = np.full(len(spots), 0.16, np.float32)
    for i, spot in enumerate(spots.tolist()):
        at, way, _, far = tree.find_nearest(spot, 0.16)
        if at is not None:
            side = sum((spot[k] - at[k]) * way[k] for k in range(3))
            out[i] = far if side > 0 else -far
    return out.reshape(SIZE)


def kept():
    """The measuring takes seconds, so it is kept until the body changes."""
    here = Path(__file__).parent
    mark = hashlib.sha1(REST.tobytes() + repr((CELL, LOW.tolist(), SIZE)).encode()).hexdigest()[:12]
    file = here / "out" / f"skin-{mark}.npy"
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        np.save(file, measured())
    return np.load(file)


def evened(grid, rounds):
    for _ in range(rounds):
        for axis in range(3):
            wide = np.pad(grid, [(1, 1) if k == axis else (0, 0) for k in range(3)], mode="reflect" if axis == 0 else "edge")
            cut = lambda a, b: tuple(slice(a, b) if k == axis else slice(None) for k in range(3))
            grid = (wide[cut(0, -2)] + 2 * wide[cut(1, -1)] + wide[cut(2, None)]) / 4
    return grid


GRID = kept()
EVEN = evened(GRID, 6)


def sample(grid, p):
    q = (np.abs(p * np.array([1, 0, 0])) + p * np.array([0, 1, 1]) - LOW) / CELL
    q = np.clip(q, 0, np.array(SIZE) - 1.001)
    i = q.astype(int)
    f = q - i
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                share = np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c - f[:, 2])
                out = out + share * grid[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
    return out.astype(np.float32)


def skin(p):
    return sample(GRID, p)


def over(p):
    """The skin as cloth feels it: hollows between the muscles are bridged."""
    return np.minimum(sample(EVEN, p), skin(p) - 0.001)


def reach(centers, ways, solid, far=0.42):
    """Comes in from outside along each way and stops where the solid begins."""
    centers, ways = np.broadcast_to(centers, ways.shape), np.asarray(ways, float)
    steps = np.linspace(far, 0.0, 85)
    r, found = np.zeros(len(ways)), np.zeros(len(ways), bool)
    for step in steps:
        hit = ~found & (solid((centers + ways * step).astype(np.float32)) < 0)
        r[hit] = step
        found |= hit
    low, high = r.copy(), r + steps[0] - steps[1]
    for _ in range(12):
        middle = (low + high) / 2
        inside = solid((centers + ways * middle[:, None]).astype(np.float32)) < 0
        low, high = np.where(inside, middle, low), np.where(inside, high, middle)
    return low
