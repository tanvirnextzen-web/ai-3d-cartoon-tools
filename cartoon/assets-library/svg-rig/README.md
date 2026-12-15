# SVG vector rig (2026-12-14)
engine/src/SvgActor.tsx: Arif+Puchu drawn vector parts, joint cap circles
(fill only, no stroke seam), layer order armFar<legFar<tail<torso<legNear
<head<armNear. Locked colours/design. pure.ts: easeOutBack/overshoot,
hitStopTime, smearGhosts, jointCap, emotionFace (brow/lid/pupil),
twoBoneIK, profileTransform (3/4 travel flip/compress).
FK props: biscuit inside Arif hand group, hari inside Puchu head group.
Demo: prototype/svg-rig-test.mp4 8s wave/walk/talk/run-chase + stills.
Render: InstaBox 42-44s (192 frames+5 stills); VM >136s unfinished.
Limits: front/3-4 only, no true side art; torso boxy vs locked sheet;
smear ghosts whole-body; IK sign tuned for right arm reach.
Gemini final (2026-12-14): spine pelvis/chest counter-rotate, limb-only
smear (clip band), back view + turn squash (yaw), lookAt pupil, 2.5D head
parallax (face>hair shift), drag extremities, dynamic shadow+rim.
Rasel SVG rig added (green shirt, backwards blue cap). Demo 10s/240f
wave/walk/talk/run/turn, InstaBox render ~100s. Limits: back = hair/back
cover, no true side art; rim = drop-shadow glow; Rasel shares Arif body.
