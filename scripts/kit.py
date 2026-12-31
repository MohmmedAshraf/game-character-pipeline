"""Shapes from numbers: solids, meshes, bone weights, and paint computed for every texel."""
import math
import bpy
import bmesh
import numpy as np


def rgb(code):
    return np.array([int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    if t.ndim == 1 and (np.ndim(a) == 2 or np.ndim(b) == 2 or np.shape(a) == (3,)):
        t = t[:, None]
    return a * (1 - t) + b * t


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


_rng = np.random.default_rng(7)
_table = _rng.random((64, 64, 64)).astype(np.float32)


def noise(p):
    p = np.asarray(p, np.float32)
    i = np.floor(p).astype(int)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _table[(i[..., 0] + dx) & 63, (i[..., 1] + dy) & 63, (i[..., 2] + dz) & 63]
    return out


def fbm(p, octaves=4):
    total, weight, size = 0, 0, 1.0
    for _ in range(octaves):
        total = total + noise(np.asarray(p) + 17.3 * size) * size
        weight += size
        p = np.asarray(p) * 2.03
        size *= 0.5
    return total / weight


def melt(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def carve(a, b, k):
    return -melt(-a, b, k)


def ball(p, c, r):
    return np.linalg.norm(p - np.asarray(c, np.float32), axis=-1) - r


def egg(p, c, r, axes=None):
    q = p - np.asarray(c, np.float32)
    if axes is not None:
        q = q @ np.asarray(axes, np.float32).T
    r = np.asarray(r, np.float32)
    k = np.linalg.norm(q / r, axis=-1)
    g = np.linalg.norm(q / (r * r), axis=-1)
    return np.where(k < 1e-3, -r.min(), k * (k - 1) / (g + 1e-9))


def rod(p, a, b, ra, rb):
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    d = b - a
    t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)


def frame(along, front):
    """Rows: side, along, front."""
    y = unit(along)
    z = unit(np.asarray(front, float) - y * np.dot(front, y))
    return np.array([np.cross(y, z), y, z], np.float32)


def curve(xs, ys, x):
    """Monotone-ish cubic through a table."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    m = np.gradient(ys, xs, axis=0)
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h
    if ys.ndim == 2:
        t, h = t[..., None], h[..., None]
    return (1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h * m[i + 1]


def spline(points, count):
    points = np.asarray(points, float)
    keys = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points[:, :3], axis=0), axis=1))])
    return curve(keys, points, np.linspace(0, keys[-1], count))


def gradient(solid, p, e=0.0008):
    g = np.stack([solid(p + np.eye(3, dtype=np.float32)[i] * e) - solid(p - np.eye(3, dtype=np.float32)[i] * e) for i in range(3)], -1)
    return g / (2 * e)


def surface(solid, low, high, cell):
    """Surface nets. Returns corners and quads, corners pulled on to the surface."""
    low, high = np.asarray(low, float), np.asarray(high, float)
    n = np.ceil((high - low) / cell).astype(int) + 1
    axes = [low[i] + np.arange(n[i]) * cell for i in range(3)]
    # Only blocks near the surface are worth a close look; the rest keep the sign of their middle.
    block = 6
    blocks = [np.arange(0, n[i], block) for i in range(3)]
    middles = [axes[i][np.minimum(blocks[i] + block // 2, n[i] - 1)] for i in range(3)]
    spots = np.stack(np.meshgrid(*middles, indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    rough = np.concatenate([solid(part) for part in np.array_split(spots, max(1, len(spots) // 60000))]).reshape([len(m) for m in middles])
    grid = np.repeat(np.repeat(np.repeat(rough, block, 0), block, 1), block, 2)[:n[0], :n[1], :n[2]].astype(np.float32).copy()
    near = np.argwhere(np.abs(rough) < block * cell * 1.9)
    offsets = np.stack(np.meshgrid(*[np.arange(block)] * 3, indexing="ij"), -1).reshape(-1, 3)
    cells = (near[:, None] * block + offsets[None]).reshape(-1, 3)
    cells = cells[(cells < n).all(1)]
    for part in np.array_split(cells, max(1, len(cells) // 60000)):
        grid[tuple(part.T)] = solid((part * cell + low).astype(np.float32))
    inside = grid < 0
    total, count = np.zeros((*(n - 1), 3), np.float32), np.zeros(n - 1, np.float32)
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cut = lambda c: grid[c[0]:n[0] - 1 + c[0], c[1]:n[1] - 1 + c[1], c[2]:n[2] - 1 + c[2]]
    for a in corners:
        for axis in range(3):
            if a[axis]:
                continue
            b = tuple(a[i] + (i == axis) for i in range(3))
            fa, fb = cut(a), cut(b)
            hit = (fa < 0) != (fb < 0)
            t = np.where(hit, fa / np.where(hit, fa - fb, 1), 0)
            for i in range(3):
                total[..., i] += hit * (a[i] + (t if i == axis else 0))
            count += hit
    used = count > 0
    index = np.full(n - 1, -1)
    index[used] = np.arange(used.sum())
    cells = np.argwhere(used)
    points = (cells + total[used] / count[used][:, None]) * cell + low
    quads = []
    for axis in range(3):
        u, v = [(1, 2), (2, 0), (0, 1)][axis]
        first = [slice(None)] * 3
        first[axis] = slice(0, -1)
        second = [slice(None)] * 3
        second[axis] = slice(1, None)
        cross = inside[tuple(first)] != inside[tuple(second)]
        e = np.argwhere(cross)
        e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < n[u] - 1) & (e[:, v] < n[v] - 1)]
        du, dv = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
        four = np.stack([index[tuple((e - a).T)] for a in (du + dv, dv, 0 * du, du)], 1)
        flip = ~inside[tuple(e.T)]
        four[flip] = four[flip][:, ::-1]
        quads.append(four)
    points = points.astype(np.float32)
    for _ in range(3):
        g = gradient(solid, points)
        size = np.maximum((g * g).sum(1, keepdims=True), 0.05)
        points -= np.clip(solid(points)[:, None] * g / size, -cell, cell)
    return points, np.concatenate(quads)


def mesh_object(name, points, faces, tags=0, edges=None, smooth_shade=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(map(float, p)) for p in points], [], [tuple(map(int, f)) for f in faces])
    mesh.update()
    layer = mesh.attributes.new("tag", "INT", "FACE")
    layer.data.foreach_set("value", np.broadcast_to(np.asarray(tags, np.int32), len(mesh.polygons)).copy())
    layer = mesh.attributes.new("edge", "INT", "FACE")
    layer.data.foreach_set("value", np.broadcast_to(np.asarray(0 if edges is None else edges, np.int32), len(mesh.polygons)).copy())
    mesh.polygons.foreach_set("use_smooth", np.full(len(mesh.polygons), smooth_shade))
    entry = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(entry)
    return entry


def corners_of(entry):
    out = np.empty(len(entry.data.vertices) * 3, np.float32)
    entry.data.vertices.foreach_get("co", out)
    return out.reshape(-1, 3)


def apply(entry, kind, **settings):
    modifier = entry.modifiers.new("m", kind)
    for key, value in settings.items():
        setattr(modifier, key, value)
    bpy.context.view_layer.objects.active = entry
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def triangles(entry):
    return sum(len(p.vertices) - 2 for p in entry.data.polygons)


def solid_object(name, solid, low, high, cell, budget, tag=0):
    points, quads = surface(solid, low, high, cell)
    entry = mesh_object(name, points, quads, tag)
    now = triangles(entry)
    if budget and now > budget:
        apply(entry, "DECIMATE", ratio=budget / now)
    set_normals(entry, solid)
    return entry


def set_normals(entry, solid):
    g = unit(gradient(solid, corners_of(entry), 0.0015))
    entry.data.normals_split_custom_set_from_vertices([tuple(v) for v in g])


class Hard:
    """Flat-faced things. Every corner is cut, and the cut is remembered so that it can be painted as a line of light."""

    def __init__(self):
        self.points, self.faces, self.tags = [], [], []

    def add(self, points, faces, tag):
        first = len(self.points)
        self.points += [tuple(map(float, p)) for p in points]
        self.faces += [[first + i for i in face] for face in faces]
        self.tags += [tag] * len(faces) if isinstance(tag, int) else list(tag)

    def loft(self, rings, tag, caps=(True, True), closed=True):
        sides = len(rings[0])
        points = [p for ring in rings for p in ring]
        faces, tags = [], []
        for r in range(len(rings) - 1):
            for s in range(sides if closed else sides - 1):
                t = (s + 1) % sides
                faces.append([r * sides + s, r * sides + t, (r + 1) * sides + t, (r + 1) * sides + s])
                tags.append(tag[r] if isinstance(tag, (list, tuple)) else tag)
        ends = tag if isinstance(tag, (list, tuple)) else [tag]
        if caps[0]:
            faces.append(list(range(sides))[::-1])
            tags.append(ends[0])
        if caps[1]:
            faces.append([(len(rings) - 1) * sides + s for s in range(sides)])
            tags.append(ends[-1])
        self.add(points, faces, tags)

    def build(self, name, cut=0.003, angle=25):
        entry = mesh_object(name, self.points, self.faces, self.tags, smooth_shade=False)
        bm = bmesh.new()
        bm.from_mesh(entry.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if cut:
            sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.is_convex and e.calc_face_angle(0) > math.radians(angle)]
            cut_faces = bmesh.ops.bevel(bm, geom=sharp, offset=cut, segments=1, affect="EDGES", profile=0.5, clamp_overlap=True)["faces"]
            layer = bm.faces.layers.int["edge"]
            for face in cut_faces:
                face[layer] = 1
        bm.to_mesh(entry.data)
        bm.free()
        return entry


def join(name, entries):
    bpy.ops.object.select_all(action="DESELECT")
    for entry in entries:
        entry.select_set(True)
    bpy.context.view_layer.objects.active = entries[0]
    if len(entries) > 1:
        bpy.ops.object.join()
    entries[0].name = name
    entries[0].data.name = name
    return entries[0]


def unwrap(entry, margin=0.004, angle=66, apart=None, cloth=None):
    """`apart` marks faces that lie over others and get their own place on the picture. `cloth` numbers the pattern pieces of sewn cloth, which are cut at their edges and unrolled; -1 for everything else."""
    bpy.ops.object.select_all(action="DESELECT")
    entry.select_set(True)
    bpy.context.view_layer.objects.active = entry
    entry.data.validate()
    layer = entry.data.uv_layers.get("paint") or entry.data.uv_layers.new(name="paint")
    entry.data.uv_layers.active = layer
    layer.active_render = True
    everything = np.ones(len(entry.data.polygons), bool)
    chosen_ones = [(everything, angle)] if apart is None else [(~apart, angle), (apart, 35)]
    if cloth is not None:
        chosen_ones = [(cloth < 0, angle), (cloth >= 0, None)]
        pieces = {}
        for polygon in entry.data.polygons:
            for key in polygon.edge_keys:
                pieces.setdefault(key, set()).add(int(cloth[polygon.index]))
        for edge in entry.data.edges:
            edge.use_seam = len(pieces.get(edge.key, ())) > 1
    for chosen, limit in chosen_ones:
        if not chosen.any():
            continue
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_mode(type="FACE")
        bpy.ops.mesh.select_all(action="DESELECT")
        bpy.ops.object.mode_set(mode="OBJECT")
        entry.data.polygons.foreach_set("select", chosen)
        bpy.ops.object.mode_set(mode="EDIT")
        if limit is None:
            bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", iterations=40, fill_holes=False, correct_aspect=False, margin=margin)
        else:
            bpy.ops.uv.smart_project(angle_limit=math.radians(limit), island_margin=margin, area_weight=0.0, correct_aspect=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True, shape_method="CONCAVE", merge_overlap=False)
    bpy.ops.object.mode_set(mode="OBJECT")


class Texels:
    """Where every texel of an object lies: its place, the way it faces, its tag."""

    def __init__(self, entry, size):
        mesh = entry.data
        mesh.calc_loop_triangles()
        n = len(mesh.loop_triangles)
        loops, verts, polys = np.empty(n * 3, int), np.empty(n * 3, int), np.empty(n, int)
        mesh.loop_triangles.foreach_get("loops", loops)
        mesh.loop_triangles.foreach_get("vertices", verts)
        mesh.loop_triangles.foreach_get("polygon_index", polys)
        uv = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers.active.data.foreach_get("uv", uv)
        normals = np.empty(len(mesh.loops) * 3, np.float32)
        mesh.corner_normals.foreach_get("vector", normals)
        uv, normals = uv.reshape(-1, 2)[loops].reshape(n, 3, 2) * size - 0.5, normals.reshape(-1, 3)[loops].reshape(n, 3, 3)
        place = corners_of(entry)[verts].reshape(n, 3, 3)
        tag, edge = np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.polygons), np.int32)
        mesh.attributes["tag"].data.foreach_get("value", tag)
        mesh.attributes["edge"].data.foreach_get("value", edge)
        self.size = size
        self.owner = np.full((size, size), -1, np.int32)
        spots = np.zeros((size, size, 3), np.float32)
        taken, shared = np.zeros((size, size), bool), 0
        for t in range(n):
            a, b, c = uv[t]
            lo = np.maximum(np.floor(uv[t].min(0)).astype(int), 0)
            hi = np.minimum(np.ceil(uv[t].max(0)).astype(int) + 1, size)
            det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(det) < 1e-9 or (hi <= lo).any():
                continue
            x = np.arange(lo[0], hi[0])[None, :]
            y = np.arange(lo[1], hi[1])[:, None]
            v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det
            w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
            u = 1 - v - w
            slack = -0.6 / max(math.sqrt(abs(det)), 1.0)
            hit = (u >= slack) & (v >= slack) & (w >= slack)
            box = (slice(lo[1], hi[1]), slice(lo[0], hi[0]))
            solid = (u > 0.02) & (v > 0.02) & (w > 0.02)
            shared += int((solid & taken[box]).sum())
            taken[box] |= solid
            hit = hit & (solid | ~taken[box])
            self.owner[box][hit] = t
            spots[box][hit] = np.stack([u, v, w], -1)[hit]
        self.used = self.owner >= 0
        self.height, self.metres = None, 1.0
        self.spots = spots
        if shared:
            print(f"OVERLAP {entry.name}: {shared} texels", flush=True)
        t, w = self.owner[self.used], spots[self.used][:, :, None]
        strand = np.zeros((len(mesh.vertices), 2), np.float32)
        if "strand" in mesh.attributes:
            flat = np.empty(len(mesh.vertices) * 2, np.float32)
            mesh.attributes["strand"].data.foreach_get("vector", flat)
            strand = flat.reshape(-1, 2)
        self.strand = (strand[verts].reshape(n, 3, 2)[t] * w).sum(1)
        self.source = None
        if "source" in mesh.uv_layers:
            flat = np.empty(len(mesh.loops) * 2, np.float32)
            mesh.uv_layers["source"].data.foreach_get("uv", flat)
            self.source = (flat.reshape(-1, 2)[loops].reshape(n, 3, 2)[t] * w).sum(1)
        self.at = (place[t] * w).sum(1)
        self.facing = unit((normals[t] * w).sum(1)).astype(np.float32)
        self.tag, self.edge = tag[polys[t]], edge[polys[t]]

    def relief(self, name):
        """The normal picture of `height`, both in metres; `metres` is what one texel covers."""
        tall = np.zeros((self.size, self.size), np.float32)
        tall[self.used] = self.height
        slope = np.zeros((*tall.shape, 2), np.float32)
        for axis in (0, 1):
            total, count = np.zeros_like(tall), np.zeros_like(tall)
            for shift in (1, -1):
                both = self.used & np.roll(self.used, -shift, axis)
                total += np.where(both, (np.roll(tall, -shift, axis) - tall) * shift, 0)
                count += both
            slope[..., 1 - axis] = total / np.maximum(count, 1) / self.metres
        facing = unit(np.column_stack([-slope[self.used], np.ones(self.used.sum())]))
        image = self.image(facing * 0.5 + 0.5, name)
        image.colorspace_settings.name = "Non-Color"
        return image

    def image(self, color, name, grow=10):
        canvas = np.zeros((self.size, self.size, 3), np.float32)
        canvas[self.used] = np.clip(color, 0, 1)
        full = self.used.copy()
        for _ in range(grow):
            total, count = np.zeros_like(canvas), np.zeros(full.shape, np.float32)
            for shift in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                near = np.roll(full, shift, (0, 1))
                total += np.roll(canvas, shift, (0, 1)) * near[..., None]
                count += near
            fresh = ~full & (count > 0)
            canvas[fresh] = total[fresh] / count[fresh][:, None]
            full |= fresh
        canvas[~full] = canvas[self.used].mean(0)
        image = bpy.data.images.new(name, self.size, self.size, alpha=False)
        image.colorspace_settings.name = "sRGB"
        image.pixels.foreach_set(np.concatenate([canvas, np.ones((self.size, self.size, 1), np.float32)], -1).ravel())
        image.update()
        image.pack()
        return image


def textured(entry, name, image, relief=None):
    if "source" in entry.data.uv_layers:
        entry.data.uv_layers.remove(entry.data.uv_layers["source"])
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    if relief is not None:
        bumps, turned = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap")
        bumps.image = relief
        links.new(bumps.outputs["Color"], turned.inputs["Color"])
        links.new(turned.outputs["Normal"], shader.inputs["Normal"])
    shader.inputs["Roughness"].default_value = 0.8
    shader.inputs["Metallic"].default_value = 0
    entry.data.materials.clear()
    entry.data.materials.append(material)
    return material


def split_off(entry, name, tags, layers):
    """Takes the faces with these tags into a mesh of their own that shares the picture and is drawn from its front only.

    `layers`: a number for each tag, kept on every corner: see torso.py and lighter/lighten.py."""
    other = entry.copy()
    other.data = entry.data.copy()
    other.name = other.data.name = name
    bpy.context.scene.collection.objects.link(other)
    for one, inside in ((entry, True), (other, False)):
        bm = bmesh.new()
        bm.from_mesh(one.data)
        layer = bm.faces.layers.int["tag"]
        bmesh.ops.delete(bm, geom=[face for face in bm.faces if (face[layer] in tags) == inside], context="FACES")
        bm.to_mesh(one.data)
        bm.free()
    mesh = other.data
    tag, start, corner = np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.loops), np.int32)
    mesh.attributes["tag"].data.foreach_get("value", tag)
    mesh.polygons.foreach_get("loop_total", start)
    mesh.loops.foreach_get("vertex_index", corner)
    layer = np.zeros(len(mesh.vertices), np.float32)
    np.maximum.at(layer, corner, np.repeat([layers.get(one, 0) for one in tag.tolist()], start))
    mesh.attributes.new("_layer", "FLOAT", "POINT").data.foreach_set("value", layer)
    material = entry.data.materials[0].copy()
    material.name = name
    material.use_backface_culling = True
    other.data.materials[0] = material
    return other


def metal_paint(texels, palette, light, seed=0.0, wear=1.0):
    """Painted metal: broad brush tones, fine scratches, and a line of light on every cut corner."""
    at = texels.at + seed
    base = palette[texels.tag]
    broad = fbm(at * np.array([9, 14, 9]), 3) - 0.5
    fine = fbm(at * 70, 3) - 0.5
    color = base * (1 + 0.42 * broad + 0.16 * fine)[:, None]
    lines = np.abs(noise(at @ np.array([[18, 160, 40], [150, 20, 30], [30, 40, 190]], np.float32)) - 0.5)
    where = smooth(0.55, 0.7, noise(at * 23 + 5))
    color = mix(color, light[texels.tag], (smooth(0.022, 0.0, lines) * where * 0.35 * wear))
    worn = smooth(0.30, 0.62, fbm(at * 30, 3))
    return mix(color, light[texels.tag], np.where(texels.edge > 0, 0.45 + 0.55 * worn, 0))


def set_strand(entry, values):
    layer = entry.data.attributes.new("strand", "FLOAT2", "POINT")
    layer.data.foreach_set("vector", np.asarray(values, np.float32).ravel())


def stroke(p, points, wide, count=40, soft=0.0006):
    """How much ink of a tapering line lies on each point. `wide`: half widths along the line."""
    path = spline(points, count)
    widths = curve(np.linspace(0, 1, len(wide)), wide, np.linspace(0, 1, count))
    best = np.full(len(p), 9.0, np.float32)
    near = np.flatnonzero(((p > path.min(0) - 0.03) & (p < path.max(0) + 0.03)).all(1))
    q = p[near]
    found = np.full(len(q), 9.0, np.float32)
    for i in range(count - 1):
        found = np.minimum(found, rod(q, path[i], path[i + 1], widths[i], widths[i + 1]))
    best[near] = found
    return smooth(soft, -soft, best)


def grid_object(name, net, across, down, tag, back_tag=None, thick=0.006, bump=None):
    """A sheet through a net of control points (rows down, columns across), with an inner side."""
    net = np.asarray(net, float)
    rows = np.stack([spline(row, across) for row in net])
    sheet = np.stack([spline(rows[:, i], down) for i in range(across)], 1)
    if bump is not None:
        sheet = bump(sheet)
    return sheet_object(name, sheet, tag, back_tag, thick)


def sheet_normals(sheet):
    du = np.gradient(sheet, axis=1)
    dv = np.gradient(sheet, axis=0)
    return unit(np.cross(du, dv))


def sheet_object(name, sheet, tag, back_tag=None, thick=0.006):
    down, across = sheet.shape[:2]
    n = sheet_normals(sheet)
    points = np.concatenate([(sheet + n * thick / 2).reshape(-1, 3), (sheet - n * thick / 2).reshape(-1, 3)])
    faces, tags = [], []
    half = down * across
    at = lambda r, c, side: r * across + c + side * half
    for r in range(down - 1):
        for c in range(across - 1):
            a, b, d, e = (r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)
            faces.append([at(*a, 0), at(*b, 0), at(*d, 0), at(*e, 0)])
            faces.append([at(*e, 1), at(*d, 1), at(*b, 1), at(*a, 1)])
            tags += [tag, tag if back_tag is None else back_tag]
    rim = [(0, c) for c in range(across)] + [(r, across - 1) for r in range(1, down)] + [(down - 1, c) for c in range(across - 2, -1, -1)] + [(r, 0) for r in range(down - 2, 0, -1)]
    for i in range(len(rim)):
        a, b = rim[i], rim[(i + 1) % len(rim)]
        faces.append([at(*a, 1), at(*b, 1), at(*b, 0), at(*a, 0)])
        tags.append(tag)
    entry = mesh_object(name, points, faces, tags)
    flat = np.linspace(0, 1, across)
    strand = np.stack(np.meshgrid(flat, np.linspace(0, 1, down)), -1).reshape(-1, 2)
    set_strand(entry, np.concatenate([strand, strand]))
    entry["sheet"] = half
    return entry


def fix_winding(entry):
    bm = bmesh.new()
    bm.from_mesh(entry.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(entry.data)
    bm.free()
