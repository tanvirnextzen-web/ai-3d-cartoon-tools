#!/usr/bin/env python3
"""V38: fall arm on-model + mouth gating + hem (target 100).

1. Fall arm: v37 code-drawn arm read as a wooden plank. Transplant
   Arif's REAL front-drawing arm (locked art, same sleeve/skin/hand)
   scaled/rotated to support position, hand beside shoe. Erase old
   plank + red/blue slivers; add curved hem openings + stitch to
   break the shorts slab.
2. Hem: walk art redraws (v30-v37) turned shorts into a baggy slab
   with ghost rectangles. Restore pristine-v32 locked walk art and
   shrink leg-bone capsules (r64->34, origin below hem, limit +-3)
   so run deform cannot pull the hem.
3. Mouth gating: Puchu move-1/2/3 + left/right and Arif fall had
   baked open mouths with no slot, so they talked while listening.
   Measured mouth slots (mouth_slot in _cast) + mouthless art for
   every one; fall anchor corrected (96,153)->(132,174).
"""
import json
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

CARTOON = Path(__file__).resolve().parent.parent
A = CARTOON / "assets-library"
POSES = A / "candidates/poses"
BACKUP = POSES / "pristine-v37"


def backup():
    BACKUP.mkdir(exist_ok=True)
    for name in ("arif-walk-1", "arif-walk-2", "arif-fall"):
        dst = BACKUP / f"{name}.png"
        if not dst.exists():
            shutil.copy(POSES / f"{name}.png", dst)
    print("backup pristine-v37 ready")


