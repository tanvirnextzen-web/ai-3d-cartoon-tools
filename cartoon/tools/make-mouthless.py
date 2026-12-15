#!/usr/bin/env python3
"""Blueprint 1.3 + Gemini P1: mouthless base poses + per-pose anchors.json.

Erases the baked-in mouth by feathered directional inpainting (Laplace
diffusion from the ellipse boundary inward, Telea-style; cv2 absent on
this VM) sampled at rx*1.05 / ry*1.15 so fur/skin gradient continues
across the patch — no flat white blob (Puchu v1 flaw). Phoneme sprite
is then the ONLY mouth (fixes yt03 double-mouth). Writes assets-library/mouthless/<pose>.png and
assets-library/characters/anchors.json (mouthX/mouthY/scale/rot/hand per pose).
Anchors are fractions of each trimmed PNG, visually verified on contact sheet.
Re-run after any expression-sheet regeneration.
"""
import json, statistics
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "assets-library"
OUT = LIB / "mouthless"

# pose -> (source rel path, mouthX, mouthY, scale, rot, handX, handY)
POSES = {
 "arif-front": ("characters/arif-front.png", .50, 0.335, 1.0, 0, .88, .52),
 "arif-angry": ("expressions/arif-angry.png", .52, 0.41, 1.15, -3, .85, .45),
 "arif-confused": ("expressions/arif-confused.png", .44, 0.385, .8, 3, .80, .55),
 "arif-happy": ("expressions/arif-happy.png", .60, 0.36, 1.0, 0, .15, .18),
 "arif-laughing": ("expressions/arif-laughing.png", .62, 0.365, 1.1, -2, .88, .42),
 "arif-shocked": ("expressions/arif-shocked.png", .56, 0.39, .85, 2, .92, .40),
 "puchu-front": ("characters/puchu-front.png", .50, 0.43, 1.0, 0, .78, .72),
 "puchu-angry": ("expressions/puchu-angry.png", .42, 0.4, 1.2, -4, .35, .62),
 "puchu-confused": ("expressions/puchu-confused.png", .38, 0.45, 1.05, 3, .70, .80),
 "puchu-happy": ("expressions/puchu-happy.png", .52, 0.48, 1.0, 0, .18, .45),
 "puchu-laughing": ("expressions/puchu-laughing.png", .68, 0.45, 1.0, -3, .88, .55),
 "puchu-shocked": ("expressions/puchu-shocked.png", .42, 0.47, .7, 0, .75, .85),
 "mitu-front": ("characters/mitu-front.png", .50, 0.285, 0.85, 0, .88, .55),
 "rasel-front": ("characters/rasel-front.png", .50, 0.3, 1.0, 0, .88, .55),
 "rasel-angry": ("candidates/poses/rasel-angry.png", .52, 0.365, 0.90, 0, .88, .42),
 "rasel-confused": ("candidates/poses/rasel-confused.png", .52, 0.370, 0.80, 0, .82, .30),
 "rasel-happy": ("candidates/poses/rasel-happy.png", .52, 0.345, 0.85, 0, .18, .12),
 "rasel-laughing": ("candidates/poses/rasel-laughing.png", .50, 0.330, 0.90, 0, .80, .48),
 "rasel-shocked": ("candidates/poses/rasel-shocked.png", .50, 0.345, 0.70, 0, .78, .32),
 "rasel-teasing": ("candidates/poses/rasel-teasing.png", .42, 0.345, 0.70, 0, .95, .42),
 "karim-chacha-worried": ("candidates/poses/karim-chacha-worried.png", .55, 0.300, 0.75, 0, .88, .62),
 "karim-chacha-front": ("characters/karim-chacha-front.png", .50, 0.255, .9, 0, .90, .62),
 "karim-chacha-angry": ("candidates/poses/karim-chacha-angry.png", .42, 0.270, 0.65, 0, .95, .30),
 "karim-chacha-confused": ("candidates/poses/karim-chacha-confused.png", .55, 0.310, 0.80, 0, .85, .62),
 "karim-chacha-happy": ("candidates/poses/karim-chacha-happy.png", .50, 0.295, 0.60, 0, .95, .48),
 "karim-chacha-laughing": ("candidates/poses/karim-chacha-laughing.png", .52, 0.310, 0.85, 0, .82, .50),
 "karim-chacha-shocked": ("candidates/poses/karim-chacha-shocked.png", .50, 0.295, 0.75, 0, .85, .20),
}
MW = {"mitu": .15, "arif": .17, "puchu": .165, "rasel": .175, "karim-chacha": .155}

def char_of(pose):
    return "karim-chacha" if pose.startswith("karim") else pose.split("-")[0]

