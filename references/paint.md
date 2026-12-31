# Paint, face and hair

## Surface colour and relief

- Give each texel coordinates on the mesh. Use rest coordinates for anatomy, joint warmth and curvature. Use drawn coordinates for concept-specific lines. Project front features only onto visible forward-facing faces and check UV overlap. Give turned-away faces their own space.
- Compute creases and muscle highlights from local curvature. Smooth interpolated masks and renormalise their barycentric weights. Fade strokes to zero before the search cutoff to avoid sharp borders. Reuse the fold or stroke function for height in metres.
- Estimate metres per texel as the square root of surface area divided by covered texel count per chart. Compute local tangent slopes at that scale. Check normal-map orientation, mirrored islands and seam jumps. Grow padding beyond chart edges before mip generation. Ten texels is a starting point for a high-resolution atlas. Recheck at the smallest game mip.
- Decode base colour as sRGB and keep normal, roughness, occlusion and metalness data linear. Inspect plain grey, colour alone and shaded relief. Use a neutral sun, fill and sky light. Isolate small self-shadows near the face. For painted eyes, control socket shading with authored normals.
- Compare anime shading at gameplay distance with representative scenery. Tune the light ramp, warm/cool contrast, restrained specular, rim and silhouette width. Check that thin outlines, shadows and alpha cutouts follow the same animated vertices. Keep a neutral inspection mode.

## Face

Split only the inner lip seam and share the corners. Build inward rings for the mouth lining and blend their lower section into the jaw. Anchor upper teeth to the skull and lower teeth to the jaw. Check tongue clearance, lip closure, jaw hinge, brows, smile, pucker and wide opening, including combined expressions.

Fit open and closed lids by surface rays against the eye. Unwrap the closed surface, restore the rest pose and test open, half and closed from the front and about 35 degrees. Inspect both gaps and intersection at the lash line.

## Hair

Keep the scalp complete. Clip a separate cap around ears and hairline. Paint short root shading beneath the locks. Start with large silhouette locks and check front, both profiles and back before adding finer strands.

Sample centre lines by arc length. Transport a stable frame along each curve, sweep a flattened oval that swells after the root and tapers to a point, then add controlled twist. Seed fibres by lock so regeneration stays stable. Fix the roots and put loose forelocks, tails or tassels on appropriately damped chains. Verify that removing hair leaves a complete head.
