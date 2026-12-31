"""seam_jumps.py [model.glb] : colour and relief that jump across an edge of a mesh, the usual cause of hard lines in the skin."""
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from lighten import OUT, Glb

COLOR, RELIEF, SHOWN = 14, 25, 12


def picture(glb, name):
    image = next((one for one in glb.json["images"] if one["name"] == name), None)
    return None if image is None else np.array(Image.open(io.BytesIO(glb.view(image["bufferView"]))).convert("RGB")).astype(float)


def jumps(glb, mesh):
    one = mesh["primitives"][0]
    p, uv = glb.values(one["attributes"]["POSITION"]), glb.values(one["attributes"]["TEXCOORD_0"])
    faces = glb.values(one["indices"]).reshape(-1, 3)
    pictures = [picture(glb, mesh["name"]), picture(glb, f"{mesh['name']}_relief")]
    _, place = np.unique(np.round(p, 5), axis=0, return_inverse=True)
    place = place.ravel()
    a, b, c = (np.concatenate([faces[:, (k + i) % 3] for k in range(3)]) for i in range(3))
    edge = np.sort(np.stack([place[a], place[b]], 1), 1)
    order = np.lexsort(edge.T)
    pair = np.flatnonzero((edge[order][1:] == edge[order][:-1]).all(1))
    first, second = order[pair], order[pair + 1]

    def beside(image, k):
        middle = (uv[a[k]] + uv[b[k]]) / 2
        inward = uv[c[k]] - middle
        far = np.linalg.norm(inward, axis=1, keepdims=True) + 1e-9
        x, y = np.clip((middle + inward * np.minimum(0.3, 1 / len(image) / far)) * len(image), 0, len(image) - 1).astype(int).T
        return image[y, x]

    steps = [np.zeros(len(first)) if image is None else np.abs(beside(image, first) - beside(image, second)).max(1) for image in pictures]
    return np.column_stack([*steps, (p[a[first]] + p[b[first]]) * 500])


if __name__ == "__main__":
    glb = Glb(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "champion.glb")
    for mesh in glb.json["meshes"]:
        if picture(glb, mesh["name"]) is None:
            continue
        found = jumps(glb, mesh)
        print(f"{mesh['name']}: {(found[:, 0] > COLOR).sum()} colour and {(found[:, 1] > RELIEF).sum()} relief jumps on {len(found)} edges; colour, relief, x, y, z in mm")
        print(np.round(found[np.argsort(-found[:, :2].max(1))][:SHOWN]).astype(int))
