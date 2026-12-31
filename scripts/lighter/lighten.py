"""Makes the lighter character out of the finished one: fewer triangles on the same corners, smaller pictures."""
import io
import json
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = Path(__file__).parent
OUT = HERE.parent / "out"
TRIANGLES = {"skin": 5200, "vest": 3000, "cape": 1300}
SKIN, WORN, TIGHT = ("skin",), ("vest", "cape"), ("vest",)
SIZES = {"skin": 1024, "skin_relief": 512, "vest": 1024, "vest_relief": 512, "cape": 1024, "cape_relief": 512}
QUALITY = 90
FACING_WEIGHT, WEIGHTS_METRES, MOVES_METRES = 0.5, 0.05, 0.4
BONE_WAYS, MOVE_WAYS = 8, 12
PICTURE_WEIGHT, PROTECTED = 0.5, 2
LINED, INNER, THICK = "cape", 4, 0.003
NEAR, CLEAR, HIGHEST, LIFTS = 0.007, 0.0020, 0.006, 6
KINDS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path):
        data = path.read_bytes()
        size = struct.unpack("<I", data[12:16])[0]
        self.json, self.start, self.data = json.loads(data[20:20 + size]), 20 + size + 8, data

    def view(self, number):
        view = self.json["bufferViews"][number]
        first = self.start + view.get("byteOffset", 0)
        return self.data[first:first + view["byteLength"]]

    def values(self, number):
        entry = self.json["accessors"][number]
        wide = WIDE[entry["type"]]
        if "sparse" in entry:
            changed = entry["sparse"]
            assert "bufferView" not in entry
            out = np.zeros((entry["count"], wide), KINDS[entry["componentType"]])
            at = np.frombuffer(self.view(changed["indices"]["bufferView"]), KINDS[changed["indices"]["componentType"]], changed["count"], changed["indices"].get("byteOffset", 0))
            out[at] = np.frombuffer(self.view(changed["values"]["bufferView"]), KINDS[entry["componentType"]], changed["count"] * wide, changed["values"].get("byteOffset", 0)).reshape(-1, wide)
            return out
        assert "byteStride" not in self.json["bufferViews"][entry["bufferView"]]
        return np.frombuffer(self.view(entry["bufferView"]), KINDS[entry["componentType"]], entry["count"] * wide, entry.get("byteOffset", 0)).reshape(-1, wide)


def moves(glb, one):
    """Every way the corrective shapes move a corner."""
    return np.stack([glb.values(target["POSITION"]) for target in one["targets"]], 1).astype(float) if "targets" in one else None


def spread(ways, columns, seed):
    """Random directions: a few numbers that keep the distances of many."""
    return np.random.default_rng(seed).choice([-1.0, 1.0], (columns, ways)) / np.sqrt(ways)


def seams(glb, attributes):
    """Marks corners where the painted picture is cut, so that no triangle is ever pulled across a cut."""
    _, place = np.unique(np.round(glb.values(attributes["POSITION"]) * 20000).astype(int), axis=0, return_inverse=True)
    place, uv = place.ravel(), glb.values(attributes["TEXCOORD_0"])
    low, high = np.full((place.max() + 1, 2), 9.0), np.full((place.max() + 1, 2), -9.0)
    np.minimum.at(low, place, uv)
    np.maximum.at(high, place, uv)
    return ((high - low).max(1) > 1e-5)[place]


def pictured(glb, one):
    """The place on the picture, scaled to metres of cloth."""
    attributes, index = one["attributes"], glb.values(one["indices"]).reshape(-1, 3)
    p, uv = glb.values(attributes["POSITION"])[index], glb.values(attributes["TEXCOORD_0"])[index]
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum()
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    metres = np.sqrt(area / np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum())
    places = glb.values(attributes["POSITION"])
    return (glb.values(attributes["TEXCOORD_0"]) * metres * PICTURE_WEIGHT / float((places.max(0) - places.min(0)).max())).astype("<f4")


