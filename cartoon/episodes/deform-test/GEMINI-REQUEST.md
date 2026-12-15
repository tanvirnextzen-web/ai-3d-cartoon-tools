# Gemini feedback request: deform-rig engine test (visual only)

Upload in a NEW Gemini chat (so the v16 score does not anchor it), two files:
1. `episodes/deform-test/deform-test-arif-puchu.mp4` (the test to score)
2. `episodes/puchu-8s-test/compare-v16-vs-test.mp4` (left v16, right new; for comparison only)

Paste the prompt below as-is.

---

You are a strict lead animator at a TV 2D cartoon studio (think Oggy, Motu Patlu, ChuChuTV quality). Review an 8-second animation test for a Bangla kids' comedy series. Score VISUALS ONLY: there is no audio on purpose.

**Files**
- File 1, `deform-test-arif-puchu.mp4`: the test to score. 1280×720, 24fps, 8 s.
- File 2, `compare-v16-vs-test.mp4`: left half is our previous engine (v16), right half is the new engine on a solo Puchu shot. Use it only to judge whether things improved; do not score it.

**What this test is (and is not)**
This is an engine test, not an episode. It has one locked shot, no story, no camera cuts, no props and no dialogue or lip-sync. Score only what is on screen; mark any category with nothing to judge as N/A instead of guessing.

Previous engine v16 scored 78/100: Rig/joints 75, Motion 77, Expressions 75, Props 77, Shadows 76, Composition/camera 82, Polish 78.

The new engine changes these things:
- Rig: each character's approved drawing is bent as one piece by an internal skeleton (no cut-out parts), so joints should show no seams or gaps.
- Expressions: changes swap to a whole new approved drawing with an anticipation squash before it and an overshoot stretch after it.
- Shadows: a soft contact shadow under the feet, a cast shadow on the ground away from the sun (sun is upper-left in the background), and light shading on the far side of each body.
- Life: breathing, idle sway, blinks, ear flicks and a tail with follow-through.

**Timeline to check** (Arif is the boy on the left, Puchu the small animal on the right)
- 1.0–2.2 s: Puchu tilts its head, right ear flicks (~1.05 s).
- 1.6–4.4 s: Arif tilts his head toward Puchu and holds.
- 2.2 s: Puchu swaps to its happy drawing and waves until ~4.0 s.
- 4.2 s: Puchu swaps back to its front drawing; its tail swings harder until ~6.5 s.
- 4.4 s: Arif swaps to his angry drawing and shakes his fist until ~5.75 s.
- 6.0 s: Arif swaps to his confused drawing.
- ~6.3 s: Puchu's ears flick.

**What I need**
1. A score out of 100 with the same breakdown: Rig/joints, Motion, Expressions, Props, Shadows, Composition/camera, Polish. Give N/A where the test shows nothing to judge, and say how you combined the rest into the total.
2. For each item in the timeline: did it happen, and does it read as professional TV 2D? Give the timestamp you checked.
3. Every remaining flaw, ranked worst first. For each one give the timestamp, which character and body part, what exactly looks wrong, and what a TV studio would do differently.
4. Compared with the left half of File 2: what clearly improved, what got worse, and what is unchanged.
5. The three changes that would raise the score most, in order.

**Rules**
- Be strict and concrete. No general praise.
- Only report what you can actually see at a timestamp. If you are not sure, say "uncertain" and do not count it in the score.
- The character designs, background and colours are approved and locked. Do not suggest redesigning them; judge only how they are animated, lit and staged.
