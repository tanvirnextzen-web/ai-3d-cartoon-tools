# Code ki ki lagbe — 3D cartoon

## A. Puchu 5s test er jonno (ekhon)
1. `blender/puchu_model.py` — Blender Python: procedural Puchu model
   (orange tabby, white chest, green eyes — locked reference onujayi),
   simple rig (matha, kan, lej, pa), shape-key expression (happy/sad/scared)
2. `blender/render_test.py` — Eevee setup, camera, alo, 5s/24fps render,
   frame PNG + MP4 output, seconds-per-frame report
3. `kaggle/setup_blender.sh` — Kaggle session e Blender headless install script
   (prottek session e abar chalate hoy, session sesh hole muche jay)
4. Backup step — render output download + GitHub push (Kaggle e kichu rekhe na)

## B. Full episode er jonno (pore)
5. `blender/arif_model.py` + baki cast (ekta ekta kore, approval niye lock)
6. `blender/animate.py` — timeline JSON theke pose/keyframe, lip-sync mouth shape,
   camera move, walk cycle (real travel, walk-in-place na)
7. Timeline/TTS/subtitle — 2D tool er existing code reuse (cartoon/engine, synfig timeline)
8. `render_episode.py` — shot onujayi render, Home PC/InstaBox CPU main,
   Kaggle sudhu experiment
9. QC — frame extract vs shot list, Gemini feedback loop, IMPROVEMENTS.md update

## Ke ki korbe
- Tanvir: instruction + approval; chaile nije code kore ei repo te push
- IKri: baki sob code, Blender setup, render, backup, report
- Full code complete na holeo A diye test start hobe; B parallel cholbe
