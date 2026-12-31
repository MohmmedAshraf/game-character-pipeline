# Clothing, hardware and cloth motion

Work from the approved body outward. Compare the dressed waist and shoulders to bare views at the same angle. Measure both the deepest penetration and the widest unintended air gap. A gap at a fastening can be visible even when the penetration report is clean.

## Cut fitted garments

1. Trace the pattern from the concept onto the body's quads. Smooth the cut edge along itself to remove steps. Pull the surface taut enough to bridge hollows at the sternum and spine. Retain the character's silhouette.
2. Start near 3–4 mm clearance at this scale and add the next layer's thickness only where they overlap. Measure again after settling and folds. For light fabric, test a small amount of ease, about 2% in the original fitting recipe.
3. Model the important folds. A gradual rise and sharper fall along a curve, around 3–8 mm high here, gives an asymmetric fold. Reuse the same curves for painted creases, crest light and relief. Let simulation supply smaller wrinkles.
4. Transfer weights **and** rest-space corrective moves from the underlying skin surface. Excess smoothing separates the two at moving joints. Inspect necklines, sleeves, armpits and waist through breathing and extreme poses.
5. Keep all underlying skin in the editable asset. Only after proving coverage across poses may a fixed game outfit omit a separate covered section. See [lighter builds](lighter.md).

## Cut and settle loose cloth

- Give a cape more width than the attachment seam. Move the held seam to the shoulder as the pattern drops. Fit a one-sided cape with the carrying arm lowered, then undo that pose into bind space. Check the train length, shoulder line and layer order after conversion.
- Set gravity explicitly. The example is Y-up, so Blender needs gravity along −Y. Cap collision proxies at openings, especially necks and wrists. Keep worn garments as separate obstacles. For a close vest solve, exclude trapping arm geometry if needed and recheck against the full arms afterwards.
- Weld nearly coincident corners. Remove slivers and use the same diagonal in start and rest triangles. Use damping and a still phase. Inspect intermediate frames of one coarse piece before a dense run. Require finite coordinates, stable vertex count and order, valid faces and intact pins before accepting the bake.
- Push trouser cuffs up during settling to gather the knees. Blend the inseam across both legs and taper the cuffs toward the calves. Fit the upper edge under the waist wrap.
- Unwrap from the flat sewing pattern to avoid overlapping folded projections. Keep distinct front-facing outer and inner surfaces joined by a hem. For example, a 3 mm cape, 5 mm tails and 7 mm collar need different pairing distances. One convention is to use tier IDs 1 and 2 and add 4 for their linings. The sample cape uses 0 and 4. Read the actual tags before processing.

## Attachments that stay seated

**Cape clasp.** Check the supporting fabric from the side and below. Align the ring and strip in the same tilted plane. Fold over the lip, turn the edges, double back and project the return onto the fitted vest. For example, the last three rows might sit +4, −1 and −5 mm relative to a vest. The negative distances tuck the hidden return into the garment. Check that the outside stays clear of exposed skin.

Use a shared pin mask near the clasp. For pin strength p, blend ordinary cloth weights by 1−p and give p to the same anchor used by the clasp, fold, collar and upper tiers. Choose the upper chest joint on the active skeleton. Scale inherited corrective displacement by 1−p as well. Fade toward normal surface weights and free chains. Inspect the attachment under arm lifts, rotation and weapon swings.

**Belt and hip ring.** Cast radial rays at the top, middle and bottom of the strap against the worn sash and trousers. Follow high points and bridge hollows. Transfer a smooth blend of weights from the supporting layers. Form a leather keeper that actually folds around the ring and returns into the strap. Inspect the underside and silhouette near the hand during a stride.

**Hard pieces.** Size from measured girth plus clearance. Use one anchor or one common weight vector across each rigid component. Bend the flexible strap independently. Split the heel, forefoot and greave between foot, ball and calf. Test deep ankle flexion as well as rest.

## Motion and collision

1. Pin the upper cape to flesh and fade into swing chains. Give the knot and roots of both sash tails a shared attachment. Allow swing only below it. Define parameters for every chain kind. The bundled viewer supplies cape and hair only.
2. Step damped chains at a fixed interval such as 1/120 s, cap catch-up work and warm up before inspection. Limit bend and rotate links sideways at the floor. Cover a panel's width with leg capsules. For a front sash, constrain its travel in the pelvis's forward direction and remove inward velocity at contact. Test jumps, landings, turns and wide steps.
3. Build the torso envelope from the **dressed** trunk by height and angle. Transform each posed point back to its rest frame, project outside the envelope with the correct layer allowance, then transform forward. Use the same operation in colour, outline, depth and shadow passes.
4. Check both the full and lighter meshes at the worst times from four directions. Probe skin, layer pairs, open edges, lining and hardware. Include edge midpoints and face centres. Look for self-intersection, separation, flicker and silhouette changes.

| Failure | Likely cause and next action |
| --- | --- |
| One pose clips | Compare cloth and skin weights and corrective deltas at the same surface point. |
| Skin between cloth corners | Refine long cloth edges before increasing the gap. |
| Outer and inner layers mix | Inspect layer IDs, thickness and lining correspondence. |
| Clean at rest, clasp separates in motion | Compare pin masks, driver order and corrective attenuation. |
| Only the reduced version fails | Check simplification, shared borders and remapped indices. |
| Pattern edit has no effect | Explicitly resew affected layers in order, then regenerate derived data. |

## Bundled tools

From `scripts/`, start with `tailor/vest.py`, `tailor/fitted.py`, `tailor/cape.py`, `tailor/cloth.py` and `tailor/drape.py`. The bake in `cloth_shape.py` is reused. Recompute any saved vertex-specific lifts after pattern or topology changes. See the [rebuild commands](../README.md#rebuild-clothing). Check `riding.py` and `dressing.py` for binding, `torso.py` and `viewer/beside_torso.ts` for the envelope, and `viewer/swinging.ts` for chains. See [checking](checking.md) for the limited penetration test.

An optional `CLOTH_SOLVER` command receives `<name>_cut.npz` and `<name>_worn.npz` paths from the sewing process. The input stores `start`, `rest`, `goal`, `held`, `faces`, `body`, `body_faces`, `wall_<name>`, `wall_<name>_faces`, `seconds` and `still`. Return `worn` with the original vertex order. An alternative solver such as NeDO needs an adapter for this exchange format. See [third-party notes](../THIRD_PARTY.md).
