"""Lets cut cloth settle on the body with Blender's own cloth solver. Reads <name>_cut.npz, writes <name>_worn.npz."""
import sys
import time

import bpy
import numpy as np

RATE, QUALITY, BODY_GAP, WALL_GAP, CLOTH_GAP, PULLED = 60, 12, 0.002, 0.005, 0.0015, 0.5


def mesh_of(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    mesh.update()
    entry = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(entry)
    return entry


def shape(entry, name, points):
    key = entry.shape_key_add(name=name, from_mix=False)
    key.data.foreach_set("co", np.asarray(points, np.float32).ravel())
    return key


def solid(entry, gap):
    entry.modifiers.new("Collision", "COLLISION")
    entry.collision.thickness_outer = gap
    entry.collision.thickness_inner = 0.02
    entry.collision.cloth_friction = 12
    entry.collision.damping = 0.6


def fabric(entry, frames):
    modifier = entry.modifiers.new("Cloth", "CLOTH")
    wool, touch = modifier.settings, modifier.collision_settings
    wool.quality, wool.mass, wool.air_damping = QUALITY, 0.25, 3
    wool.tension_stiffness = wool.compression_stiffness = 25
    wool.shear_stiffness, wool.bending_stiffness = 10, 0.4
    wool.tension_damping = wool.compression_damping = wool.shear_damping = 15
    wool.bending_damping = 1
    wool.vertex_group_mass, wool.pin_stiffness = "held", 1
    wool.rest_shape_key = entry.data.shape_keys.key_blocks["rest"]
    touch.collision_quality, touch.distance_min = 4, 0.001
    touch.use_self_collision, touch.self_distance_min = True, CLOTH_GAP
    modifier.point_cache.frame_start, modifier.point_cache.frame_end = 1, frames


def drape(cut, worn):
    given = dict(np.load(cut))
    began, scene = time.time(), bpy.context.scene
    scene.render.fps, scene.gravity = RATE, (0, -9.81, 0)
    frames = int(float(given["seconds"]) * RATE)
    solid(mesh_of("body", given["body"], given["body_faces"]), BODY_GAP)
    for name in given:
        if name.startswith("wall_") and not name.endswith("_faces"):
            solid(mesh_of(name, given[name], given[f"{name}_faces"]), WALL_GAP)
    cloth = mesh_of("falling", given["start"], given["faces"])
    shape(cloth, "Basis", given["start"])
    shape(cloth, "rest", given["rest"])
    goal = shape(cloth, "goal", given["goal"])
    cloth.vertex_groups.new(name="held").add(np.flatnonzero(given["held"]).tolist(), 1, "REPLACE")
    for frame, value in ((1, 0), (max(2, int(frames * PULLED)), 1)):
        goal.value = value
        goal.keyframe_insert("value", frame=frame)
    scene.frame_start, scene.frame_end = 1, frames
    fabric(cloth, frames)
    now = np.empty(len(given["start"]) * 3, np.float32)
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
        settled = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        before = now.copy()
        settled.vertices.foreach_get("co", now)
        if not np.isfinite(now).all():
            raise SystemExit(f"{cut}: the cloth flew apart in frame {frame}")
    speed = np.percentile(np.linalg.norm((now - before).reshape(-1, 3), axis=1), 95) * RATE * 1000
    print(f"settled in {frames} frames, still moving {speed:.0f} mm/s, {time.time() - began:.0f} s of work", flush=True)
    np.savez(worn, worn=now.reshape(-1, 3).astype(float))


if __name__ == "__main__":
    drape(*sys.argv[sys.argv.index("--") + 1:])
