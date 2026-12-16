#!/usr/bin/env python3
"""V36: rollback v35 patches, clean fall / arm / shoe (no patch rectangles).

V35 redraws made things worse in frame check: fall got a cream shirt
rectangle + leg-like support arm, stone fingers became a paddle, run
back shoe stayed a shard. V36 rolls ALL v35 art/scene changes back to
pristine-v34, then cleans only three things, patch-free:

1. Arm: run cycle drops the bad walk-3/walk-opp drawings (rectangular
   pump arm, detached far fist) - cycle is walk-1/walk-2, whose arms
   are the locked-art arms (back arm down, front arm bent, fist clear).
2. Shoe: walk-1/walk-2 shoes are whole sneakers; leg/arm bone limits
   tightened (leg +-6, arm +-8, pose offsets removed) so deform swing
   cannot drag a shoe into a shard.
3. Fall: support arm redrawn tapered/bent under the ORIGINAL sleeve
   (no sleeve/shirt patch), flat hand beside the shoe, both shoes
   whole. Stone fingers back to v34 size.
"""
import importlib.util
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

CARTOON = Path(__file__).resolve().parent.parent
A = CARTOON / "assets-library"
POSES = A / "candidates/poses"
BACKUP = POSES / "pristine-v34"
spec = importlib.util.spec_from_file_location(
    "v30", CARTOON / "tools/make-v30-redraw.py")
v30 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v30)


def rollback():
    for name in ("arif-walk-1", "arif-walk-2", "arif-walk-3",
                 "arif-walk-opp", "arif-fall"):
        shutil.copy(BACKUP / f"{name}.png", POSES / f"{name}.png")
    for f in ("prop-stone.png", "prop-stone-fingers.png"):
        shutil.copy(BACKUP / f, A / "props" / f)
    print("rolled back v35 art to pristine-v34")


def fall():
    src = Image.open(BACKUP / "arif-fall.png").convert("RGBA")
    im = src.copy()
    # erase old rectangular support arm below the original sleeve only
    im = v30.erase(im, [(165, 288), (218, 295), (218, 397),
                        (180, 397), (175, 355), (162, 315)])
    # restore shorts + right shoe bits the erase touched (feathered)
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon([(120, 315), (175, 320), (180, 397),
                               (125, 397)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.5))
    piece = Image.new("RGBA", im.size, (0, 0, 0, 0))
    piece.paste(src, (0, 0), m)
    im.alpha_composite(piece)
    lay, d = v30.layer(im.size)
    # tapered bent support arm, round elbow, under original sleeve
    v30.limb(d, [(172, 285), (198, 325), (194, 366)], [28, 24, 20])
    # flat hand on ground beside shoe, finger grooves (no spread rects)
    SS = v30.SS
    d.ellipse([180 * SS, 368 * SS, 214 * SS, 390 * SS],
              fill=v30.SKIN, outline=v30.OUT, width=3 * SS // 2)
    for fx in (188, 198, 208):
        d.line(v30.P([(fx, 372), (fx - 2, 388)]),
               fill=v30.SKIN_SH, width=2 * SS)
    d.arc([178 * SS, 368 * SS, 198 * SS, 390 * SS],
          start=300, end=80, fill=v30.SKIN_SH, width=2 * SS)
    im = v30.finish(im, lay)
    im.save(POSES / "arif-fall.png")
    print("wrote clean fall", im.size, im.getbbox())


def rig():
    path = A / "rigs/deform-rigs.json"
    r = json.loads(path.read_text(encoding="utf-8"))
    arif = r["arif"]
    arif["cycles"] = {"walk": ["walk-1", "walk-2", "walk-1", "walk-2"],
                      "run": ["walk-1", "walk-2", "walk-1", "walk-2"]}
    # _cast cycles override hand cycles in deform_autorig.library()
    r["_cast"]["arif"]["cycles"] = dict(arif["cycles"])
    for key in ("walk-1", "walk-2"):
        d = arif["drawings"][key]
        d["limits"] = {"legL": [-4, 4], "legR": [-4, 4],
                       "armL": [-8, 8], "armR": [-8, 8]}
        d.pop("pose", None)
        # leg bones end AT the shoe, wide capsule: shoe inside the
        # capsule moves rigidly instead of collapsing to a shard
        d["bones"]["legL"] = ["body", [145, 460], [58, 558], 64, 58]
        d["bones"]["legR"] = ["body", [190, 460], [282, 558], 64, 58]
    fall_d = arif["drawings"]["fall"]
    fall_d["bones"]["armR"] = ["body", [172, 285], [194, 366], 26, 22]
    fall_d["limits"] = {"armR": [-5, 5]}
    path.write_text(json.dumps(r, indent=1, ensure_ascii=False),
                    encoding="utf-8")
    print("rig: cycle walk-1/walk-2, tight limits, fall arm bone")


def scene():
    src = CARTOON / "episodes/pilot-synfig/pilot-v34.scene.json"
    dst = CARTOON / "episodes/pilot-synfig/pilot-v36.scene.json"
    spec_j = json.loads(src.read_text(encoding="utf-8"))
    spec_j["name"] = "pilot-deform-v36"   # v34 stone size/attach kept
    dst.write_text(json.dumps(spec_j, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    req = CARTOON / "episodes/pilot-synfig/GEMINI-V36-REQUEST.md"
    req.write_text(
        "# Gemini V36 request (target 100)\n"
        "Visual only, every frame detail, do not PASS unverified. "
        "V36 = v35 patches ROLLED BACK + clean fall/arm/shoe. Verify: "
        "(1) Arm 9-11s: locked-art arms only, back arm down fist clear, "
        "front arm bent fist clear right, NO rectangular pump arm / "
        "detached fist / patch rectangle. (2) Shoe 9-11s: both "
        "sneakers WHOLE every run frame (toe cap/laces/sole), no shard/"
        "block/tiny shoe. (3) Fall 39-42s: tapered bent support arm "
        "under sleeve to flat hand on ground beside shoe, NO cream/"
        "shirt rectangle, both shoes whole, dazed facepalm. "
        "(4) Stone 17.5-21.5s back to v34 finger size, no paddle hand. "
        "Also lips/mouth centre, listener closed, eyes/eyebrows, "
        "background/camera, Puchu run, secondary lag. "
        "Score breakdown vs v35 and v34.\n", encoding="utf-8")
    print("scene + gemini request v36")


if __name__ == "__main__":
    rollback()
    fall()
    rig()
    scene()
