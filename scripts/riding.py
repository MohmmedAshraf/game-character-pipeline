"""Tight cloth rides on the skin: whatever moves the skin under it moves the cloth by the same amount.

This is why the body stays whole under clothes and nothing has to be hidden: cloth and skin cannot drift apart."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from figure import REST, TRIANGLES

TREE = BVHTree.FromPolygons(REST.tolist(), TRIANGLES.tolist())


def place_on_skin(points):
    """For every point the three skin corners nearest under it and the share of each."""
    hits = [TREE.find_nearest(Vector(spot)) for spot in points]
    corners = TRIANGLES[[hit[2] for hit in hits]]
    a, b, c = (REST[corners[:, k]] for k in range(3))
    p, n = np.array([hit[0] for hit in hits]), np.cross(b - a, c - a)
    area = np.maximum((n * n).sum(1), 1e-18)
    u, w = (np.cross(c - b, p - b) * n).sum(1) / area, (np.cross(a - c, p - c) * n).sum(1) / area
    share = np.clip(np.stack([u, w, 1 - u - w], 1), 0, 1)
    return corners, share / share.sum(1, keepdims=True)


def ride(values, place):
    """Any value of the skin corners, carried to the cloth: bone weights, or the moves of a corrective shape."""
    corners, share = place
    return (values[corners] * share[:, :, None]).sum(1)
