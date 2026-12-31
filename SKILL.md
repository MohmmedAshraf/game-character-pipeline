---
name: game-character-pipeline
description: Build or improve rigged 3D game characters in code using Blender, glTF and Three.js. Use for character modeling from concept art, clothing and rig fixes, walk cycles, asset optimization or technical breakdowns of a skinned character.
---

# Game Character Pipeline

Work on the character and deliverable the user asked for. For an existing build, trace the affected part from editable source through generated data to the game or viewer. Preserve the approved body, likeness, rig and motion unless the requested change requires editing them. Work from a recoverable copy when rebuilding generated assets.

## Choose a starting point

Read only the guides relevant to the task. For a new character, establish the silhouette and bind pose first, then test the rig before fitting garments. For a repair, reproduce the failure at a specific pose and camera angle before changing geometry.

| Task | What to check first | Guide |
| --- | --- | --- |
| Shape, proportions or edge flow | Match concept and camera. Keep drawn and bind coordinates separate. Check source polygons before triangulation, UV splits or mirroring. | [Body and topology](references/body.md) |
| Pinching, twisting or collapsing joints | Compare bind transforms, joint influences and corrective shapes in both rest and stress poses. Check the weapon socket through the full swing. | [Rig and weights](references/rig.md) |
| Face, hair, paint or stylised rendering | Isolate paint, surface relief, shadows, normals and geometry. Check the result in neutral light and at gameplay distance. | [Surface and face](references/paint.md) |
| Floating hardware, cloth gaps or clipping | Measure separation as well as penetration. Fit fasteners to the supporting layer. Carry both skin weights and corrective motion into fitted cloth. | [Cloth and attachments](references/cloth.md) |
| Limp, slide or foot contact | Compare the source clip, retargeted joints, bare soles and boots half a stride apart. Account for root or floor travel. | [Walk diagnosis](references/walk.md) |
| Slow viewer or oversized export | Separate frame time, base draws, transfer size and decoded texture memory. Compare at the same pose and screen size. | [Performance and lighter assets](references/lighter.md) |
| Inspect topology, weights or cloth in a video | Separate authored polygon edges from the triangle wireframe. Match the diagnostic view to the deformed surface. Inventory the requested shots before encoding. | [Inspection and showcase](references/showcase.md) |
| Verify a change or package a result | Reproduce the worst frame on each affected variant. State any checks the available assets or runtime cannot support. | [Verification](references/checking.md) |

## Preserve the character across stages

- Use concept views for shape, garment studies for overlap, topology studies for edge flow and gameplay images for lighting and distance. Measure silhouettes and girths from matched views. Identify any details inferred from missing views.
- Keep the complete body under removable parts. Only omit covered faces from a fixed outfit after checking all openings in extreme poses. Keep the omitted section recoverable.
- If the body, pattern or order of layers changes, resew affected layers from the inside out. Refresh dependent coverage, weights, corrective transfers, collision envelopes, simpler meshes and edge mappings. Verify vertex correspondence before reusing a bake.
- Compare before and after at the same angle, lighting and animation time. When live progress is requested, keep a stable preview available and refresh it after visible changes. Follow the project's browser and export preferences.
- Check the actual target runtime before calling an asset game-ready. Account for external clips, corrective drivers, cloth, collision data, sockets and materials. Identify what travels inside the exported file and what the runtime must supply.

## Bundled example

The optional [local build](README.md#build-the-example) generates a mannequin with a vest and cape, two skinned GLBs and a standalone HTML viewer. The viewer supplies procedural motion. The GLBs contain no animation clips. The sample uses a simple rig and approximate topology preview. The advanced fitting, walk repair and video guides describe techniques to implement in a character project.

Reading the guides needs no software setup. Running the example uses Blender, Python with NumPy, SciPy and Pillow, and Node.js with npm, Three.js, meshoptimizer, TypeScript and Vite. The [tool inventory](README.md#tools) separates optional capture and simulation tools. No hosted service or API key is required.

When adapting the sample, work in a project copy and keep its conventions consistent. Coordinates are metres with +Y up, +Z forward and +X toward the character's left. After changing a pattern or the body, explicitly [regenerate the cloth bake](README.md#rebuild-clothing). The normal build reuses an existing bake.

Use original or authorised inputs. For a fully code-built asset, use generated proxies to measure proportions. Confirm permission for any new third-party uploads or paid processing. Check redistribution rights for every clip, model and texture embedded in a shared file.
