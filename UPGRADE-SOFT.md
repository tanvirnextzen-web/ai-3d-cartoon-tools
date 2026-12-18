# Soft-style upgrade list (2026-12-17, Tanvir approved)

Goal: get Blender soft look as close as possible to Pixar/AI-video
reference (smooth models, detailed environment, cinematic color).
Target ~70-75% of reference detail with consistent cast + lip-sync.
Style target refs: references/style-target/ (Arif + Puchu smooth).
Postmortem: POSTMORTEM-realistic-reference.md. Posting stays PAUSED.
Default style for new work: soft (toon kept as option).

## Priority 1 — Arif geometry (biggest gap)
- Bigger head, bigger glossy eyes, chubby cheeks + blush discs
- Hair: sculpted clumps/strands (not ball clusters), side sweep fringe,
  dark brown with warm highlight, no scalp gaps
- Outfit: hoodie (teal) with pocket + drawstrings, jeans, sneakers;
  cloth fold shading via bump/crease geometry, not flat color
- Thicker arms/legs, proper hands with fingers, neck + ears
- Skin: warm tone, subsurface-look (sheen + soft wrap light), nose bridge

## Priority 2 — Puchu polish
- Deeper saturated orange (current soft render is pale/washed)
- Stripe texture on body/tail/forehead, fur sheen stronger
- Fix cheek bumps visible in side profile
- Bigger muzzle, pink nose gloss, whiskers thinner/lighter
- Eye gloss: two specular highlights, green iris gradient

## Priority 3 — Environment (Shimulpara soft set)
- Render existing set in soft style first, sheet for approval
- Foliage density: trees with leaf clumps, bushes, grass tufts, flowers
- Ground texture: dirt path, grass patches, scattered leaves/stones
- Props with texture: wood grain, tin roof, clay pots, bamboo fence
- Background depth: layered trees + fog, sky gradient

## Priority 4 — Lighting + color
- Warm key sun + cool fill + rim light on characters
- Soft shadows, contact shadow under feet/paws
- Fake god rays / light shafts where suitable, dust particles optional
- Color grade: warm highlights, teal shadows, saturated but not clipped
- AgX look tuned; check skin/fur not washed out

## Priority 5 — Camera + acting
- Frame characters bigger (Arif sheet too small in frame)
- Expression sheets in soft style for full cast, approval per character
- Blink/breathing/head-bob micro-life in animate.py soft renders
- 15s dialogue test in soft style, then pilot only on Tanvir approval

## Rules
- Show sheet, lock only when Tanvir says; change only named element
- Keep best version fallback; small commits, pull before push
- No telemetry, no secrets, public repo
- Render test on Colab T4 (STYLE=soft), report sec/frame + sheets

## Code status (2026-12-17, coded only, NOT rendered yet)
- Arif: kept the locked-sheet outfit (Tanvir's choice, no hoodie redesign); every other
  P1 item is coded behind `'detail': True` (see blender/README.md "Two looks").
- P2 Puchu, P3 set, P4 light/grade/fog, P5 framing + micro-life: coded.
- Soft is now the default look (`STYLE=toon` for the old one). Fallback: git tag `cast-v0`.
- Next: Colab/Kaggle `bash kaggle/run_all_tests.sh` (default soft) -> sheets to Tanvir.

## Priority 6 — Procedural environment density (added 2026-12-18)
Benchmark: Do Agenticly temple reel (Claude/Blender procedural):
489K tris, 97,759 grass blades, 415,240 blossoms, 406 fireflies,
25 materials / 1,376 shader nodes / 0 image textures.
Our Shimulpara must close the density gap, scaled to render budget:
- Scatter systems: grass tufts (10k+ instances), wildflowers,
  fallen leaves, stones, fireflies/dust motes for evening scenes
- Tree detail: leaf-clump instancing, hanging vines, moss on trunks/roofs
- Architecture detail: bracket/beam pieces, tile rows, bamboo joints
- Materials: procedural shader variation (wood, tin rust, clay, mud)
  instead of flat color; no image textures needed
- Atmosphere: sky gradient shader, sun glow, fog layers, lantern/
  window glow points, moon for night scenes
- Budget guard: report triangle/instance count + sec/frame on Colab T4
  each pass; density must keep 50s episode render under ~15 min
- Acceptance: one Shimulpara hero still (uthan, golden hour) with
  scatter + atmosphere, sheet for Tanvir approval before episode use

## Priority 7 — Puchu anatomy pass (added 2026-12-18, Tanvir approved)
Reference: stylized low-poly rigged cat (Superhive/Kilutica3D type),
NOT photoreal. Keep Puchu identity: orange tabby, white chest,
green eyes, expression/lip-sync system.
- Longer body, longer legs with visible joints (shoulder/elbow/wrist,
  hip/knee/hock), paws with toe separation
- Head slightly smaller vs body, bigger ears, longer curved tail
  with stripe rings and white tip
- Painted stripe texture on body/legs/forehead (procedural shader),
  cream muzzle/belly, pink nose/inner ear
- Neck + chest shape, back curve, belly tuck
- Keep big glossy eyes + blush for comedy expression; do not go
  realistic small-eye
- Acceptance: turnaround + expressions + 5s walk clip in soft style,
  sheet for Tanvir approval; keep chibi version as fallback

## Code status P6 + P7 (2026-12-18, coded only, NOT rendered yet)
- P6: fireflies only show in `"mood": "evening"` (they were visible in day scenes);
  moods day / golden / evening (sky, sun tint, fireflies); scatter amount follows the
  quality preset (draft 35%); polygon count in `set/set_stats.txt` and episode reports;
  hero stills `set_uthan_golden.png` + `set_uthan_evening.png` -> `set_hero_sheet.png`.
- P7: Puchu `anatomy` build behind `--puchu anatomy` / `CARTOON_PUCHU=anatomy`; chibi
  stays the default and fallback. Stage `anatomy` in `kaggle/run_all_tests.sh` renders
  turnaround + expressions + 5 s walk clip for Tanvir.
- Not done from the P6 list: hanging vines, moss, roof tile rows, bamboo joints,
  lanterns/window glow, moon. Next after the hero stills are reviewed.
