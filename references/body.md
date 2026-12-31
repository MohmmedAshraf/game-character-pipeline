# Body shape and topology

## Lock the likeness

Trace each available concept outline and overlay it on an equally framed projection in another colour. Check camera perspective, pose, landmarks, limb lengths and girths before adjusting volume. Keep the pose of the drawing separate from the bind pose. Retain both coordinate sets, vertex normals and polygon indices in versioned data. Save small regional edits so an approved area can be restored independently.

## Build the editable surface

1. Lay out a half mesh with a fixed centreline. Follow the silhouette from the concept and the edge flow from the topology study. Route rings round every limb, eye and lip. Place extra loops around shoulders, elbows, hips and knees. Keep poles away from creases.
2. Count the perimeter before cutting a rectangular quad patch. A w by h grid needs 2(w+h) edges. Weld a graft into the existing loop by reusing indices, including the wrist and ear. Coincident surfaces can tear when posed.
3. Pin the important feature curves. Relax tangentially and project back over a bounded distance onto a compatible side of the reference. Reject jumps across lips, eyelids, fingers and armpits. Check the outline after every iteration.
4. Mirror the finished half once, weld the centre and reverse winding on the mirrored side. Keep any intended asymmetry in a separate edit.
5. Validate the editable quads before triangulation and UV splits. Count unique corners per face, area, winding, mirror error, connected components and users per undirected edge. Each interior edge needs two oppositely oriented uses. Trace every single-use edge into a known opening. For simulation, close openings on a separate collision proxy.
6. Preserve the correspondence between polygon corners and exported triangles. Recount separately after UV and material splits. Compare body topology at rest and during flexion.

## Details that expose a shortcut

| Symptom | Inspect and correct |
| --- | --- |
| Flat heel from behind | Model the heel pad, Achilles tendon, ankle bones and sole transition. Check rear, profile and underside. |
| Cut-off fingers or toes | Continue the rings into rounded quad caps. Check a fist around the actual handle. |
| Ear reads as a bump | Model rim, fold, ridge, bowl, tragus and lobe. Graft into the head. |
| Scalp hole when hair is removed | Finish the skull and root shading before adding separate locks. |
| Hard stripe at a nostril | Inspect grazing light and face directions. A ledge of only 3–5 mm can cause it. |
| Double surface at a join | Inspect boundary indices before changing shading. |
