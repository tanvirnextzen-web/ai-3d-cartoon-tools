# Cartoon tools — Phase 3-5 pipeline
- gen-audio.mjs: script.json -> numbered per-line WAV (AI Studio src or placeholder), silenceremove, envelopes+manifest
- rhubarb.py: Rhubarb 1.14.0 (bin/, gitignored binary) mouth cues JSON, RMS fallback
- mix-audio.py: dialogue+SFX+BGM sidechain duck, loudnorm -16
- make-shotlist.py: auto-director script.json+audio -> shot-list.json
- validate-shotlist.py: schema/asset validation
- make-episode.mjs: one-command pipeline (engine: npm run make-episode -- <ep> --script ... )
- benchmark.mjs: preview render benchmark
- render-scene-local.py: Synfig scene.json -> .sif -> PNG frames -> MP4 on this PC (SYNFIG_BIN; deform-rig tests, ~65 s per 8 s); heavy episode renders still go to InstaBox
Details: README-audio.md, README-director.md. No telemetry: opt-out env in every script.
