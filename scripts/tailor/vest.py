"""Sample of tight cloth: a sleeveless top cut from the body's own quads. The lines stand for what you trace from the drawings, in metres."""
import numpy as np

from cloth import Scene, rim_of
from figure import REST
from fitted import Fold, cut_from_skin, folded, kept, on_arm, pleated
from kit import smooth

NECK_FRONT = np.array([[0.0, 1.355], [0.045, 1.395], [0.085, 1.455], [0.100, 1.520]])
NECK_BACK = np.array([[0.0, 1.440], [0.060, 1.452], [0.100, 1.520]])
ARMHOLE = np.array([[1.280, 0.260], [1.310, 0.165], [1.350, 0.140], [1.400, 0.134], [1.480, 0.140]])
HEM = 0.985
CLOTH = 0.0035
FRONT = [
    Fold([(-0.120, 1.400), (-0.085, 1.330), (-0.040, 1.280), (0.010, 1.250)], 0.0050, 0.034, 1),
    Fold([(0.125, 1.390), (0.095, 1.310), (0.050, 1.250), (-0.010, 1.215)], 0.0055, 0.036, -1),
    Fold([(-0.140, 1.200), (-0.080, 1.160), (0.000, 1.145), (0.070, 1.155)], 0.0050, 0.026, 1),
    Fold([(0.140, 1.130), (0.070, 1.090), (-0.020, 1.080), (-0.100, 1.095)], 0.0050, 0.026, 1),
    Fold([(-0.130, 1.060), (-0.050, 1.035), (0.050, 1.030), (0.120, 1.045)], 0.0040, 0.020, 1)]
BACK = [
    Fold([(-0.120, 1.390), (-0.080, 1.300), (-0.030, 1.220), (0.000, 1.140)], 0.0055, 0.038, 1),
    Fold([(0.120, 1.390), (0.085, 1.290), (0.040, 1.200), (0.010, 1.120)], 0.0055, 0.038, -1),
    Fold([(-0.120, 1.080), (-0.040, 1.055), (0.060, 1.060), (0.125, 1.085)], 0.0045, 0.022, 1)]


def ahead(p):
    """One in front of the body, nought behind."""
    return smooth(-0.03, 0.03, p[:, 2])


def cut(p, q):
    x, y = np.abs(q[:, 0]), q[:, 1]
    neck = y - np.interp(x, *NECK_FRONT.T) * ahead(p) - np.interp(x, *NECK_BACK.T) * (1 - ahead(p))
    side = np.where(on_arm(p), 0.05, x - np.interp(y, *ARMHOLE.T))
    return np.maximum.reduce([neck * 0.8, side, HEM - y])


def folds(p, q, sharp=None):
    front, back = folded(FRONT, q[:, :2], ahead(p), sharp), folded(BACK, q[:, :2], 1 - ahead(p), sharp)
    return np.hypot(front[0], back[0]), np.maximum(front[1], back[1])


def cut_out():
    return cut_from_skin(cut, lambda p, q: CLOTH + 0 * p[:, 0])


def near(p):
    """Without the arms: cloth that is caught between arm and ribs tears."""
    return (p[:, 1] > 0.86) & (p[:, 1] < 1.60) & (np.abs(p[:, 0]) < 0.215)


BODY = REST


def scene():
    """Starts on the skin, a little larger than the body, and settles there. Hands hold the shoulders and the hem."""
    piece, it = kept("vest", cut_out), Scene("vest", 1.0)
    p, quads = piece["points"], piece["fine"]
    rim = np.zeros(len(p), bool)
    rim[rim_of(quads)] = True
    loose = smooth(1.42, 1.25, p[:, 1])[:, None]
    it.add("vest", p, p * (1 + loose * [0.02, 0.0, 0.02]), quads, (rim & (p[:, 1] > 1.32)) | (p[:, 1] < HEM + 0.012))
    return it


def worn():
    fallen = scene().worn()["vest"]
    hem = lambda p: smooth(0.030, 0.008, p[:, 1] - HEM)
    return {"vest": (pleated(fallen, folds, hem), fallen["fine"])}