def erase(im, cx, cy, mw):
    """Directional feathered inpaint: diffuse boundary colours inward."""
    import numpy as np
    w, h = im.size
    rx, ry = mw * w * 1.05, mw * w * 0.78  # mask; sample ring at rx*1.05/ry*1.15
    arr = np.asarray(im).astype(np.float64)
    yy, xx = np.mgrid[0:h, 0:w]
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    mask = (d <= 1.0) & (arr[:, :, 3] > 200)
    if not mask.any():
        return im
    # crop for speed
    ys, xs = np.where(mask)
    y0, y1 = max(0, ys.min() - 3), min(h, ys.max() + 4)
    x0, x1 = max(0, xs.min() - 3), min(w, xs.max() + 4)
    sub = arr[y0:y1, x0:x1, :3].copy()
    m = mask[y0:y1, x0:x1]
    # Directional feathered fill: skin/fur colour = median of ring sampled
    # at rx*1.05 / ry*1.15 (Gemini P1), filtered to skin-like pixels
    # (rejects dark mouth, shirt, outline), with a soft vertical shade
    # gradient top->bottom so it is not a flat blob.
    import math, statistics
    ring_top, ring_bot, ring_all = [], [], []
    for a in range(0, 360, 4):
        gx = int(cx + math.cos(math.radians(a)) * rx * 1.05)
        gy = int(cy + math.sin(math.radians(a)) * ry * 1.15)
        if 0 <= gx < w and 0 <= gy < h and arr[gy, gx, 3] > 200:
            c = arr[gy, gx, :3]
            if c[0] > 110 and c[0] >= c[1] >= c[2] - 15 and not (c[1] > c[0] + 20):
                ring_all.append(c)
                (ring_top if gy < cy else ring_bot).append(c)
    def med(r, fallback):
        return np.median(np.array(r), axis=0) if len(r) >= 3 else fallback
    base = med(ring_all, np.array([240., 180., 130.]))
    ct, cb = med(ring_top, base), med(ring_bot, base)
    ys2, xs2 = np.where(m)
    for i, j in zip(ys2, xs2):
        k = (y0 + i - (cy - ry)) / max(1.0, 2 * ry)
        sub[i, j] = ct * (1 - k) + cb * k
    # feather: blend by elliptical distance near edge
    dd = d[y0:y1, x0:x1]
    feather = np.clip((1.0 - dd) / 0.35, 0, 1)
    feather = feather * feather * (3 - 2 * feather)
    orig = arr[y0:y1, x0:x1, :3]
    arr[y0:y1, x0:x1, :3] = orig * (1 - feather[..., None]) + sub * feather[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGBA")

EYE_DY = {"mitu": .07, "arif": .08, "puchu": .13, "rasel": .065, "karim-chacha": .07}
EYE_DX = {"mitu": .11, "arif": .075, "puchu": .10, "rasel": .07, "karim-chacha": .06}

def main():
    OUT.mkdir(exist_ok=True)
    anchors = {}
    for pose, (rel, mx, my, scale, rot, hx, hy) in POSES.items():
        src = LIB / rel
        im = Image.open(src).convert("RGBA")
        out = erase(im, mx * im.width, my * im.height, MW[char_of(pose)] * scale)
        out.save(OUT / f"{pose}.png")
        c = char_of(pose)
        anchors[pose] = {"mouthX": mx, "mouthY": my, "scale": scale, "rot": rot,
                         "handX": hx, "handY": hy,
                         "eyeX": [round(mx - EYE_DX[c], 3), round(mx + EYE_DX[c], 3)],
                         "eyeY": round(my - EYE_DY[c], 3),
                         "mouthless": f"mouthless/{pose}.png",
                         "source": rel, "size": list(im.size)}
        print(pose, im.size)
    doc = {"_note": "Per-pose mouth/hand anchors (fractions of trimmed PNG). "
                    "Generated by tools/make-mouthless.py; mouthless/ = baked mouth erased.",
           "poses": anchors}
    (LIB / "characters" / "anchors.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    # contact sheet: original | mouthless side by side, face crop
    from PIL import ImageDraw
    poses = list(POSES)
    cols, cw, chh = 4, 260, 190
    sheet = Image.new("RGB", (cols * cw, ((len(poses) + cols - 1) // cols) * chh), (245, 240, 230))
    dr = ImageDraw.Draw(sheet)
    for i, pose in enumerate(poses):
        rel, mx, my = POSES[pose][0], POSES[pose][1], POSES[pose][2]
        for j, src in enumerate([LIB / rel, OUT / f"{pose}.png"]):
            im = Image.open(src).convert("RGBA")
            box = (int(mx*im.width)-70, int(my*im.height)-70, int(mx*im.width)+70, int(my*im.height)+70)
            crop = im.crop(box).resize((120, 120))
            bg = Image.new("RGBA", (120, 120), (255, 255, 255, 255)); bg.alpha_composite(crop)
            sheet.paste(bg.convert("RGB"), ((i % cols) * cw + j * 125 + 5, (i // cols) * chh + 22))
        dr.text(((i % cols) * cw + 5, (i // cols) * chh + 4), pose, fill=(60, 40, 20))
    sheet.save(OUT / "contact-sheet-mouthless.jpg", quality=88)
    print(f"{len(anchors)} poses -> {OUT} + characters/anchors.json + contact sheet")

if __name__ == "__main__":
    main()