def described(glb, one, bones):
    """What the reduction must respect besides the shape: the way the skin faces, its weights and its moves."""
    attributes, moved = one["attributes"], moves(glb, one)
    places = glb.values(attributes["POSITION"])
    pull = np.zeros((len(places), bones))
    np.add.at(pull, (np.arange(len(places))[:, None], glb.values(attributes["JOINTS_0"]).astype(int)), glb.values(attributes["WEIGHTS_0"]))
    size = float((places.max(0) - places.min(0)).max())
    table = [glb.values(attributes["NORMAL"]) * FACING_WEIGHT * 0.1 / size, pull @ spread(BONE_WAYS, bones, 1) * WEIGHTS_METRES / size]
    if moved is not None:
        table.append(moved.reshape(len(places), -1) @ spread(MOVE_WAYS, moved.shape[1] * 3, 2) * MOVES_METRES / size)
    return np.concatenate(table, 1).astype("<f4")


def inner_corners(glb, attributes):
    return glb.values(attributes["_LAYER"]).ravel() > INNER - 0.5


def outer_faces(glb, one):
    """Keep the rim out of simplification so a hem cannot collapse onto the lining."""
    index = glb.values(one["indices"]).reshape(-1, 3)
    return index[~inner_corners(glb, one["attributes"])[index].any(1)]


def with_lining(glb, one, index):
    """Mirror the surviving faces on the lining, then close every boundary edge using the hem's own UVs."""
    attributes = one["attributes"]
    p = glb.values(attributes["POSITION"]).astype(float)
    inside = inner_corners(glb, attributes)
    source = glb.values(one["indices"]).reshape(-1, 3)
    lining = np.unique(source[inside[source].all(1)])
    hem = np.setdiff1d(np.flatnonzero(inside), lining)
    outer = index.reshape(-1, 3)
    used = np.unique(outer)
    # A fold can bring a different point closer than the matching point at the exact cloth thickness.
    pairs = cKDTree(p[used]).sparse_distance_matrix(cKDTree(p[lining]), THICK + 1e-5, output_type="ndarray")
    error = np.abs(pairs["v"] - THICK)
    best = np.full(len(used), np.inf)
    np.minimum.at(best, pairs["i"], error)
    chosen = pairs[error == best[pairs["i"]]]
    twin = np.full(len(p), -1)
    twin[used[chosen["i"]]] = lining[chosen["j"]]
    if best.max() > 1e-5 or len(np.unique(twin[used])) != len(used):
        raise ValueError("The lining no longer matches the outer cloth")
    edges = outer[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    _, first, count = np.unique(np.sort(edges, 1), axis=0, return_index=True, return_counts=True)
    border = edges[first[count == 1]]
    distance, ends = cKDTree(p[hem]).query(p[twin[border]])
    if distance.max() > 1e-6 or count.max() > 2:
        raise ValueError("The simplified cloth has a broken hem")
    a, b = border.T
    c, d = hem[ends].T
    return np.concatenate([outer, twin[outer[:, ::-1]], np.stack([b, a, c], 1), np.stack([b, c, d], 1)]).astype("<u4").ravel()


def fewer(glb, primitives, bones):
    with tempfile.TemporaryDirectory() as folder:
        folder, wide = Path(folder), {}
        for name in TRIANGLES:
            one = primitives[name]
            table = described(glb, one, bones)
            if name in WORN:
                table = np.concatenate([table, pictured(glb, one)], 1)
                (folder / f"{name}.seams").write_bytes((seams(glb, one["attributes"]) * PROTECTED).astype("u1").tobytes())
            wide[name] = table.shape[1]
            (folder / f"{name}.places").write_bytes(glb.values(one["attributes"]["POSITION"]).tobytes())
            (folder / f"{name}.faces").write_bytes((outer_faces(glb, one) if name == LINED else glb.values(one["indices"])).astype("<u4").tobytes())
            (folder / f"{name}.attributes").write_bytes(table.tobytes())
        (folder / "pieces.json").write_text(json.dumps({"pieces": [{"name": n, "triangles": t, "worn": n in WORN, "attributes": wide[n]} for n, t in TRIANGLES.items()]}))
        subprocess.run(["node", str(HERE / "simplify.mjs"), str(folder)], check=True)
        out = {name: np.frombuffer((folder / f"{name}.fewer").read_bytes(), "<u4") for name in TRIANGLES}
        return out | {LINED: with_lining(glb, primitives[LINED], out[LINED])}


def lifted(places, facing, index, body):
    """Fewer triangles cut corners: wherever the skin would stand through the cloth, that cloth is lifted until it lies above again."""
    places, start = places.astype(float).copy(), places.astype(float)
    _, spot = np.unique(np.round(places * 20000).astype(int), axis=0, return_inverse=True)
    spot, triangles = spot.ravel(), index.reshape(-1, 3)
    way = np.zeros((spot.max() + 1, 3))
    np.add.at(way, spot, facing)
    way = (way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9))[spot]
    skin, outward = body
    samples = cKDTree(skin)
    for _ in range(LIFTS):
        corner = places[triangles]
        across, along = corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]
        normal = np.cross(across, along)
        size = np.maximum((normal * normal).sum(1), 1e-18)
        normal /= np.sqrt(size)[:, None]
        reach = np.linalg.norm(corner - corner.mean(1, keepdims=True), axis=2).max(1) + NEAR
        need = np.zeros(spot.max() + 1)
        nearby = samples.query_ball_point(corner.mean(1), reach, p=np.inf)
        for t in np.flatnonzero(size > 1e-16):
            close = nearby[t]
            if not len(close):
                continue
            offset = skin[close] - corner[t, 0]
            above = offset @ normal[t]
            raw = np.cross(across[t], along[t]) / size[t]
            v, w = np.cross(offset, along[t]) @ raw, np.cross(across[t], offset) @ raw
            hit = (v > 0) & (w > 0) & (v + w < 1) & (np.abs(above) < NEAR) & (outward[close] @ normal[t] > 0.4) & (above > -CLEAR)
            if hit.any():
                np.maximum.at(need, spot[triangles[t]], above[hit].max() + CLEAR)
        if not need.any():
            break
        places += way * need[spot][:, None]
        moved = places - start
        places = start + moved * np.minimum(1, HIGHEST / np.maximum(np.linalg.norm(moved, axis=1), 1e-9))[:, None]
    return places.astype("<f4")


