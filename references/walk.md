# Walk and foot contact

## Find the source of a limp

1. Check the bind axes, left and right bone lengths, root scale and clip duration. Sample a complete stride at fixed times. Exclude the duplicate loop key from phase comparisons. Look from the side and front at slow speed with a stationary camera.
2. Compare the untouched clip, retargeted pose, skinned legs, bare soles and boot soles. Measure hip height, knee angle, ankle rotation, clearance and contact duration. Align opposite sides half a stride apart. Check for intentional asymmetry such as carrying weight before changing it.
3. Define flexion as 180° minus the angle between knee-to-hip and knee-to-ankle vectors. Track heel, ball and toe vertices after all deformation in world coordinates. Use the lowest point to detect contact, then **track the same material point** through each planted interval. Switching the tracked point every frame hides sliding.
4. For +Z forward and an in-place walk, the floor moves by −vΔt, with v equal to stride length divided by period. Flat-stance drift along Z is Δz + vΔt. For root motion on static ground, measure planted displacement directly. Allow the pivot to change during heel strike and toe-off. Measure lateral slip separately.

## Correct the responsible stage

- Work on a private copy of the decoded clip. For an unintended alternating bias, reflect the other side across the sagittal plane half a cycle later. For **model-space bind deltas** in the sample coordinate convention, X reflection maps a quaternion (x,y,z,w) to (x,−y,−z,w). Convert other conventions first. Blend by shortest-arc slerp. Retain upper-body performance and leg twist.
- Fit periodic pelvis height, heel strike, planted travel, heel lift, toe roll and swing curves with continuous endpoint velocities. Solve hip to ankle with measured segment lengths, a forward and slightly outward knee pole and soft reach limits. Handle the forefoot separately. Recheck both feet through double support.
- Precompute once for the champion. Drive interactive and video playback with the same result. Check consecutive strides, including the last-to-first transition, under the actual playback rate.

## Worked example

Suppose peak knee bends are 62° and 50° with equal segment lengths. For a cycle with 62 distinct samples, compare sample i on one side with (i + 31) modulo 62 on the other side. Exclude an extra closing key that repeats sample zero. Check the original motion first. If the bias appears only after retargeting, check scale and joint orientation before rebalancing the clip.

Changing shoes changes the contact surface. A bare heel that ends several centimetres ahead of a boot heel can still be in the air at the boot's strike time. Allow the bare foot to land later during double support and track the lower sole with a small periodic pelvis adjustment. Forcing both variants to touch at once can lock the knee. Report measured drift and flexion after the repair.

The bundled mannequin has a separate procedural walk. Fit contact times to the actual character.
