# Performance and game exports

## Measure before reducing

Reproduce a slow shot on the same device and viewport. Record camera, pose, clothing, quality, lighting, shadows and device pixel ratio. Separate loading, texture decode and shader warm-up from steady playback. Compare CPU costs for animation, skin corrections, cloth and submission with GPU timing. Read GPU queries asynchronously and discard disjoint results. If timing is unavailable say so. Compare median and 95th percentile frame times over repeated runs. Toggle one cost at a time.

- Stop work while paused unless the camera, lighting, pose or UI changes. Avoid rebuilding arrays and debug meshes per frame. Create topology and weight views on demand. Profile at a capped pixel ratio, for example 2, before reducing silhouette detail.
- Load the game variant first at gameplay distance and defer full detail to close inspection. Avoid repeated switches at the threshold. Discard stale asynchronous results and release unused geometry, materials and textures after checking shared ownership. Count the peak if both variants coexist.
- The sample uses separate skeletons. For a shared skeleton, verify names, parents, indices and inverse binds first. Rebind in bind space. Preserve animation phase, expressions and secondary motion through changes. Test rapid switching while walking.
- On tab hide, suspend animation and reset elapsed time on return to avoid a physics jump. Invalidate shadow maps when casters or lighting change. Camera-only changes can reuse fixed world-space shadows. Cache typed arrays, avoid per-vertex allocations and skip inactive debug buffers.
- Isolate scenery costs. Batch vegetation by material and motion. For dense grass, divide into spatial tiles, expand bounds by maximum wind travel, and only update the visible index list when tile visibility changes. For example, use 7 cm of padding if the farthest tip moves 6 cm. Keep one draw per material. Check fast camera turns for missing patches. Move all four corners of a looping petal together.
- Count the actual rendered passes, including shadows, depth, outlines and comparisons. Track weapon, attachments and environment separately from the base character.

## Simplify without breaking the mesh

Use `lighter/lighten.py` and `lighter/simplify.mjs` as a starting point. Include normals, bone weights, UVs scaled to surface units and corrective deltas in attribute-aware simplification. Protect UV seams even when allowing collapses across splits. Spend more geometry on hands, faces, metal rims, bending joints and the silhouette. Retain a map to the original vertices.

For lined garments, exclude the connecting hem and pair each exterior vertex with one interior partner using layer and thickness. Reject duplicates and missing matches. Simplify the outside once, copy the result to the inside with reversed winding and reconstruct the boundary wall and hem UVs. Check watertight seams and dark slits.

Check skin against cloth at vertices, edge midpoints and face centres in multiple poses. Repair tiny local failures only. The example caps lifts at 6 mm. If a larger offset seems necessary, refine the cloth and check weights. Refresh any corrective lookup built from rest positions after a lift.

Keep a full removable body. For a fixed outfit, intersect coverage over poses, erode the mask near openings, separate the hidden section and verify the matching border before omission. Confirm the complete body can still be restored for inspection.

## Count actual storage

Keep network size, decoded CPU data, visible textures and resident GPU allocations separate. Count each shared allocation once, including packed occlusion, roughness and metallic channels. Hidden meshes may remain resident. Preserve texture indices through repacking, even where equal entries occur.

- For RGBA8 estimate width × height × 4 bytes × 4/3 for a complete mip chain. The sample's six reduced WebP images occupy about 20 MiB when decoded to RGBA8 with mipmaps. Counting one byte per pixel would understate that cost by a factor of four.
- For KTX2, inspect the target device's transcode format. Sum the block-rounded byte counts at every mip, including tiny levels. Check fallbacks and colour transfer functions. Compression on disk alone cannot establish residency.
- Start with larger maps for face, skin and fabric and lower resolution for secondary relief. Inspect seams, normal direction, highlights and small details at distance and close up. When converting images with a geometry optimiser such as gltfpack, transplant only verified image payloads if vertex order matters. Verify all indices, attributes, morphs and external correction mappings afterwards.

## Check the budget

Set the limits in `scripts/viewer/budget.ts` to match the target game. The sample defaults are 36,000 triangles, 12 base draws and 24 MiB for textures. The panel counts the visible base meshes and estimates their texture bytes. Additional passes, inactive models, the browser and GPU overhead can all increase the actual cost. Check maximum image dimensions and per-mesh morph counts separately. Recheck the actual exports in the game at the target frame rate.
