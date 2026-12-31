# Skeleton, weights and corrections

## Match the runtime

Match names, parent order, handedness, units, local axes and bind transforms to the engine. Place joints for the character's proportions and regenerate inverse binds. At bind pose check that skinning reproduces the rest mesh. Validate a known clip and the weapon socket in the game and viewer. Test palm placement, fingers, wrist roll, shoulder clearance and weapon swing. Preserve the source clip.

## Fit a muscular hero

1. Sample real clip frames by distance in joint-rotation space. Hold back a separate set for testing. A small first pass might use 44 diverse training frames and 14 held-out frames plus deliberately wide poses. Increase coverage where deformation fails. Include T-pose, rest, idle, overhead reach, crossed arms, squat, kick and sitting.
2. Make deformation targets. For an adult-sized character, try roughly 12 mm volumetric cells. Fix inner cells to bones and let the others deform as rigidly as possible. Add sliding skin and pose-driven muscle volume. Match cell size to the smallest feature being solved.
3. Distribute axial twist. Fit driven helpers at shoulders, elbows, hips and knees. Alternate fitting helper transforms and surface weights with local smoothing. Exclude implausible influences across close limbs and adjacent fingers.
4. For nonnegative weights sorted by size, subtract the fifth value from each of the first four, clamp and normalise. Handle ties or an empty result with a valid local fallback. For normalised unsigned 16-bit storage distribute rounding error so every sum is 65,535. Verify decoded joint indices and weights.
5. Fit remaining errors as a compact set of joint-driven corrective shapes. Convert residuals back to rest space. Apply expressions and corrective deltas before skinning. Reconstruct posed normals across welded positions while preserving intended hard edges and authored offsets. Match the game driver order.
6. Score held-out RMS and 98th percentile position error in millimetres and edge stretch by region. Inspect the worst cases. After a shape change, transfer weights by surface correspondence and regenerate expressions, corrections, riding cloth and all mappings that use vertex indices.

## Failures worth checking

| Symptom | First check |
| --- | --- |
| Ribs spread in T-pose | Reduce arm influence on ribs and broad back muscles. |
| Face or neck squeezed in idle | Anchor the face to the head except intentional facial motion. Blend the neck smoothly and remove chest influence from the jaw. |
| Dark armpits in motion | Compare rest normals with normals rebuilt after deformation. |
| Good clips, broken T-pose | Include synthetic stress poses in the fit. |
| Clean body, clipping vest | Transfer corrective moves as well as bone weights. |
| Limp on a symmetric rig | Compare source motion and sole geometry using [walk checks](walk.md). |

The bundled `scripts/rig.py` uses a simple nearest-bone approach. Its procedural clips cannot validate an engine retarget, hero corrective drivers or the game weapon socket.
