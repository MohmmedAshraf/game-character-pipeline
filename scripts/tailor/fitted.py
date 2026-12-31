"""Cloth that lies on the skin: cut from the body's own quads or wrapped round it, a few millimetres off, with folds traced from the drawings."""
import hashlib
import pickle
from pathlib import Path

import numpy as np

import kit
from cloth import finer, patch, rim_of, sides_of
from figure import BONES, DRAWN, REST, body_weights
from kit import smooth, unit
from skin import over

ARM = body_weights()[:, [name.startswith(("upperarm", "lowerarm", "hand")) for name in BONES]].sum(1)
TRUNK = np.flatnonzero((REST[:, 1] > 0.90) & (REST[:, 1] < 1.60) & (np.abs(REST[:, 0]) < 0.30))


def nearest(points, p, count):
    """The nearest few of the points, and how far they are."""
    index, far = np.empty((len(p), count), int), np.empty((len(p), count))
    for part in np.array_split(np.arange(len(p)), len(p) // 2000 + 1):
        size = ((p[part, None] - points[None]) ** 2).sum(2)
        index[part] = np.argpartition(size, count, axis=1)[:, :count]
        far[part] = np.sqrt(np.take_along_axis(size, index[part], 1))
    return index, far


def drawn(p):
    """Where a place on the body lies in the pose of the drawings."""
    near, far = nearest(REST[TRUNK], p, 8)
    pull = 1 / (far + 0.004) ** 2
    shift = (DRAWN - REST)[TRUNK][near]
    return p + (shift * pull[:, :, None]).sum(1) / pull.sum(1, keepdims=True)


def on_arm(p):
    """Places on the arms, below the shoulder."""
    return (ARM[nearest(REST, p, 1)[0][:, 0]] > 0.6) & (p[:, 1] < 1.38)


def evened(p, quads, share=0.5):
    """Every corner drawn towards the middle of its neighbours; the rim only along itself."""
    pairs, count = sides_of(quads)
    out = p.copy()
    for chosen, links in ((np.setdiff1d(np.arange(len(p)), rim_of(quads)), pairs), (rim_of(quads), pairs[count == 1])):
        links = np.concatenate([links, links[:, ::-1]])
        many = np.maximum(np.bincount(links[:, 0], minlength=len(p)), 1)[:, None]
        around = np.stack([np.bincount(links[:, 0], column[links[:, 1]], len(p)) for column in p.T], 1) / many
        out[chosen] += (around[chosen] - p[chosen]) * share
    return out


def trued(p, quads, rounds):
    """Takes the steps out of the edge of a cut."""
    pairs, count = sides_of(quads)
    links, rim = pairs[count == 1], rim_of(quads)
    links = np.concatenate([links, links[:, ::-1]])
    many = np.maximum(np.bincount(links[:, 0], minlength=len(p)), 1)[:, None]
    for k in range(2 * rounds):
        around = np.stack([np.bincount(links[:, 0], column[links[:, 1]], len(p)) for column in p.T], 1) / many
        p = p.copy()
        p[rim] += (around[rim] - p[rim]) * (-0.53 if k % 2 else 0.50)
    return p


def taut(p, quads, rounds):
    """Draws cloth tight: it spans the hollows and touches the body only where it stands out."""
    rim = rim_of(quads)
    for _ in range(rounds):
        held = p[rim]
        p = evened(p, quads)
        p[rim] = held
        lack = np.maximum(-over(p.astype(np.float32)), 0)
        touching = np.flatnonzero(lack > 0)
        p[touching] += unit(kit.gradient(over, p[touching].astype(np.float32), 0.004)) * lack[touching, None]
    return p


def outward(p, quads):
    a, b, c, d = (p[quads[:, k]] for k in range(4))
    flat = np.where((quads[:, 2] == quads[:, 3])[:, None], np.cross(b - a, c - a), np.cross(c - a, d - b))
    out = np.zeros_like(p)
    for k in range(4):
        np.add.at(out, quads[:, k], flat)
    out = unit(out)
    away = unit(kit.gradient(over, p.astype(np.float32), 0.004))
    return out * np.sign((out * away).sum(1).mean())


def outside_faces(p, quads):
    """The same quads, all turned outward."""
    n = np.cross(p[quads[:, 2]] - p[quads[:, 0]], p[quads[:, 3]] - p[quads[:, 1]])
    return quads if (n * outward(p, quads)[quads[:, 0]]).sum() > 0 else np.where((quads[:, 2] == quads[:, 3])[:, None], quads[:, [1, 0, 2, 2]], quads[:, ::-1])


def kept(name, make):
    """Cutting takes half a minute, so its result is kept until the body or the cut changes."""
    here = Path(__file__).parent
    mark = hashlib.sha1(b"".join((here / file).read_bytes() for file in ("fitted.py", "cloth.py", f"{name}.py", "../figure.py", "../rig.py"))).hexdigest()[:12]
    file = here.parent / "out" / "tailor" / f"{name}_fitted.pkl"
    if file.exists():
        known, pieces = pickle.loads(file.read_bytes())
        if known == mark:
            return pieces
    pieces = make()
    file.write_bytes(pickle.dumps((mark, pieces)))
    return pieces


class Fold:
    """A line of the drawing where cloth folds over cloth: it rises slowly towards the line on one side and drops sharply past it."""

    def __init__(self, points, high, wide, side=1, sharp=0.0055):
        self.p, self.high, self.wide, self.side, self.sharp = np.array(points, float), high, wide, side, sharp
        self.long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.p, axis=0), axis=1))])

    def __call__(self, q, sharp=None):
        """Height in metres and how deep in the crease, for places on the drawing."""
        best, away, along = np.full(len(q), 1e9), np.zeros(len(q)), np.zeros(len(q))
        for k in range(len(self.p) - 1):
            a, b = self.p[k], self.p[k + 1]
            way = b - a
            size = np.linalg.norm(way)
            s = np.clip((q - a) @ way / size ** 2, 0, 1)
            off = q - a - s[:, None] * way
            d = np.linalg.norm(off, axis=1)
            closer = d < best
            best = np.where(closer, d, best)
            away = np.where(closer, np.sign(way[0] * off[:, 1] - way[1] * off[:, 0]) * d * self.side, away)
            along = np.where(closer, self.long[k] + s * size, along)
        sharp = sharp or self.sharp
        share = along / self.long[-1]
        ends = smooth(0, 0.16, share) * smooth(1, 0.78, share)
        rise = np.where(away > 0, np.exp(-(np.maximum(away, 0) / self.wide) ** 1.3), smooth(-2 * sharp, 0, away))
        crease = np.exp(-np.maximum(away, 0) / sharp) * np.exp(-np.maximum(-away, 0) / (4 * sharp))
        return self.high * ends * rise, ends * crease * min(self.high / 0.003, 1.3)


