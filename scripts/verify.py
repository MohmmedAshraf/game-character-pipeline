"""Smoke-test the bundled example after the build and offline pose export."""
import base64
import json
from pathlib import Path

import numpy as np

from lighter.lighten import Glb, OUT
from tailor import through


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def model(filename, page):
    glb = Glb(OUT / filename)
    doc = glb.json
    check(base64.b64encode(glb.data) in page, f"Rebuild HTML for {filename}")
    check({m["name"] for m in doc["meshes"]} == {"skin", "vest", "cape"}, "Unexpected sample meshes")
    skin, = doc["skins"]
    names = [doc["nodes"][index]["name"] for index in skin["joints"]]
    triangles = 0
    for mesh in doc["meshes"]:
        part, = mesh["primitives"]
        attributes = part["attributes"]
        xyz, joints, weights = [glb.values(attributes[k]) for k in ("POSITION", "JOINTS_0", "WEIGHTS_0")]
        indices = glb.values(part["indices"])
        check(np.isfinite(xyz).all() and len(xyz), "Invalid positions")
        check(len(indices) % 3 == 0 and 0 <= indices.min() <= indices.max() < len(xyz), "Invalid faces")
        check(joints.shape == weights.shape == (len(xyz), 4), "Invalid skin attributes")
        check(0 <= joints.min() <= joints.max() < len(names), "Invalid joint index")
        check((weights >= 0).all() and np.allclose(weights.sum(axis=1), 1), "Invalid weights")
        triangles += len(indices) // 3
    print(filename, triangles, "triangles,", len(names), "joints")
    return triangles, names, glb.values(skin["inverseBindMatrices"])


def main():
    page = (OUT / "champion.html").read_bytes()
    licence = Path(__file__).resolve().parents[1] / "LICENSE"
    check(b"three.js authors" in page and licence.read_bytes().strip() in page, "Missing licence notice")
    full, bones, binds = model("champion.glb", page)
    light, other, inverse = model("champion-light.glb", page)
    check(light < full, "Expected fewer triangles in the lighter model")
    check(bones == other and np.allclose(binds, inverse), "Incompatible skeletons")
    file = OUT / "pictures" / "poses.json"
    data = json.loads(file.read_text())
    check(data["bones"] == bones and len(data["poses"]) == 19, "Unexpected sample pose set")
    for pose in data["poses"]:
        check(len(pose["bones"]) == len(bones) * 16 and np.isfinite(pose["bones"]).all(), "Invalid pose matrices")
    check(through.main(file), "Cloth penetration above the sample threshold")


if __name__ == "__main__":
    main()
