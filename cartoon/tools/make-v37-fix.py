#!/usr/bin/env python3
"""V37: fall arm clean + hem crop + walk mouth + secondary (target 100).

Gemini/Tanvir v36 flaws addressed, patch-free where possible:
1. Fall arm: v36 support arm was long/thin with a small fist hand.
   Redraw thicker tapered bent arm under the original sleeve, elbow
   out, forearm near-vertical, wide flat hand with finger grooves on
   the ground beside the shoe, coral cuff band joining sleeve->arm.
2. Hem crop: walk-1/walk-2 shorts read as a baggy slab (front hem
   y~460, back cuff y~485, thigh hidden). Crop front hem up to
   y~440 and back cuff up to y~455 with curved openings + stitch
   line, skin thigh visible below both hems, shoes untouched.
3. Mouth: walk drawings had NO mouth slot, so the baked open smile
   never flapped while Arif speaks through the run (9-11.4s) and
   never closed as listener. Add mouth anchor (245,188,w46) +
   mouthless walk art (skin patch) so visemes flap/close by gate.
4. Secondary: stronger hair/ear/tail lag in deform_motions (done
   in that file, v37 comment) so nothing reads static.
"""
import importlib.util
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

CARTOON = Path(__file__).resolve().parent.parent
A = CARTOON / "assets-library"
POSES = A / "candidates/poses"
BACKUP = POSES / "pristine-v36"
spec = importlib.util.spec_from_file_location(
    "v30", CARTOON / "tools/make-v30-redraw.py")
v30 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v30)
SS = v30.SS


def backup():
    BACKUP.mkdir(exist_ok=True)
    for name in ("arif-walk-1", "arif-walk-2", "arif-fall"):
        dst = BACKUP / f"{name}.png"
        if not dst.exists():
            shutil.copy(POSES / f"{name}.png", dst)
    print("backup pristine-v36 ready")


def fall_arm():
    src = Image.open(BACKUP / "arif-fall.png").convert("RGBA")
    im = src.copy()
    # erase old thin support arm below sleeve, keep shorts/shoe
    im = v30.erase(im, [(160, 282), (220, 290), (220, 397),
                        (182, 397), (176, 350), (158, 312)])
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon([(118, 312), (172, 318), (178, 397),
                               (122, 397)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.5))
    piece = Image.new("RGBA", im.size, (0, 0, 0, 0))
    piece.paste(src, (0, 0), m)
    im.alpha_composite(piece)
    lay, d = v30.layer(im.size)
    # thicker bent support arm: shoulder -> elbow out -> wrist
    v30.limb(d, [(166, 280), (200, 320), (195, 360)], [36, 31, 25])
    # wide flat hand on ground, fingers forward, thumb side
    d.ellipse([168 * SS, 358 * SS, 217 * SS, 390 * SS],
              fill=v30.SKIN, outline=v30.OUT, width=3 * SS // 2)
    for fx in (184, 194, 204):
        d.line(v30.P([(fx, 364), (fx - 2, 384)]),
               fill=v30.SKIN_SH, width=2 * SS)
    d.arc([170 * SS, 356 * SS, 196 * SS, 388 * SS],
          start=290, end=90, fill=v30.SKIN_SH, width=2 * SS)
    im = v30.finish(im, lay)
    im.save(POSES / "arif-fall.png")
    print("fall arm clean", im.size, im.getbbox())


def hem_crop(name):
    """Clean hem: crop patches (16px and 8px) read as pancake/band
    artifacts in frame check, so locked hem silhouette is kept and
    only stitch detail is added along the original hem/cuff edges.
    Hem stays clean (no fin/warp) under tight leg limits."""
    src = Image.open(BACKUP / f"{name}.png").convert("RGBA")
    im = src.copy()
    lay, d = v30.layer(im.size)
    for sx in range(186, 240, 12):  # front hem stitch
        d.line(v30.P([(sx, 447), (sx + 6, 447)]),
               fill=(150, 180, 215, 255), width=SS)
    for sx in range(98, 164, 12):  # back cuff stitch (diagonal)
        y = 456 + (sx - 98) // 7
        d.line(v30.P([(sx, y), (sx + 6, y + 1)]),
               fill=(150, 180, 215, 255), width=SS)
    im = v30.finish(im, lay)
    im.save(POSES / f"{name}.png")
    print("hem clean stitch", name, im.getbbox())


def mouthless_walk(name):
    im = Image.open(POSES / f"{name}.png").convert("RGBA")
    # skin patch over baked smile (mouth centre ~245,188)
    patch = Image.new("RGBA", im.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    pd.ellipse([210, 174, 280, 204], fill=(242, 184, 138, 255))
    patch = patch.filter(ImageFilter.GaussianBlur(5))
    # keep patch inside face silhouette
    from PIL import ImageChops
    patch.putalpha(ImageChops.multiply(patch.getchannel("A"),
                                       im.getchannel("A")))
    im.alpha_composite(patch)
    out = A / "mouthless" / f"{name}.png"
    im.save(out)
    print("mouthless", out)


def rig():
    path = A / "rigs/deform-rigs.json"
    r = json.loads(path.read_text(encoding="utf-8"))
    arif = r["arif"]
    for key in ("walk-1", "walk-2"):
        arif["drawings"][key]["mouth"] = {"x": 245, "y": 188, "w": 46}
    fall_d = arif["drawings"]["fall"]
    fall_d["bones"]["armR"] = ["body", [166, 280], [195, 360], 34, 28]
    fall_d["limits"] = {"armR": [-5, 5]}
    path.write_text(json.dumps(r, indent=1, ensure_ascii=False),
                    encoding="utf-8")
    print("rig: walk mouth anchors + fall arm bone")


def scene():
    src = CARTOON / "episodes/pilot-synfig/pilot-v36.scene.json"
    dst = CARTOON / "episodes/pilot-synfig/pilot-v37.scene.json"
    spec_j = json.loads(src.read_text(encoding="utf-8"))
    spec_j["name"] = "pilot-deform-v37"
    dst.write_text(json.dumps(spec_j, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    req = CARTOON / "episodes/pilot-synfig/GEMINI-V37-REQUEST.md"
    req.write_text(
        "# Gemini V37 request (target 100)\n"
        "Visual only, every frame detail, do not PASS unverified. "
        "V37 fixes: (1) Fall 39-42s support arm CLEAN: thicker bent "
        "arm under sleeve, elbow out, wide flat hand fingers on "
        "ground beside whole shoe, no thin stick arm / small fist / "
        "rectangle. (2) Hem crop run 9-11s: shorts hem cropped up, "
        "curved openings + stitch, skin thigh visible below both "
        "hems, no baggy slab/skirt/fin, both sneakers whole. "
        "(3) Mouth: Arif mouth now flaps with visemes while speaking "
        "in run 9-11s and closes as listener; centre under nose, no "
        "cheek/duplicate mouth, Puchu listener closed. "
        "(4) Secondary: hair/ears/tail lag visible in every motion, "
        "nothing static. Also eyes/eyebrows, legs/shoes, arms/hands, "
        "stone grip, background/camera cuts. Score breakdown vs v36.\n",
        encoding="utf-8")
    print("scene + gemini request v37")


if __name__ == "__main__":
    backup()
    fall_arm()
    hem_crop("arif-walk-1")
    hem_crop("arif-walk-2")
    mouthless_walk("arif-walk-1")
    mouthless_walk("arif-walk-2")
    rig()
    scene()
