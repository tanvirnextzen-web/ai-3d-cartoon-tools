# Cartoon pipeline unit tests

```sh
cd ~/workspace/video-tools/cartoon/tools/tests
python3 -m pytest            # needs pytest + node on PATH
```

- `test_validate_shotlist.py` — validate-shotlist.py: valid passes,
  missing bg/sprite/prop/sfx/dialogue assets, bad emotion/anim/fx/
  speaker (warnings; `--strict` fails), overlap/gap/totalDur/dialogue
  timing, camera presets, CLI exit codes 0/1/2 and `--json`.
- `test_make_shotlist.py` — make-shotlist.py auto-director: duration
  estimate clamps, manifest shapes, audio file resolution order,
  staging, establishing shots, bg-change/sceneStart, camera rules
  (medium vs closeup+shake vs punchline), emotion SFX/FX injection,
  explicit camera/actors/sfx winning, missing-audio failure, and
  director output passing the validator.
- `test_engine_pure.py` — engine logic in `../../engine/src/pure.ts`
  (extracted from CharacterRig/Subtitle/Episode, which now import it):
  mouth-shape amplitude thresholds (0.08/0.35/0.7), `charOf`, karaoke
  word split + active-word timing + 0.2s subtitle tail, dialogue
  envelope lookup/sequencing. Run through Node's type-stripping against
  the real TS source, so tests cannot drift from render behaviour.

- `test_acting.py` — acting beats: validator enums/ranges/listener/
  synfig rules, compiler timeline (listener-delay split + dialogue
  startOffset, position continuity, intent camera, emotion FX,
  bodyPose gestures, synfig/videoClip passthrough), schema↔python
  enum sync, shot-list synfig frame checks, CLI exit codes.
- `test_synfig_pure.py` — pure.ts PNG-sequence frame/pattern +
  dialogue startOffset via Node type-stripping.

- `test_synfig_deform.py` — synfig/deform.py: skeleton_deformation +
  switch XML, waypoint times floored to their frame, real Synfig
  renders (bend without seams, switch timing).
- `test_deform_actor.py` — deform-rig engine: rig library + auto-rig
  coverage for every drawing of all 9 characters, bone capsules cover
  the art, all 30 motions finite, episode-format scene (lip-sync,
  face-track drawings, side views, run cycle, jump, sleep, blink,
  prop on hand), mixed deform + cut-part, scene-level rig, vertical
  1080x1920, single-frame Synfig renders.

Windows (Tanvir's PC): use the repo venv, UTF-8 mode and the Synfig CLI.

```powershell
cd "E:\Test code\ai-video-tools\cartoon"
python -m venv .venv; .\.venv\Scripts\pip install -r requirements-dev.txt
$env:PYTHONUTF8="1"; $env:SYNFIG_BIN="E:\Tools\SynfigStudio\bin\synfig.exe"
.\.venv\Scripts\python -m pytest tools/tests -q
```

The deform/asset tests need the real `assets-library/` PNGs (gitignored,
copy from the VM); Synfig render tests skip without `SYNFIG_BIN`.

No telemetry (opt-out env in conftest), no video rendering, no network,
no real assets (except the asset/deform tests above): tmp asset trees of empty files, text-estimated audio.
