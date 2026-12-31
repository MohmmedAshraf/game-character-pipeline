"""Report visible-depth overlaps on the full sample mesh at sampled poses.

Run node viewer/poses.mjs from scripts/ first. Inspect hits from multiple angles.
This only checks points covered at rest and cannot detect floating cloth.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "lighter")]
import torso
from lighten import OUT, Glb

DEEP, NEAREST, SHOWN = 0.045, 10, 0.0005
TRUNK = ("spine", "clavicle", "neck", "pelvis", "thigh", "upperarm")
COVERS = {"vest": (TRUNK, ()), "cape": (("spine", "neck", "clavicle", "pelvis", "thigh", "calf"), ("vest",))}


class Part:
    def __init__(self, glb, name):
        one = next(m for m in glb.json["meshes"] if m["name"] == name)["primitives"][0]
        attributes = one["attributes"]
        self.rest, self.way = glb.values(attributes["POSITION"]).astype(float), glb.values(attributes["NORMAL"]).astype(float)
        self.held, self.share = glb.values(attributes["JOINTS_0"]).astype(int), glb.values(attributes["WEIGHTS_0"]).astype(float)
        self.breath = glb.values(one["targets"][0]["POSITION"]).astype(float) if "targets" in one else 0
        self.layer = glb.values(attributes["_LAYER"]).ravel().round().astype(int) if "_LAYER" in attributes else None
        faces = glb.values(one["indices"]).reshape(-1, 3).astype(int)
        self.faces = faces if self.layer is None else faces[(self.layer[faces] == 0).all(1)]

    def posed(self, matrices, breath, joints):
        """Hanging cloth is kept outside the torso as on the page."""
        mixed = np.einsum("vk,vkij->vij", self.share, matrices[self.held])
        now = np.einsum("vij,vj->vi", mixed[:, :3, :3], self.rest + self.breath * breath) + mixed[:, :3, 3]
        if self.layer is not None:
            now = torso.outside(self.rest, now, self.layer, joints, matrices)[0]
        return now, np.einsum("vij,vj->vi", mixed[:, :3, :3], self.way)


def through(cloth, faces, skin, facing):
    """How far every skin corner stands above the cloth, and through which triangle and where."""
    corner = cloth[faces]
    a, b, c = corner[:, 0], corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]
    normal = np.cross(b, c)
    size = np.maximum((normal * normal).sum(1), 1e-18)
    flat = normal / np.sqrt(size)[:, None]
    _, near = cKDTree(corner.mean(1)).query(skin, NEAREST, distance_upper_bound=0.08)
    v, k = np.nonzero(near < len(faces))
    t = near[v, k]
    off = skin[v] - a[t]
    above = (off * flat[t]).sum(1)
    s, w = (np.cross(off, c[t]) * normal[t]).sum(1) / size[t], (np.cross(b[t], off) * normal[t]).sum(1) / size[t]
    hit = (s > -0.02) & (w > -0.02) & (s + w < 1.02) & (above > 0) & (above < DEEP) & ((facing[v] * flat[t]).sum(1) > 0.1)
    return v[hit], t[hit], above[hit], np.stack([1 - s - w, s, w], 1)[hit]


def covered(cloth, faces, skin):
    """Which skin corners lie under this cloth at rest: the only ones it has to cover."""
    corner = cloth[faces]
    a, b, c = corner[:, 0], corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]
    normal = np.cross(b, c)
    size = np.maximum((normal * normal).sum(1), 1e-18)
    flat = normal / np.sqrt(size)[:, None]
    _, near = cKDTree(corner.mean(1)).query(skin, 24, distance_upper_bound=0.12)
    v, k = np.nonzero(near < len(faces))
    t = near[v, k]
    off = skin[v] - a[t]
    above = (off * flat[t]).sum(1)
    s, w = (np.cross(off, c[t]) * normal[t]).sum(1) / size[t], (np.cross(b[t], off) * normal[t]).sum(1) / size[t]
    out = np.zeros(len(skin), bool)
    out[v[(s > 0) & (w > 0) & (s + w < 1) & (above < 0.001) & (above > -0.10)]] = True
    return out


def main(file):
    data, glb = json.loads(Path(file).read_text()), Glb(OUT / "champion.glb")
    joints = [glb.json["nodes"][j]["name"] for j in glb.json["skins"][0]["joints"]]
    order = [data["bones"].index(name) for name in joints]
    parts = {name: Part(glb, name) for name in ("skin", *COVERS)}
    skin = parts["skin"]
    main_bone = [joints[j] for j in skin.held[np.arange(len(skin.rest)), skin.share.argmax(1)]]
    under = {}
    for name, (bones, below) in COVERS.items():
        cloth = parts[name]
        fits = covered(cloth.rest, cloth.faces, skin.rest) & np.array([bone.startswith(bones) for bone in main_bone])
        under[name] = [("skin", fits), *((other, covered(cloth.rest, cloth.faces, parts[other].rest)) for other in below)]
    seen = {name: {} for name in COVERS}
    for pose in data["poses"]:
        matrices = np.array(pose["bones"]).reshape(-1, 4, 4).transpose(0, 2, 1)[order]
        now = {name: part.posed(matrices, pose["breath"], joints) for name, part in parts.items()}
        for name in COVERS:
            places, ways = (np.concatenate([now[other][k][fits] for other, fits in under[name]]) for k in (0, 1))
            corners, _, high, _ = through(now[name][0], parts[name].faces, places, ways)
            count, deep = len(np.unique(corners[high > SHOWN])), high.max(initial=0)
            if deep > seen[name].get(pose["clip"], (0, 0, 0))[0]:
                seen[name][pose["clip"]] = deep, pose["at"], count
    passed = True
    for name, clips in seen.items():
        worst = [f"{clip} at {at:.2f} s {deep * 1000:.1f} mm, {count} corners" for clip, (deep, at, count) in sorted(clips.items(), key=lambda it: -it[1][0]) if deep > SHOWN]
        covered_count = sum(fits.sum() for _, fits in under[name])
        if not covered_count or not data["poses"]:
            raise ValueError(f"Missing coverage or poses for {name}")
        passed = passed and not worst
        print(f"{name}: {covered_count} vertices covered,", ", ".join(worst) or "no penetration above threshold")
    return passed


if __name__ == "__main__":
    main(sys.argv[1])
