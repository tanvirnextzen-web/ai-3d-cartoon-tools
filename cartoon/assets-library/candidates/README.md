# Candidate poses — awaiting Tanvir lock (show/lock rule)

Generated 2026-12-14 from locked model sheets
(`characters/profile/{rasel,karim-chacha,arif}/model-sheet.webp`), cut with
rembg isnet-anime (`tools/make-candidate-poses.py`). Locked references and
installed `expressions/` were NOT overwritten. On lock: copy `poses/*.png`
over `expressions/` + `characters/` walk frames and re-run
`tools/make-mouthless.py`.

## Sheets
- `media-generation-rasel-expression-candidate-0-*.png` — angry / laughing /
  shocked / confused / happy / teasing (true poses, no music-note overlay)
- `media-generation-karim-expression-candidate-0-*.png` — angry / laughing /
  shocked / confused / happy / worried
- `media-generation-walk-cycle-candidate-v2-0-*.png` — walk strides.
  Generator returned stride variants only (no true passing pose, no
  opposite-leg stride). `rasel-walk-2` / `karim-chacha-walk-2` therefore
  reuse the locked side pose (legs together = passing position);
  `arif-walk-2` is the generated narrower stride. Honest limit: leg
  alternation is stride→pass→stride-variant, not a full opposite stride.

## Cutouts
`poses/` — 21 transparent PNG (12 expression + 9 walk), largest-blob
cleanup, alpha-trimmed. Contact sheets: `contact-sheet-poses.jpg`,
`contact-sheet-anchors.jpg` (mouth anchor dots on mouthless bases).