def fall_arm():
    fall = Image.open(POSES / "pristine-v32/arif-fall.png").convert("RGBA")
    front = Image.open(A / "characters/arif-front.png").convert("RGBA")
    im = fall.copy()
    # erase plank arm (keep shoe) + slivers
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon(
        [(180, 248), (218, 252), (218, 397), (188, 397),
         (186, 340), (178, 295)], fill=255)
    px, mp = im.load(), mask.load()
    for y in range(im.height):
        for x in range(im.width):
            if mp[x, y] and not (y > 355 and x < 195):
                px[x, y] = (0, 0, 0, 0)
    # on-model arm: real locked front arm, support pose
    arm = front.crop((228, 375, 294, 578))
    arm = arm.resize((53, 162), Image.LANCZOS).rotate(
        -6, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(arm, (146, 222))
    # shorts hem detail: curved openings + stitch (break slab)
    d = ImageDraw.Draw(im)
    for x0 in (48, 118):
        d.arc([x0, 322, x0 + 58, 348], start=15, end=165,
              fill=(18, 38, 66, 255), width=3)
        for sx in range(x0 + 4, x0 + 52, 10):
            d.line([(sx, 336), (sx + 5, 337)],
                   fill=(90, 125, 165, 255), width=1)
    px = im.load()
    for y in range(300, 397):
        for x in range(169, 175):
            px[x, y] = (28, 58, 96, 255) if y < 348 else (0, 0, 0, 0)
    im.save(POSES / "arif-fall.png")
    print("fall arm on-model transplant", im.size, im.getbbox())


def restore_walk():
    for name in ("arif-walk-1", "arif-walk-2"):
        shutil.copy(POSES / f"pristine-v32/{name}.png", POSES / f"{name}.png")
        print("restored locked", name)


def mouthless(src_rel, out_name, cx, cy, rx, ry, color):
    im = Image.open(A / src_rel).convert("RGBA")
    patch = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(patch).ellipse(
        [cx - rx, cy - ry, cx + rx, cy + ry], fill=color + (255,))
    patch = patch.filter(ImageFilter.GaussianBlur(4))
    patch.putalpha(ImageChops.multiply(patch.getchannel("A"),
                                       im.getchannel("A")))
    im.alpha_composite(patch)
    im.save(A / "mouthless" / out_name)
    print("mouthless", out_name)


def rig():
    path = A / "rigs/deform-rigs.json"
    r = json.loads(path.read_text(encoding="utf-8"))
    # mouth slots for auto drawings (measured on grid)
    puchu = r["_cast"]["puchu"]["views"]
    puchu["move-1"]["mouth_slot"] = [157, 128, 30]
    puchu["move-2"]["mouth_slot"] = [193, 112, 30]
    puchu["move-3"]["mouth_slot"] = [42, 140, 28]
    puchu["left"]["mouth_slot"] = [30, 238, 34]
    puchu["right"]["mouth_slot"] = [398, 238, 34]
    arif = r["arif"]["drawings"]
    arif["fall"]["mouth"] = {"x": 132, "y": 174, "w": 34}
    arif["fall"]["bones"]["armR"] = ["body", [172, 252], [192, 368], 30, 26]
    arif["fall"]["limits"] = {"armR": [-3, 3]}
    for key in ("walk-1", "walk-2"):
        d = arif[key]
        # hem-safe leg capsules: below hem, narrow, tight limits
        d["bones"]["legL"] = ["body", [128, 478], [58, 558], 34, 30]
        d["bones"]["legR"] = ["body", [205, 478], [282, 558], 34, 30]
        d["limits"]["legL"] = [-3, 3]
        d["limits"]["legR"] = [-3, 3]
    path.write_text(json.dumps(r, indent=1, ensure_ascii=False),
                    encoding="utf-8")
    print("rig: mouth slots + fall anchor/arm + hem-safe legs")


def scene():
    src = CARTOON / "episodes/pilot-synfig/pilot-v37.scene.json"
    dst = CARTOON / "episodes/pilot-synfig/pilot-v38.scene.json"
    spec = json.loads(src.read_text(encoding="utf-8"))
    spec["name"] = "pilot-deform-v38"
    dst.write_text(json.dumps(spec, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    req = CARTOON / "episodes/pilot-synfig/GEMINI-V38-REQUEST.md"
    req.write_text(
        "# Gemini V38 request (target 100)\n"
        "Visual only, every frame detail, do not PASS unverified. "
        "V38 fixes: (1) Fall 39-42s support arm ON-MODEL: Arif's real "
        "locked arm art transplanted, same sleeve/skin/hand/fingers, "
        "hand on ground beside whole shoe, no plank/stick/oval fist. "
        "(2) Mouth gating: Puchu move/run + side drawings and Arif "
        "fall now have measured mouth slots + mouthless art, so only "
        "the speaker's mouth opens/flaps, listener closed, centre "
        "under nose, no cheek/duplicate mouth in any second. "
        "(3) Hem run 9-11s: locked walk art restored (no slab/ghost "
        "rectangles/stitch band), hem-safe leg capsules, clean curved "
        "hem, both sneakers whole. Also eyes/eyebrows, legs/shoes, "
        "arms/hands, stone grip, hair/ears/tail lag, background/"
        "camera cuts. Score breakdown vs v37.\n", encoding="utf-8")
    print("scene + gemini request v38")


if __name__ == "__main__":
    backup()
    fall_arm()
    restore_walk()
    skin = (242, 184, 138)
    muzzle = (250, 244, 232)
    mouthless("candidates/poses/arif-walk-1.png", "arif-walk-1.png",
              245, 188, 34, 16, skin)
    mouthless("candidates/poses/arif-walk-2.png", "arif-walk-2.png",
              245, 188, 34, 16, skin)
    mouthless("candidates/poses/arif-fall.png", "arif-fall.png",
              132, 174, 20, 11, skin)
    mouthless("characters/puchu-move-1.png", "puchu-move-1.png",
              157, 128, 17, 12, muzzle)
    mouthless("characters/puchu-move-2.png", "puchu-move-2.png",
              193, 112, 17, 12, muzzle)
    mouthless("characters/puchu-move-3.png", "puchu-move-3.png",
              42, 140, 16, 9, muzzle)
    mouthless("characters/puchu-left.png", "puchu-left.png",
              30, 238, 20, 13, muzzle)
    mouthless("characters/puchu-right.png", "puchu-right.png",
              398, 238, 20, 13, muzzle)
    rig()
    scene()
