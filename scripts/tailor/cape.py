"""Sample of hanging cloth: a flat sheet, gathered along the shoulders, that falls down the back over the vest."""
import numpy as np

import vest
from cloth import Scene, grid
from figure import REST
from fitted import on_skin, outside_faces
from kit import smooth

ACROSS, DOWN = 45, 57
TOP, LOW = 1.425, 0.42
NARROW, WIDE, GATHERED = 0.27, 0.56, 1.35
BEHIND = -0.215


def near(p):
    return (p[:, 1] > 0.30) & (p[:, 1] < 1.62)


BODY = REST


def sheet():
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, ACROSS), np.linspace(0, 1, DOWN))
    wide = NARROW * GATHERED + (WIDE - NARROW * GATHERED) * v
    return np.stack([u * wide, TOP + (LOW - TOP) * v, np.full(u.shape, BEHIND)], -1).reshape(-1, 3), u.ravel(), v.ravel()


def collar(u):
    """The line on the shoulders the sheet is sewn to."""
    line = np.stack([u * NARROW, TOP + 0.015 - 0.10 * u ** 2, -0.11 + 0.20 * u ** 2], 1)
    return on_skin(line, 0.016)[0]


def scene():
    flat, u, v = sheet()
    held = v < 1.5 / (DOWN - 1)
    sewn = flat.copy()
    top = collar(u[held])
    sewn[held] = top + np.stack([0 * v[held], -v[held] * (TOP - LOW), 0 * v[held]], 1)
    sewn[held] = np.where((v[held] > 0)[:, None], on_skin(sewn[held], 0.018)[0], sewn[held])
    it = Scene("cape", 3.0)
    points, quads = vest.worn()["vest"]
    it.wall("vest", points, outside_faces(points, quads))
    it.add("cape", flat, flat, grid(DOWN, ACROSS), held, sewn)
    return it


def along(points):
    """How far down the sheet every corner lies, from 0 at the collar to 1 at the hem."""
    return np.repeat(np.linspace(0, 1, DOWN), ACROSS)[:len(points)]


def worn():
    fallen = scene().worn()["cape"]
    return {"cape": (fallen["points"], fallen["fine"])}


def on_swing(v):
    return smooth(0.06, 0.30, v)