def folded(folds, q, on=1.0, sharp=None):
    """All folds together: overlapping ones do not pile up."""
    high, deep = np.zeros(len(q)), np.zeros(len(q))
    for fold in folds:
        room = 3 * fold.wide
        near = np.flatnonzero(((q > fold.p.min(0) - room) & (q < fold.p.max(0) + room)).all(1))
        h, d = fold(q[near], sharp)
        on_near = on[near] if np.ndim(on) else on
        high[near] = np.hypot(high[near], h * on_near)
        deep[near] = np.maximum(deep[near], d * on_near)
    return high, deep


def on_skin(p, gap, field=over, rounds=5):
    """Lays places at a distance from the skin, along the way out."""
    for _ in range(rounds):
        way = unit(kit.gradient(field, p.astype(np.float32), 0.004))
        p = p - way * (field(p.astype(np.float32)) - gap)[:, None]
    return p, unit(kit.gradient(field, p.astype(np.float32), 0.004))


def cut_from_skin(cut, gap, rounds=110):
    """Cloth drawn tight over the body, once refined. `cut(p, q)` and `gap(p, q)` take places on the body and on the drawing."""
    p, coarse = patch(lambda p: cut(p, drawn(p)).astype(np.float32))
    quads, fine = finer(coarse, p)
    fine = taut(on_skin(trued(fine, quads, 12), 0.0)[0], quads, rounds)
    q = drawn(on_skin(fine, 0.0)[0])
    return dict(points=fine + outward(fine, quads) * gap(fine, q)[:, None], quads=coarse, fine=quads, coarse=len(p))


def pleated(piece, folds, calm):
    """The drawn folds, laid into cloth that has already settled. `calm(p)`: where its own crumples are ironed out."""
    quads, p = piece["fine"], trued(piece["points"], piece["fine"], 12)
    for _ in range(8):
        p = p + (evened(p, quads) - p) * calm(p)[:, None]
    high = folds(p, drawn(on_skin(p, 0.0)[0]))[0]
    return p + outward(p, quads) * high[:, None]
