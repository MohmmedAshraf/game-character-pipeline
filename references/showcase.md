# Technical views and video

## Preserve what each view means

**Topology.** Recover polygon edges from the editable mesh before export. For each triangle, test its three pairs of source polygon corners. Neighbours, including the closing pair, are visible. Store the remaining edges in a three-bit hidden-edge mask. For a polygon with n sides expect 2(n−3) hidden edge occurrences. Assert that each exported triangle's ordered corner positions match in a common space, or use an explicit remap. Stop if the mapping fails. Regenerate after reordering or simplification.

**Wireframe.** Draw all triangle edges only in the separate triangle view. For either view, use barycentric coordinates with derivative filtering for stable lines. Carry morphs, skinning and runtime corrections through the overlay. When enabling it mid-pose, use the original indexed positions, normals and mapping to build the expanded triangles, then apply the current pose once. The bundled `viewer/wireframe.ts` guesses paired triangles and cannot certify source quads. Its shaders follow the sample's breath morph. Add any project-specific deformation drivers to diagnostic shaders too.

**Weights.** Resolve joint names on the active skin. For an overview, blend influence colours. For a single joint, sum every matching slot in every paired joint and weight attribute set present. The sample uses four slots in `JOINTS_0` and `WEIGHTS_0`. Include further sets such as `JOINTS_1` and `WEIGHTS_1` when present on the source, then verify the final four-influence export separately. Interpolate the scalar before applying the cold-to-hot ramp in the fragment shader. Verify a nonzero range in motion. Select informative joints on the actual rig, such as an upper arm, thigh and calf. Hide clothing, accessories and hair for body diagnostics and restore covered skin.

## Preview an existing Blender character

Use a copy of the scene. Keep the armature and the original body visible and isolate the clothing in a collection. Disable topology-changing modifiers for the source-edge view while preserving the armature and corrective shapes. Inspect a bent joint before recording. A subdivided or triangulated duplicate can show a different edge layout.

For a quick review, frame the body once and capture the same animation range in solid view with the body's mesh edges visible, then in Weight Paint mode with one deform group selected. Keep the rig driving the mesh but hide its visual controls. Compare the same limb at the same frame in both passes. Use viewport animation captures for this check. A camera render needs its own rendered edge and colour passes because viewport overlays do not travel with the mesh.

## Plan and preview

Keep a list of requested views, exclusions and their frame ranges. Check it again after edits. Use the same pose and lens on both sides of comparisons, offset the floor with each camera and soften shadows at the join. Keep the contact shadow grounded. In a clean export keep controls, progress and chapter labels outside the captured canvas.

For example, a short breakdown might use a plain grid with no text and omit the triangle stage. These labels are production notes. Adjust them to the requested shots.

| Start at 60 fps | Time in seconds | Picture |
| --- | ---: | --- |
| 0 | 0.00 | Base walk in shorts, hair visible |
| 162 | 2.70 | Body source topology |
| 324 | 5.40 | Blended weights, then shoulder, thigh and calf |
| 621 | 10.35 | Base walk beside body topology |
| 729 | 12.15 | Cape and sash movement |
| 864 | 14.40 | Fully dressed champion |
| 972 exclusive | 16.20 | End |

Use one deterministic `draw(frame)` for scrubbing, looping and encoding. Preview visibly with pause, seek, slow playback and frame stepping. Warm shaders and run cloth before frame zero. Cache spring rotations by output frame so seeking reproduces the same pose. The example fits 18 strides of 54 frames. For a 62-tick source walk, advance 62/54 ticks per output frame. Recompute grid travel from the stride and adjust line spacing for an integer number of cells per loop. Keep preview-only diagnostic modes out of the export.

## Verify the file

The example targets silent H.264 at 1920×1080 and 60 fps. When using WebCodecs, timestamp from frame index, request keyframes, bound the queue and flush before finalising the container. Decode the new file. Verify duration, frame count and monotonic presentation times. Check blank or repeated frames, both sides of each cut, planted feet, cloth at speed, final coverage and the replay transition. Confirm that controls and overlays stayed out. The bundled mannequin viewer has no video exporter.
