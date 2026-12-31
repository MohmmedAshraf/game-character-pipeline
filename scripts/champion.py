"""blender -b --factory-startup --python champion.py : puts the character together, parts, bones, paint and file."""
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
import dressing
import figure
import kit
import rig
import torso

STARTED = time.time()


def finish(entry, paint, size, unwrap=kit.unwrap):
    """One mesh with one painted picture and its relief."""
    if unwrap:
        unwrap(entry)
    name = entry.name
    texels = kit.Texels(entry, size)
    picture = texels.image(paint(texels), name)
    kit.textured(entry, name, picture, texels.relief(f"{name}_relief"))
    print(f"[{time.time() - STARTED:5.1f}s] {name}: {kit.triangles(entry)} triangles", flush=True)
    return entry


skin, vest, cape = figure.build(), dressing.vest(), dressing.cape()
torso.save([skin, vest])
parts = [finish(skin, figure.paint, 1024), finish(vest, dressing.paint_vest, 1024, dressing.unwrap_vest), finish(cape, dressing.paint_cape, 1024, None)]
cape.data.materials[0].use_backface_culling = True
for part in (skin, vest):
    dressing.ride_moves(part)
skeleton = rig.armature()
for part in parts:
    part.name = f"part_{part.name}"
    part.modifiers.new("Armature", "ARMATURE").object = skeleton
    part.parent = skeleton
(HERE / "out").mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(HERE / "out" / "champion.glb"), export_yup=False, export_image_format="WEBP", export_image_quality=88, export_morph_normal=False, export_attributes=True, export_animations=False, export_def_bones=False, export_all_influences=False)
