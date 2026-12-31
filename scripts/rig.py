"""The sample skeleton. Names follow the usual game mannequin, so clips can be retargeted; places and proportions are the sample's own.
Space: +y up, +z forward, +x to the character's left, metres. Every bone is unturned at rest."""
import bpy
import numpy as np
from mathutils import Matrix, Vector

MIDDLE = {"root": ((0, 0, 0), None), "pelvis": ((0, 0.96, 0), "root"), "spine_01": ((0, 1.03, 0), "pelvis"), "spine_02": ((0, 1.11, 0), "spine_01"), "spine_03": ((0, 1.19, 0), "spine_02"), "spine_04": ((0, 1.28, 0), "spine_03"), "spine_05": ((0, 1.36, -0.005), "spine_04"), "neck_01": ((0, 1.475, -0.015), "spine_05"), "neck_02": ((0, 1.53, -0.008), "neck_01"), "head": ((0, 1.585, 0.0), "neck_02")}
LEFT = {"clavicle": ((0.030, 1.425, 0.0), "spine_05"), "upperarm": ((0.172, 1.412, -0.010), "clavicle"), "lowerarm": ((0.370, 1.230, -0.010), "upperarm"), "hand": ((0.550, 1.055, 0.008), "lowerarm"), "thigh": ((0.092, 0.930, 0.0), "pelvis"), "calf": ((0.110, 0.500, 0.0), "thigh"), "foot": ((0.115, 0.085, -0.015), "calf"), "ball": ((0.122, 0.030, 0.085), "foot")}
CHILD = {"pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "spine_04", "spine_04": "spine_05", "spine_05": "neck_01", "neck_01": "neck_02", "neck_02": "head"}
REACH = {"pelvis": 0.12, "spine": 0.115, "clavicle": 0.050, "neck": 0.052, "head": 0.085, "upperarm": 0.052, "lowerarm": 0.044, "hand": 0.030, "thigh": 0.088, "calf": 0.060, "foot": 0.045, "ball": 0.036}
TIPS = {"head": (0, 0.16, 0), "hand": (0.075, -0.080, 0.010), "ball": (0.004, 0, 0.055)}

J, PARENT = {}, {}
for name, (at, parent) in MIDDLE.items():
    J[name], PARENT[name] = np.array(at, float), parent
for s, side in (("l", 1), ("r", -1)):
    for name, (at, parent) in LEFT.items():
        J[f"{name}_{s}"], PARENT[f"{name}_{s}"] = np.array(at) * [side, 1, 1], parent if parent in MIDDLE else f"{parent}_{s}"
    CHILD |= {f"{a}_{s}": f"{b}_{s}" for a, b in (("clavicle", "upperarm"), ("upperarm", "lowerarm"), ("lowerarm", "hand"), ("thigh", "calf"), ("calf", "foot"), ("foot", "ball"))}
SWING = {}


def swing(kind, chain, points, parent):
    """A chain of extra bones for cloth or hair: the game carries them with their parent, the viewer lets them swing."""
    names = [f"swing_{kind}_{chain}_{i}" for i in range(len(points) - 1)]
    for i, name in enumerate(names):
        SWING[name] = (np.asarray(points[i], float), np.asarray(points[i + 1], float), names[i - 1] if i else parent)
    return names


def segment(name):
    if name in CHILD:
        return J[name], J[CHILD[name]]
    return J[name], J[name] + np.array(TIPS[name.split("_")[0]]) * [-1 if name.endswith("_r") else 1, 1, 1]


def four_bones(table):
    """The four strongest bones. The fifth's weight is taken off all of them, so no bone lets go of its skin with a jump."""
    fifth = np.sort(table, axis=1)[:, -5][:, None]
    table = np.maximum(table - np.maximum(fifth, 0.004), 0)
    return table / table.sum(1, keepdims=True)


def weights(p, bones, soft=0.018):
    """Bone weights as a function of the place on the body. Good enough for a mannequin; references/rig.md has the way for a real one."""
    far = []
    for name in bones:
        a, b = segment(name)
        d = b - a
        t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
        far.append(np.linalg.norm(p - a - t[:, None] * d, axis=1) - next(r for key, r in REACH.items() if name.startswith(key)))
    far = np.stack(far, 1)
    return four_bones(np.exp(-(far - far.min(1, keepdims=True)) / soft))


def armature():
    data = bpy.data.armatures.new("Armature")
    entry = bpy.data.objects.new("Armature", data)
    bpy.context.collection.objects.link(entry)
    bpy.context.view_layer.objects.active = entry
    bpy.ops.object.mode_set(mode="EDIT")
    for name, parent in PARENT.items():
        made = data.edit_bones.new(name)
        made.head, made.tail = (0, 0, 0), (0, 0.05, 0)
        made.matrix = Matrix.Translation(Vector(J[name]))
        made.parent = data.edit_bones[parent] if parent else None
        made.use_deform = name != "root"
    for name, (start, end, parent) in SWING.items():
        made = data.edit_bones.new(name)
        made.head, made.tail = Vector(start), Vector(end)
        made.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return entry


def bind(entry, table, bones):
    for i, name in enumerate(bones):
        group = entry.vertex_groups.get(name) or entry.vertex_groups.new(name=name)
        for v in np.flatnonzero(table[:, i] > 0):
            group.add([int(v)], float(table[v, i]), "REPLACE")