def skin_samples(glb, primitives, faces):
    """Corners, side middles and centres of the lighter skin, each with the way it faces."""
    places, ways = [], []
    for name in SKIN:
        one = primitives[name]["attributes"]
        p, n, t = glb.values(one["POSITION"]).astype(float), glb.values(one["NORMAL"]).astype(float), faces[name].reshape(-1, 3)
        for share in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1 / 3, 1 / 3, 1 / 3)):
            places.append(np.einsum("i,tik->tk", share, p[t]))
            ways.append(np.einsum("i,tik->tk", share, n[t]))
    places, first = np.unique(np.round(np.concatenate(places), 6), axis=0, return_index=True)
    return places, np.concatenate(ways)[first]


def smaller(data, name):
    picture = Image.open(io.BytesIO(data)).convert("RGB")
    size = SIZES[name]
    if picture.width != size:
        picture = picture.resize((size, size), Image.Resampling.BOX)
    if name.endswith("_relief"):
        way = np.asarray(picture, np.float32) / 127.5 - 1
        way /= np.maximum(np.linalg.norm(way, axis=2, keepdims=True), 1e-6)
        picture = Image.fromarray(np.uint8(np.round((way + 1) * 127.5)))
    out = io.BytesIO()
    picture.save(out, "WEBP", quality=QUALITY, method=6)
    return out.getvalue()


