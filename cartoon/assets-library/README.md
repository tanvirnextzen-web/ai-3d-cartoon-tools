# Assets Library — cartoon pipeline v3 (built 2026-12-13)

Permanent clean transparent PNG library cut from the LOCKED model sheets.
Source sheets: `../characters/profile/<name>/model-sheet.webp`,
`../props/props-model-sheet.webp`, `../effects/effects-model-sheet.webp`,
`../backgrounds/shimulpara-model-sheet.webp` (all 2096x1184).
Panel scene area verified visually: x fractions ~.027-.243 / .265-.482 /
.504-.720 / .742-.978, character scene y ~.145-.85 (heads are above y=.28).

## Method
- rembg 2.0.92 (venv `~/.local/share/rembg-venv`, CPU), model **isnet-anime**
  for characters/props. isnet-general-use was tested and rejected (eats white
  clothing/fur); BiRefNet OOM-killed on this VM.
- Edge clean on every cut: alpha curve threshold (80→210), small-component
  removal, 1px erode (MinFilter 3) to kill white fringe, 0.8px feather, trim
  to alpha bbox + 4px pad. Verified on magenta/green contact sheets:
  `contact-sheet-characters.jpg`, `contact-sheet-props-effects-bg.jpg` —
  no white boxes between legs, no visible fringe.
- **mini** (white rabbit on cream): isnet-anime kept the whole panel, so all
  mini poses use outline flood-fill segmentation instead (dilate outline 8px,
  flood exterior, erode 5px). Same flood method for `rahim-dadu-left.png`
  (rembg ate his cane) and for props-khela / props-cha groups (rembg dropped
  the kite and the whole cups+bench row).
- Effects transparent attempts used isnet-general-use on tight sub-crops.

## characters/ (46 PNG, transparent)
Humans — front/right/left/back each: arif, rasel, karim-chacha, ma, mitu,
rahim-dadu (24 files, ~230-382 x 681-745 px).
Animals — front/left/right + move panel + split movement poses:
- puchu-front/left/right, puchu-move (whole panel), puchu-move-1..4
  (1=jump right, 2=run left, 3=sitting tongue-out, 4=walking)
- mini-front/left/right, mini-move, mini-move-1..3 (1/2=hop, 3=sitting laugh)
- bhulu-front/left/right, bhulu-move, bhulu-move-1..3 (1/2=run, 3=sitting scratch)

## Mouth anchors (front pose, x/y fractions of the trimmed PNG)
Estimates from face-grid overlay, ±0.02. Overlay mouth shapes centered here.
| file | size | mouth x | mouth y |
|---|---|---|---|
| arif-front.png | 297x697 | 0.50 | 0.33 |
| puchu-front.png | 367x590 | 0.50 | 0.40 |
| rasel-front.png | 308x685 | 0.50 | 0.30 |
| karim-chacha-front.png | 382x745 | 0.50 | 0.235 |

## props/ (20 PNG, transparent)
Groups (whole panel): props-ranna, props-khela, props-cha, props-bari.
Individual items (connected-component split):
prop-fish-plate-1, prop-fish-plate-2, prop-kolshi-basket (kolshi+basket
touch in the sheet, not separable), prop-hari-pot, prop-kite, prop-marbles
(cluster as one), prop-cricket-bat-ball, prop-latim-top, prop-kettle,
prop-biscuit-jar, prop-tea-cups (pair as one), prop-bench, prop-broom,
prop-bucket, prop-umbrella, prop-lantern.

## effects/ (6 PNG)
Opaque scene crops (characters included, use as reference/backdrop):
fx-panel1-dust-speed, fx-panel2-impact-stars, fx-panel3-anger-sweat,
fx-panel4-dizzy-question (all ~421-432 x 572).
Transparent extracts that worked: fx-anger-steam (steam puffs),
fx-dizzy-birds (one bird + fragment, partial).
LIMIT: dust cloud, impact stars and question mark could NOT be cleanly
separated from characters/background by rembg (anime or general), flood-fill
or colour mask — attempts kept cat body/tree or half the glyph and were
deleted rather than shipped dirty. Draw/source those three separately, or
crop from the panel PNGs at runtime.

## backgrounds/ (4 PNG, opaque scene crops, no rembg)
bg-rasta (421x645), bg-uthan (435x684), bg-rannaghar (433x701),
bg-chadokan (436x667). Portrait crops; scale/crop to frame in Remotion —
upscaling beyond ~2x will soften.

## Known quality limits
- Source panels are only ~450x835 px, so characters top out ~700px tall;
  fine for 720x1280 at normal scale, soft on big close-ups (use camera zoom
  on the scene, not character scale-up, per v3 plan).
- rahim-dadu-right cane is only a handle crook in the sheet itself.
- puchu-move-3 tongue alpha was semi-transparent in the model output;
  hardened manually, edge may look slightly harder than the rest.
- Whiskers/thin strings (kite tail) survive but are 1-2px; avoid heavy
  downscale+upscale cycles.
