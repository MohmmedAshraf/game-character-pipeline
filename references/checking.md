# Verification

## Reproduce a failure

Record the asset version, enabled parts, clip, time, camera, light and warm-up. Frame the whole action for jumps. Compare matching front, rear and profile views, then zoom in on the worst frame and inspect oblique angles. Preserve the camera between changes. Record what remains untested.

Use the project's preferred browser. Open the standalone HTML or serve the output folder on loopback. For a reproducible two-view check append `#dressed&clip=Walk&t=0.175&settle=2&views=0,3,0,0.92,0,2;180,3,0,0.92,0,2` to the sample HTML URL.

For reference, the sample's capture format uses a view tuple of turn and elevation in degrees, target x, y, z and framing height in metres. The capture options include `dressed`, `light`, `wire`, `weights`, `weights=12`, `clip`, `t`, `settle=2` and `across=4`. These are sample capture parameters. Inspect the active project's own controls.

## Understand the cloth report

With a matching sample pose file, run from `scripts/` in an environment with the listed Python dependencies.

```sh
node viewer/poses.mjs
python tailor/through.py out/pictures/poses.json
```

Run the exporter after building the matching full model. It samples the mannequin's rest pose and six moments in each of three procedural clips. It runs without launching a browser.

The sample records `bones` in skeleton order and `poses` with `clip`, `at`, `breath` and flattened column-major `bones` matrices. Each matrix is the bone's world transform multiplied by its inverse bind. The six samples per moving clip settle chains at fixed poses. Also test continuous playback for momentum and transient collisions. Regenerate the capture after rig or animation changes. The bundled checker reads `out/champion.glb`, uses rest coverage for skin under the vest and cape and includes the vest under the cape. It uses the first morph as breath and tests only layer-zero faces where layer tags exist.

Review the clip, timestamp, number of vertices and maximum depth for each hit. The test uses a finite set of sample points and ignores small penetrations below its reporting threshold. A clean report cannot establish contact, self-collision, other tiers or performance on the reduced asset.

For a hero, sample each exported variant with all active morphs, layers, secondary motion and runtime corrections. Test vertices, edge midpoints and face centres, then inspect the worst contact and the largest unwanted gap separately. Record the part, clip, time, depth, count and location. Verify the visible result from four sides after repair.

## Trace a hard line

1. Inspect colour and normal maps separately across the UV seam using `lighter/seam_jumps.py` where compatible.
2. Switch to matte grey. Disable cast shadows, relief and customised normals one at a time. Restore each setting before testing the next.
3. Compare posed and rest normals with the source topology. Inspect face directions, narrow faces, ledges and coincident surfaces. Recheck in neutral and game lighting.

## Delivery checklist

- [ ] Compare matched concept views, full body, face and silhouette. Label any inferred details.
- [ ] Inspect neck, ribs, armpits, hands, soles and heels in T-pose, idle, real clips and extremes. Check scalp under hair, lids at half blink and mouth in profile.
- [ ] Compare bare, dressed and reduced at the same pose. Look into sleeves and neckline. Inspect clasp from below, belt keeper from the side, sash on landing and cape from behind.
- [ ] Check [walk](walk.md) symmetry, actual foot contact and loop. Test the weapon socket, corrective drivers, expressions, hidden-body restoration and detail switches.
- [ ] Verify the actual game asset, texture format and budget in the target runtime. Record estimates separately. Exercise viewer controls and inspect errors.
- [ ] For a [film](showcase.md), compare the final decoded frames to the latest shot list and preview. Check visibility, timing and excluded overlays.
- [ ] Verify licence and packaging, including embedded assets. Remove only temporary items created for the work. Keep the requested live preview available.
