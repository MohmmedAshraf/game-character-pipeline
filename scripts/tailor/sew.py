"""blender -b --factory-startup --python tailor/sew.py -- vest cape : cuts the garments, lets them settle and keeps the result in ../cloth_shape.py.

Order matters: a garment that lies on another one comes after it."""
import base64
import importlib
import sys
import zlib
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
sys.dont_write_bytecode = True
FILE = HERE.parent / "cloth_shape.py"


def pack(values, kind):
    return base64.b85encode(zlib.compress(np.ascontiguousarray(values, kind).tobytes(), 9)).decode()


known = {"PIECES": {}}
if FILE.exists():
    exec(FILE.read_text(), known)
for name in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    garment = importlib.import_module(name)
    scene = garment.scene()
    scene.hand_over(garment.near, garment.BODY)
    scene.fall()
    for piece, (points, quads) in garment.worn().items():
        known["PIECES"][piece] = pack(np.diff(np.round(points * 20000).astype(int), axis=0, prepend=0), "<i4"), pack(quads, "<i4")
lines = [f'    "{name}": ("{points}", "{quads}"),' for name, (points, quads) in known["PIECES"].items()]
FILE.write_text("\n".join(['"""The clothes as they came to rest, made by tailor/sew.py: corners and quads."""', "PIECES = {", *lines, "}", ""]))
