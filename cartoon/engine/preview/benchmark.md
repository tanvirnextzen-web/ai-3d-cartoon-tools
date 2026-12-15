# Render benchmark — yt02 (2026-12-13)

Measured: 12s preview at scale 0.5, 24fps (288 frames)
on 4 CPUs via engine/render.mjs (concurrency 50%, gl=angle, crf 20).

| metric | value |
|---|---|
| wall time (incl. bundling) | 204.9s |
| render-only time | 179s |
| sec/frame | 0.712 |
| frames/sec | 1.41 |
| preview file | /home/hatch/workspace/video-tools/cartoon/engine/preview/benchmark-yt02-preview.mp4 (2.06 MB) |
| extrapolated full 106.379s @ scale 0.5 | ~30.3 min |
| extrapolated full 106.379s @ full res | ~121.1 min |
| prior v3 full render (prior report, unverified) | 51 min for 106s @ 30fps |

Extrapolation is linear and includes bundling overhead in the slice, so
full-episode figures are rough upper bounds. Full-res assumes cost scales
with pixel count (1/scale^2 = 4x).
