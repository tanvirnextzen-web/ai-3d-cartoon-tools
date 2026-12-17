# IMPROVEMENTS — 3D pipeline lessons (update after every test/episode)

The 2D pipeline's lessons are in `cartoon/IMPROVEMENTS.md`.

## 2026-12-17 — Phase 1 Puchu, first pass
- **Colour management:** use the Standard view transform. The default AgX
  washes out the locked palette colours.
- **Toon bands need calibrating against real light levels.** Sun strength 2.2
  gives about 0.7 diffuse and the world ambient about 0.2. Terminator at 0.45 and
  highlight at 0.86 give 3 readable bands. At 0.30 the shade band vanished.
- **Fur markings** work as per-vertex float attributes thresholded in the shader
  (crisp edges on subdiv-6 icospheres). A mask that only reaches ~0.6 at its peak
  renders as a faint stripe: make sure masks clearly exceed the 0.5 threshold.
- **Eyelids rotate on bones,** not shape keys: linear shape-key blending of a 90°
  rotation sinks the lid into the eye halfway through.
- **Half-closed lids read as sleepy or bored,** not happy. Happy = open eyes +
  raised brows + open smile.
- **The mouth hinge is hidden behind the muzzle lobes,** so small openings (B, F)
  barely show. Keep visemes tall enough to clear the lobes.
- **ffmpeg drawtext does not shape Bangla** (vowel signs detach, even with
  Nirmala UI). Compose sheets as HTML and capture them with a headless browser.
- **Don't trust that an output file exists:** delete stale outputs before
  regenerating (a failed browser capture looked like success because the old
  sheet was still there).
- **Speed (laptop Iris Xe, one-off measurement, before the code-only rule):**
  first frame about 11–37 s (shader compile), then about 2 s per 1080² still and
  about 1.2 s per 560² close-up. Home PC numbers will come from
  `render_test.py`'s report.
- **Rule:** the coding laptop is code-only. No heavy tests or renders there.
