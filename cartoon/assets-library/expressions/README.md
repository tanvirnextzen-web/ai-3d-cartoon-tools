# Expressions Pack (Phase 1.3, built 2026-12-13)

24 emotion PNGs (4 chars × idle/happy/angry/shocked/confused/laughing) + 4 blink overlays.
Verify visually: `../contact-sheet-expressions-mouths-fg.jpg` (magenta).

## Source honesty — real pose vs FX overlay
| Char | idle | happy | angry | shocked | confused | laughing |
|---|---|---|---|---|---|---|
| arif | front pose | REAL (branding outro, waving) | REAL (effects p3, steam) | REAL (effects p1, running O-mouth) | REAL (effects p4, facepalm) | REAL (branding intro, running) |
| puchu | front pose | REAL (branding outro, waving) | REAL (subtitle p3, shouting) | REAL (subtitle p4, O-mouth) | REAL (effects p4, spiral eyes) | REAL (effects p1, running open-mouth) |
| rasel | front pose | FX overlay (sparkles) | FX overlay (steam+anger vein+sweat) | FX overlay (! + sweat + star) | FX overlay (? ?) | FX overlay (sparkles+sweat+♪) |
| karim-chacha | front pose | FX overlay (sparkles) | FX overlay (steam+anger vein+sweat) | FX overlay (! + sweat + star) | FX overlay (? ?) | FX overlay (sparkles+sweat+♪) |

**Missing (honest):** rasel and karim-chacha have NO true facial-expression poses in any
locked sheet (only front/side/back profile panels). Their 5 non-idle files are the locked
front pose + clean drawn cartoon FX above/around the head — the face itself still smiles.
Do not treat them as real angry/shocked/laughing faces. Proper fix later: generate a locked
expression sheet for rasel + karim-chacha in Tanvir's demo format, then re-cut.
Arif/puchu: all 6 are real locked-sheet poses, crop + rembg (isnet-anime; puchu-angry and
puchu-shocked needed isnet-general-use), largest-component cleanup, manual fragment erase.

## Usage notes
- Real-pose PNGs are trimmed tight, sizes vary (~190–390 px wide, ~260–460 tall).
  Align by **bottom-center** (feet), not top-left. Poses differ (running/kneeling/sitting),
  so scale by character height per shot, expect jump cuts between emotions.
- FX-overlay PNGs (rasel 442×822, karim-chacha 550×894) have headroom padding
  (top +20% height, sides +22% width vs front pose) so FX fit; feet at bottom-center.
- Minor residue: arif-happy keeps a small ground patch at the feet (reads as ground
  shadow); puchu-confused has a faint fragment right of the tail. Both invisible on a
  scene background at normal scale.
- `*-blink.png` = skin/fur lid pair on a transparent canvas the SAME size as
  `characters/<char>-front.png` — overlay at 0,0 at identical size for 3–5 frames.
  Eye anchors from FACE in `episodes/yt02-hater-panch/v3/remotion/src/Yt02V3.tsx`
  (puchu eye-x nudged to 0.425/0.605 — FACE 0.40 sat off the eye). Puchu blink reads
  slightly wink-like because his eyes are large; acceptable at 4 frames.
