#!/usr/bin/env python3
"""One command local render: scene.json -> .sif -> Synfig PNGs -> MP4.

For short tests on the dev PC (heavy/full episodes still go to the
render machine). Synfig binary: SYNFIG_BIN env, else `synfig` on PATH.

  python tools/render-scene-local.py episodes/deform-test/scene.json \
      [-o episodes/deform-test/out.mp4] [--keep-frames]

Writes <scene dir>/build/{scene.sif,frames/} and the MP4 (default:
<scene dir>/<scene name>.mp4). Prints render seconds + frame count.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

CARTOON = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CARTOON))
from synfig.generate import generate  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("scene")
    ap.add_argument("-o", "--out")
    ap.add_argument("--keep-frames", action="store_true")
    ap.add_argument("--crf", type=int, default=18)
    args = ap.parse_args()

    synfig = os.environ.get("SYNFIG_BIN") or shutil.which("synfig")
    if not synfig:
        sys.exit("no Synfig CLI: set SYNFIG_BIN")
    scene = Path(args.scene).resolve()
    spec = json.loads(scene.read_text(encoding="utf-8"))
    build = scene.parent / "build"
    frames = build / "frames"
    if frames.exists():
        shutil.rmtree(frames)
    frames.mkdir(parents=True)
    sif = build / "scene.sif"
    generate(scene, sif)

    t0 = time.time()
    r = subprocess.run([synfig, str(sif), "-t", "png", "-o",
                        str(frames / "f.png")], capture_output=True, text=True)
    errs = [ln for ln in (r.stdout + r.stderr).splitlines()
            if "error" in ln.lower()]
    if r.returncode or errs:
        sys.exit("synfig failed:\n" + "\n".join(errs[:20]))
    n_frames = int(round(float(spec["duration"]) * int(spec.get("fps", 24))))
    got = len(list(frames.glob("f.*.png")))
    if got < n_frames:
        sys.exit(f"synfig wrote {got} frames, expected {n_frames}")
    out = Path(args.out) if args.out else \
        scene.parent / f"{spec.get('name', scene.stem)}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate",
                    str(spec.get("fps", 24)), "-i", str(frames / "f.%04d.png"),
                    "-frames:v", str(n_frames), "-c:v", "libx264", "-crf",
                    str(args.crf), "-pix_fmt", "yuv420p", "-movflags",
                    "+faststart", str(out)], check=True)
    if not args.keep_frames:
        shutil.rmtree(frames)
    print(f"render {time.time() - t0:.0f}s, {n_frames} frames -> {out}")


if __name__ == "__main__":
    main()