def lighten():
    glb = Glb(OUT / "champion.glb")
    source = glb.json
    names = list(TRIANGLES)
    primitives = {m["name"]: m["primitives"][0] for m in source["meshes"]}
    skin = source["skins"][0]
    faces = fewer(glb, primitives, len(skin["joints"]))
    data, views, accessors = bytearray(), [], []

    def store(raw, **more):
        data.extend(b"\0" * (-len(data) % 4))
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(raw), **more})
        data.extend(raw)
        return len(views) - 1

    def value(number, chosen=None, made=None):
        entry = {k: source["accessors"][number][k] for k in ("componentType", "type", "normalized") if k in source["accessors"][number]}
        values = glb.values(number)
        values = values if chosen is None else values[chosen]
        values = values if made is None else made
        if "min" in source["accessors"][number]:
            entry |= {"min": values.min(0).tolist(), "max": values.max(0).tolist()}
        accessors.append({"bufferView": store(values.tobytes()), "count": len(values), **entry})
        return len(accessors) - 1

    meshes, held = [], {}
    body = skin_samples(glb, primitives, faces)
    for name in names:
        one = primitives[name]
        index = faces[name]
        chosen, index = np.unique(index, return_inverse=True)
        held[name] = len(index) // 3
        made = {"attributes": {k: value(v, chosen, lifted(glb.values(v)[chosen], glb.values(one["attributes"]["NORMAL"])[chosen], index, body) if k == "POSITION" and name in TIGHT else None) for k, v in one["attributes"].items()}, "material": one["material"]}
        if "targets" in one:
            made["targets"] = [{k: value(v, chosen) for k, v in t.items()} for t in one["targets"]]
        accessors.append({"bufferView": store(index.astype("<u2").tobytes()), "count": len(index), "componentType": 5123, "type": "SCALAR"})
        made["indices"] = len(accessors) - 1
        whole = next(m for m in source["meshes"] if m["name"] == name)
        meshes.append({**whole, "primitives": [made]})
        print(name, len(chosen), "corners", len(index) // 3, "triangles")

    images = []
    kept = [i for i, image in enumerate(source["images"]) if image["name"] in SIZES]
    for i in kept:
        image = source["images"][i]
        images.append({"name": image["name"], "mimeType": "image/webp", "bufferView": store(smaller(glb.view(image["bufferView"]), image["name"]))})
    stays = [i for i, t in enumerate(source["textures"]) if t["extensions"]["EXT_texture_webp"]["source"] in kept]
    number, textures = {old: new for new, old in enumerate(stays)}, [source["textures"][i] for i in stays]
    textures = [{**t, "extensions": {"EXT_texture_webp": {"source": kept.index(t["extensions"]["EXT_texture_webp"]["source"])}}} for t in textures]
    materials = []
    for mesh in meshes:
        own = json.loads(json.dumps(source["materials"][mesh["primitives"][0]["material"]]))
        for slot in (own["pbrMetallicRoughness"].get("baseColorTexture"), own.get("normalTexture")):
            if slot:
                slot["index"] = number[slot["index"]]
        mesh["primitives"][0]["material"] = len(materials)
        materials.append(own)

    dropped = {i for i, n in enumerate(source["nodes"]) if "mesh" in n and source["meshes"][n["mesh"]]["name"] not in names}
    stays = [i for i in range(len(source["nodes"])) if i not in dropped]
    place = {old: new for new, old in enumerate(stays)}
    nodes = []
    for i in stays:
        node = dict(source["nodes"][i])
        if "children" in node:
            node["children"] = [place[c] for c in node["children"] if c in place]
        if "mesh" in node:
            node["mesh"] = names.index(source["meshes"][node["mesh"]]["name"])
        nodes.append(node)
    result = {
        "asset": source["asset"], "extensionsUsed": source["extensionsUsed"], "extensionsRequired": source["extensionsRequired"], "scene": 0,
        "scenes": [{**source["scenes"][0], "nodes": [place[n] for n in source["scenes"][0]["nodes"]]}], "nodes": nodes, "materials": materials, "meshes": meshes, "textures": textures, "images": images,
        "samplers": source["samplers"], "skins": [{**skin, "joints": [place[j] for j in skin["joints"]], "inverseBindMatrices": value(skin["inverseBindMatrices"])}],
        "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(data)}],
    }
    text = json.dumps(result, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    data.extend(b"\0" * (-len(data) % 4))
    body = struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(data), 0x004E4942) + data
    (OUT / "champion-light.glb").write_bytes(b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body)
    for state, away in (("dressed", ()), ("undressed", WORN)):
        pictures = sum(SIZES[k] ** 2 for k in SIZES if k.removesuffix("_relief") not in away)
        print(state, sum(t for n, t in held.items() if n not in away), "triangles,", round(pictures * 4 * (4 / 3) / 2 ** 20, 1), "MiB estimated RGBA8 with mipmaps")
    print("file", round((12 + len(body)) / 1e6, 2), "MB")


if __name__ == "__main__":
    lighten()
