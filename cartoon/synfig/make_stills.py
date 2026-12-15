#!/usr/bin/env python3
"""Frame-check stills: joint stress poses, all 30 motions, benchmark.

Run from cartoon dir: python3 -m synfig.make_stills
Writes synfig/stills/{joint-stress,motions-arif,motions-puchu,
benchmark-preview}.png via the PIL preview renderer (same FK math as
the .sif generator).
"""
import json
from pathlib import Path

from PIL import Image

from .generate import Scene
from .motions import get_motion, motion_names
from .preview import contact_sheet, render_actor, render_motion, render_pose

OUT = Path(__file__).resolve().parent / "stills"

STRESS = [
    ("arif arms up", "arif",
     {"upperArmR": -160, "lowerArmR": -30, "upperArmL": 140, "lowerArmL": 60}),
    ("arif elbow+knee", "arif",
     {"upperArmR": -90, "lowerArmR": -130, "handR": 40, "upperLegL": -70,
      "lowerLegL": 120, "footL": -40, "upperLegR": 60, "lowerLegR": 90}),
    ("arif bend+head", "arif",
     {"torso": 45, "head": -30, "upperArmR": 80, "lowerArmR": -20}),
    ("arif split+kick", "arif",
     {"upperLegL": -55, "lowerLegL": 20, "upperLegR": 95, "lowerLegR": 10,
      "upperArmL": 120, "upperArmR": -70, "torso": -12, "head": 10}),
    ("puchu paws+hind", "puchu",
     {"frontUpperR": -150, "frontLowerR": -40, "frontUpperL": 120,
      "hindLegL": -80, "hindPawL": 60, "hindLegR": 70, "earL": -50,
      "earR": 50, "tail": -70, "head": 25}),
    ("puchu roll", "puchu",
     {"body": 55, "head": -25, "frontUpperL": 110, "frontUpperR": -60,
      "hindLegL": -60, "hindLegR": 55, "tail": 45, "earL": -35, "earR": 35}),
]


def joint_stress():
    cells = [(label, render_pose(char, angles, size=(460, 560), height=440))
             for label, char, angles in STRESS]
    contact_sheet(cells, 3, (460, 560)).save(OUT / "joint-stress.png")


def motion_sheets():
    for char in ("arif", "puchu"):
        cells = []
        for name in motion_names():
            motion = get_motion(name)
            # representative mid-action frame
            t = motion["duration"] * (0.42 if motion["loop"] else 0.55)
            root = (130, 400) if name == "fall" else (180, 435)
            cells.append((name, render_motion(
                char, name, t, size=(360, 470), height=320,
                root=root)))
        contact_sheet(cells, 6, (360, 470)).save(
            OUT / f"motions-{char}.png")


def benchmark_preview():
    spec = json.loads((Path(__file__).parent / "examples"
                       / "benchmark.scene.json").read_text())
    scene = Scene(spec)
    bg = Image.open(Path(__file__).parent.parent
                    / spec["background"]).convert("RGBA")
    cells = []
    for t in (1.5, 4.5, 8.0, 11.2, 14.0):
        canvas = bg.resize((scene.width, scene.height)).copy()
        for actor in sorted(spec["actors"], key=lambda a: a.get("z", 0)):
            pose = scene.actor_pose(actor, t)
            render_actor(canvas, actor["char"], pose,
                         (actor["x"], actor["y"]), actor["height"],
                         mirror=actor.get("mirror", False))
        cells.append((f"t={t}s", canvas))
    contact_sheet(cells, 2, (760, 428)).save(OUT / "benchmark-preview.png")


def main():
    OUT.mkdir(exist_ok=True)
    joint_stress()
    motion_sheets()
    benchmark_preview()
    print(f"wrote stills to {OUT}")


if __name__ == "__main__":
    main()
