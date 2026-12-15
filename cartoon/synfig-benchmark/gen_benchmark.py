#!/usr/bin/env python3
"""Benchmark scene -> benchmark.sif, via the generalized synfig package.

The original standalone generator scattered the limbs: it set each part
group's origin=-pivot with offset 0, so Synfig rotated parts about a
mirrored point. synfig/generate.py fixes that (origin 0, animated
offset = FK pivot). Scene: synfig/examples/benchmark.scene.json
(15s 1280x720: walk, talk, crouch/pickup, jump, laugh, ball in hand).
"""
import sys
from pathlib import Path

CARTOON = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CARTOON))

from synfig.generate import generate  # noqa: E402

if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "benchmark.sif"
    sif = generate(CARTOON / "synfig/examples/benchmark.scene.json",
                   out, step=1 / 12)
    print(f"written {out} ({len(sif)} bytes)")
