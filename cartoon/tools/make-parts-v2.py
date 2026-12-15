#!/usr/bin/env python3
"""Clean part art v2 for Arif/Puchu (Gemini pilot feedback fix).

Root cause of ghost limbs in v1: Puchu `body` contained both front
legs + paws baked in, Arif `torso` contained sleeve/arm stubs and
shorts, `upperArm` was only a sleeve triangle, Puchu `head` contained
chest + a paw, ears were duplicated over the head art. Rotating the
separate limb parts therefore revealed a second baked copy.

v2 cuts each part tight to its own anatomy from the locked front
pose, paints rotation-invariant joint caps (discs centred on the
pivot, under the part art), gives Puchu a legless belly body and
Arif a sleeveless torso, and generates expression face overlays
(mouth/brow/eye switches) over a mouthless head base.

Outputs:
  assets-library/parts-v2/{arif,puchu}/<part>.png   (full sprite size)
  assets-library/parts-v2/anchors.json
  assets-library/face-v2/{char}-{expr}.png          (full sprite size)
  assets-library/props/prop-stone.png, prop-contact-shadow.png
"""
import json
import os
from pathlib import Path

os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

CARTOON = Path(__file__).resolve().parent.parent
ASSETS = CARTOON / "assets-library"
OUT = ASSETS / "parts-v2"
FACE = ASSETS / "face-v2"

SKIN = (238, 166, 116, 255)
SKIN_D = (214, 138, 90, 255)
CORAL = (240, 110, 88, 255)
SHORTS = (52, 82, 112, 255)
FUR = (242, 156, 62, 255)
FUR_D = (214, 118, 44, 255)
CREAM = (255, 244, 226, 255)
OUTLINE = (74, 44, 32, 255)


def cut(src, poly, caps=(), erase=(), paint=None):
    """Mask src by polygon; caps = [(cx,cy,r,color)] drawn UNDER art;
    erase = [(bbox)] cleared after; paint = fn(draw) drawn OVER."""
    im = Image.new("RGBA", src.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx, cy, r, col in caps:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    mask = Image.new("L", src.size, 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    part = Image.composite(src, Image.new("RGBA", src.size, (0, 0, 0, 0)),
                           mask)
    im.alpha_composite(part)
    d = ImageDraw.Draw(im)
    for box in erase:
        d.rectangle(box, fill=(0, 0, 0, 0))
    if paint:
        paint(d)
    return im


def mirror_poly(poly, w):
    return [(w - x, y) for x, y in poly]


# ---------------------------------------------------------------- Arif
def build_arif(src):
    W, H = src.size  # 297x697
    parts = {}

    def neck(d):
        d.polygon([(126, 268), (172, 268), (170, 312), (128, 312)],
                  fill=SKIN)

    # head: full head, no chest/paw; mouth erased (face overlays draw it)
    def head_paint(d):
        d.ellipse([104, 222, 194, 270], fill=(240, 170, 120, 255))
        d.ellipse([112, 228, 186, 264], fill=(244, 178, 128, 255))
    parts["head"] = cut(src, [(0, 0), (W, 0), (W, 292), (0, 292)],
                        paint=lambda d: (neck(d), head_paint(d)))
    # torso: shirt only, no sleeves/arms, waistband only (no shorts legs)
    def torso_paint(d):
        neck(d)
        # shoulder caps in shirt colour so raised arms keep a socket
        for cx in (70, 228):
            d.ellipse([cx - 30, 318, cx + 30, 378], fill=CORAL)
        # shorts centre panel: fills crotch gap between leg parts
        d.polygon([(92, 488), (206, 488), (198, 566), (100, 566)],
                  fill=SHORTS)
    parts["torso"] = cut(
        src, [(62, 292), (236, 292), (244, 380), (238, 512), (60, 512),
              (54, 380)],
        caps=[(104, 508, 34, SHORTS), (194, 508, 34, SHORTS)],
        paint=torso_paint)
    # arms: upper = sleeve + upper arm, lower = forearm, hand
    upper_l = [(34, 330), (96, 322), (92, 408), (58, 420), (52, 462),
               (24, 462), (22, 402), (30, 360)]
    lower_l = [(20, 420), (56, 420), (54, 512), (18, 512)]
    hand_l = [(6, 492), (56, 492), (54, 552), (10, 552)]
    for side, poly, caps in (
            ("L", upper_l, [(70, 348, 30, CORAL), (38, 448, 19, SKIN)]),
            ("R", mirror_poly(upper_l, W),
             [(W - 70, 348, 30, CORAL), (W - 38, 448, 19, SKIN)])):
        parts[f"upperArm{side}"] = cut(src, poly, caps=caps)
    for side, poly, caps in (
            ("L", lower_l, [(38, 448, 19, SKIN), (36, 502, 17, SKIN)]),
            ("R", mirror_poly(lower_l, W),
             [(W - 38, 448, 19, SKIN), (W - 36, 502, 17, SKIN)])):
        parts[f"lowerArm{side}"] = cut(src, poly, caps=caps)
    for side, poly in (("L", hand_l), ("R", mirror_poly(hand_l, W))):
        cx = 36 if side == "L" else W - 36
        parts[f"hand{side}"] = cut(src, poly, caps=[(cx, 502, 17, SKIN)])
    # legs: upper = shorts leg, lower = shin+sock, foot = shoe
    uleg_l = [(58, 492), (150, 492), (146, 606), (62, 606)]
    lleg_l = [(78, 580), (142, 580), (140, 668), (80, 668)]
    foot_l = [(48, 638), (148, 638), (148, H), (48, H)]
    for side, poly in (("L", uleg_l), ("R", mirror_poly(uleg_l, W))):
        cx = 104 if side == "L" else W - 104
        parts[f"upperLeg{side}"] = cut(
            src, poly, caps=[(cx, 508, 34, SHORTS), (cx + 6, 592, 24, SHORTS)])
    for side, poly in (("L", lleg_l), ("R", mirror_poly(lleg_l, W))):
        cx = 110 if side == "L" else W - 110
        parts[f"lowerLeg{side}"] = cut(
            src, poly, caps=[(cx, 652, 20, SKIN)])
    for side, poly in (("L", foot_l), ("R", mirror_poly(foot_l, W))):
        cx = 110 if side == "L" else W - 110
        parts[f"foot{side}"] = cut(src, poly, caps=[(cx, 652, 22, SKIN)])
    return parts


ARIF_RIG = {
    "size": [297, 697],
    "parts": {
        "torso": {"pivot": [0.502, 0.72], "parent": None, "z": 3},
        "head": {"pivot": [0.502, 0.42], "parent": "torso", "z": 6},
        "upperArmL": {"pivot": [70 / 297, 348 / 697], "parent": "torso", "z": 4},
        "lowerArmL": {"pivot": [38 / 297, 448 / 697], "parent": "upperArmL", "z": 4},
        "handL": {"pivot": [36 / 297, 502 / 697], "parent": "lowerArmL", "z": 5},
        "upperArmR": {"pivot": [227 / 297, 348 / 697], "parent": "torso", "z": 4},
        "lowerArmR": {"pivot": [259 / 297, 448 / 697], "parent": "upperArmR", "z": 4},
        "handR": {"pivot": [261 / 297, 502 / 697], "parent": "lowerArmR", "z": 5},
        "upperLegL": {"pivot": [104 / 297, 508 / 697], "parent": "torso", "z": 2},
        "lowerLegL": {"pivot": [110 / 297, 592 / 697], "parent": "upperLegL", "z": 2},
        "footL": {"pivot": [110 / 297, 652 / 697], "parent": "lowerLegL", "z": 3},
        "upperLegR": {"pivot": [193 / 297, 508 / 697], "parent": "torso", "z": 2},
        "lowerLegR": {"pivot": [187 / 297, 592 / 697], "parent": "upperLegR", "z": 2},
        "footR": {"pivot": [187 / 297, 652 / 697], "parent": "lowerLegR", "z": 3},
    },
}

# --------------------------------------------------------------- Puchu
def build_puchu(src):
    W, H = src.size  # 367x590
    parts = {}

    def head_paint(d):
        # erase baked mouth, keep nose; redraw whiskers over patch
        # v9: warm cream, NOT near-white (255,240,218 read as teeth)
        d.ellipse([122, 226, 246, 292], fill=(248, 224, 192, 255))
        for y0, y1 in ((222, 208), (232, 232), (242, 254)):
            d.line([(96, y0), (150, y1)], fill=OUTLINE, width=2)
            d.line([(272, y0), (218, y1)], fill=OUTLINE, width=2)
    parts["head"] = cut(src, [(0, 0), (W, 0), (W, 304), (0, 304)],
                        paint=head_paint)
    # v9: tint baked near-white muzzle to warm cream (gradient
    # preserved) so no white patch reads as teeth around mouth
    px = parts["head"].load()
    for yy in range(190, 304):
        for xx in range(W):
            r, g, b, a = px[xx, yy]
            if a > 200 and r > 238 and g > 228 and b > 205:
                px[xx, yy] = (min(r, 248), int(g * 0.92),
                              int(b * 0.82), a)
    # body: chest/belly only — NO front legs, NO paws baked in
    def belly(d):
        # repaint only the lower belly where front legs were cut away;
        # upper chest stays original art
        d.polygon([(84, 408), (284, 408), (262, 492), (106, 492)], fill=FUR)
        d.ellipse([110, 372, 258, 512], fill=CREAM)
        d.arc([96, 430, 272, 528], start=20, end=160, fill=OUTLINE, width=4)
        for x in (96, 258):
            d.line([(x, 428), (x + (12 if x < 180 else -12), 458)],
                   fill=FUR_D, width=7)
    parts["body"] = cut(
        src, [(66, 288), (302, 288), (292, 430), (250, 492), (118, 492),
              (76, 430)],
        caps=[(118, 356, 28, FUR), (250, 356, 28, FUR)],
        paint=belly)
    # front legs (the only copy)
    fup_l = [(80, 326), (156, 326), (152, 486), (84, 486)]
    flo_l = [(84, 452), (152, 452), (150, 552), (86, 552)]
    paw_l = [(78, 524), (158, 524), (158, 582), (78, 582)]
    for side, poly, caps in (
            ("L", fup_l, [(118, 356, 34, FUR), (118, 470, 28, FUR)]),
            ("R", mirror_poly(fup_l, W),
             [(W - 118, 356, 34, FUR), (W - 118, 470, 28, FUR)])):
        parts[f"frontUpper{side}"] = cut(src, poly, caps=caps)
    for side, poly, caps in (
            ("L", flo_l, [(118, 470, 28, FUR), (118, 540, 26, CREAM)]),
            ("R", mirror_poly(flo_l, W),
             [(W - 118, 470, 28, FUR), (W - 118, 540, 26, CREAM)])):
        parts[f"frontLower{side}"] = cut(src, poly, caps=caps)
    for side, poly in (("L", paw_l), ("R", mirror_poly(paw_l, W))):
        cx = 118 if side == "L" else W - 118
        parts[f"paw{side}"] = cut(src, poly, caps=[(cx, 540, 26, CREAM)])
    # hind legs + paws, tail
    hind_l = [(14, 392), (104, 392), (100, 562), (18, 562)]
    hpaw_l = [(22, 518), (112, 518), (112, 574), (22, 574)]
    for side, poly in (("L", hind_l), ("R", mirror_poly(hind_l, W))):
        cx = 72 if side == "L" else W - 72
        parts[f"hindLeg{side}"] = cut(
            src, poly, caps=[(cx, 428, 36, FUR), (cx - 6, 540, 28, CREAM)])
    for side, poly in (("L", hpaw_l), ("R", mirror_poly(hpaw_l, W))):
        cx = 66 if side == "L" else W - 66
        parts[f"hindPaw{side}"] = cut(src, poly, caps=[(cx, 540, 28, CREAM)])
    parts["tail"] = cut(src, [(268, 292), (W, 292), (W, 548), (268, 548)],
                        caps=[(292, 520, 30, FUR)])
    return parts


PUCHU_RIG = {
    "size": [367, 590],
    "parts": {
        "body": {"pivot": [0.5, 0.82], "parent": None, "z": 3},
        "tail": {"pivot": [292 / 367, 520 / 590], "parent": "body", "z": 1},
        "head": {"pivot": [0.5, 0.5], "parent": "body", "z": 6},
        "frontUpperL": {"pivot": [118 / 367, 356 / 590], "parent": "body", "z": 4},
        "frontLowerL": {"pivot": [118 / 367, 470 / 590], "parent": "frontUpperL", "z": 4},
        "pawL": {"pivot": [118 / 367, 540 / 590], "parent": "frontLowerL", "z": 5},
        "frontUpperR": {"pivot": [249 / 367, 356 / 590], "parent": "body", "z": 4},
        "frontLowerR": {"pivot": [249 / 367, 470 / 590], "parent": "frontUpperR", "z": 4},
        "pawR": {"pivot": [249 / 367, 540 / 590], "parent": "frontLowerR", "z": 5},
        "hindLegL": {"pivot": [72 / 367, 428 / 590], "parent": "body", "z": 2},
        "hindPawL": {"pivot": [66 / 367, 540 / 590], "parent": "hindLegL", "z": 2},
        "hindLegR": {"pivot": [295 / 367, 428 / 590], "parent": "body", "z": 2},
        "hindPawR": {"pivot": [301 / 367, 540 / 590], "parent": "hindLegR", "z": 2},
    },
}

# ---------------------------------------------------------------- faces
# expr -> (mouth, brows, eyes)
EXPRS = {
    "happy": ("grin", "up", "open"),
    "talk": ("open", "up", "open"),
    "talk2": ("small-open", "up", "open"),
    "laugh": ("laugh", "up", "closed-happy"),
    "shocked": ("o", "up-high", "wide"),
    "confused": ("wavy", "one-up", "open"),
    "sad": ("frown", "sad", "half"),
    "angry": ("grimace", "angry", "half"),
    "sleep": ("small", "flat", "closed"),
    "wince": ("wince", "angry", "closed"),
    "blink": ("smile", "flat", "closed"),
    "neutral": ("smile", "flat", "open"),
}

FACE_GEOM = {
    # mouth centre, mouth w, eyes [(cx,cy,r)], brow y, skin/fur patch
    "arif": {"mouth": (149, 242), "mw": 72, "eyes": [(106, 182, 27),
             (193, 182, 27)], "brow_y": 142, "patch": (242, 182, 130, 255),
             "brow_col": (58, 38, 28, 255)},
    "puchu": {"mouth": (184, 254), "mw": 46, "eyes": [(106, 176, 34),
              (248, 176, 34)], "brow_y": 112, "patch": (243, 176, 104, 255),  # v8 sampled fur
              "brow_col": (150, 84, 40, 255)},
}


def draw_mouth(d, cx, cy, w, kind):
    h = w * 0.55
    dark = (122, 44, 44, 255)
    if kind in ("grin", "laugh", "open"):
        hh = h * (1.15 if kind == "laugh" else 0.9 if kind == "grin" else 0.75)
        d.pieslice([cx - w / 2, cy - hh * 0.55, cx + w / 2, cy + hh],
                   start=0, end=180, fill=dark, outline=OUTLINE, width=3)
        d.rectangle([cx - w / 2 + 4, cy - 2, cx + w / 2 - 4, cy + hh * 0.28],
                    fill=(255, 255, 255, 255))
        d.ellipse([cx - w * 0.26, cy + hh * 0.42, cx + w * 0.26,
                   cy + hh * 0.92], fill=(238, 120, 130, 255))
    elif kind == "small-open":
        d.ellipse([cx - w * 0.3, cy - h * 0.3, cx + w * 0.3, cy + h * 0.55],
                  fill=dark, outline=OUTLINE, width=3)
        d.ellipse([cx - w * 0.16, cy + h * 0.18, cx + w * 0.16,
                   cy + h * 0.5], fill=(238, 120, 130, 255))
    elif kind == "o":
        d.ellipse([cx - w * 0.26, cy - h * 0.55, cx + w * 0.26,
                   cy + h * 0.75], fill=dark, outline=OUTLINE, width=3)
    elif kind == "smile":
        d.arc([cx - w / 2, cy - h * 0.7, cx + w / 2, cy + h * 0.7],
              start=15, end=165, fill=OUTLINE, width=5)
    elif kind in ("cat-open", "cat-laugh"):
        # v8 Puchu: open mouth dark+pink tongue, NO white teeth band
        hh = h * (1.05 if kind == "cat-laugh" else 0.72)
        ww = w * (1.05 if kind == "cat-laugh" else 0.82)
        d.pieslice([cx - ww / 2, cy - hh * 0.5, cx + ww / 2, cy + hh],
                   start=0, end=180, fill=dark, outline=OUTLINE, width=3)
        d.ellipse([cx - ww * 0.24, cy + hh * 0.38, cx + ww * 0.24,
                   cy + hh * 0.9], fill=(238, 120, 130, 255))
    elif kind in ("cat-smile", "cat-laugh-closed", "cat-talk-closed"):
        # v10: Puchu mouth CLOSED in every non-surprise face (Gemini
        # 77: open red mouth read as teeth/grin). Omega cat mouth,
        # wider for happy/laugh, small for talk; no fill, no teeth.
        ww = w * (0.95 if kind == "cat-laugh-closed"
                  else 0.82 if kind == "cat-smile" else 0.55)
        for s in (-1, 1):
            d.arc([cx + s * ww / 2 - ww / 4, cy - h * 0.38,
                   cx + s * ww / 2 + ww / 4, cy + h * 0.38],
                  start=15, end=165, fill=OUTLINE, width=5)
        if kind == "cat-laugh-closed":  # cheek ticks, still closed
            for s in (-1, 1):
                d.arc([cx + s * ww * 0.72 - 9, cy - h * 0.55,
                       cx + s * ww * 0.72 + 9, cy + h * 0.25],
                      start=200 if s < 0 else 340,
                      end=340 if s < 0 else 160,
                      fill=OUTLINE, width=4)
    elif kind == "cat-relaxed":
        # v4 Puchu neutral: small relaxed omega mouth, no teeth,
        # narrower + thinner than the old tense grin-arc
        ww = w * 0.62
        for s in (-1, 1):
            d.arc([cx + s * ww / 2 - ww / 4, cy - h * 0.34,
                   cx + s * ww / 2 + ww / 4, cy + h * 0.34],
                  start=15, end=165, fill=OUTLINE, width=4)
    elif kind == "small":
        d.arc([cx - w * 0.3, cy - h * 0.4, cx + w * 0.3, cy + h * 0.4],
              start=20, end=160, fill=OUTLINE, width=4)
    elif kind == "frown":
        d.arc([cx - w * 0.42, cy - h * 0.1, cx + w * 0.42, cy + h * 1.1],
              start=200, end=340, fill=OUTLINE, width=5)
    elif kind == "wavy":
        pts = [(cx - w / 2 + i * w / 8, cy + (6 if i % 2 else -6))
               for i in range(9)]
        d.line(pts, fill=OUTLINE, width=5, joint="curve")
    elif kind in ("grimace", "wince"):
        d.rounded_rectangle([cx - w / 2, cy - h * 0.32, cx + w / 2,
                             cy + h * 0.42], radius=8,
                            fill=(255, 255, 255, 255), outline=OUTLINE,
                            width=3)
        for i in range(1, 4):
            x = cx - w / 2 + i * w / 4
            d.line([(x, cy - h * 0.3), (x, cy + h * 0.4)],
                   fill=OUTLINE, width=2)
        d.line([(cx - w / 2, cy + h * 0.05), (cx + w / 2, cy + h * 0.05)],
               fill=OUTLINE, width=2)


def draw_face(char, expr, size):
    mouth, brows, eyes = EXPRS[expr]
    # v10: Puchu mouth closed in ALL non-surprise faces; only
    # shocked keeps the small open o (surprise). No open red mouth.
    if char == "puchu":
        mouth = {"neutral": "cat-relaxed", "blink": "cat-relaxed",
                 "happy": "cat-smile", "laugh": "cat-laugh-closed",
                 "talk": "cat-talk-closed", "talk2": "cat-relaxed",
                 "confused": "cat-relaxed", "angry": "frown",
                 "wince": "frown", "sad": "frown",
                 "sleep": "small", "shocked": "o"}[expr]
    g = FACE_GEOM[char]
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # eyes
    for i, (ex, ey, r) in enumerate(g["eyes"]):
        if eyes in ("closed", "closed-happy", "half"):
            d.ellipse([ex - r * 1.12, ey - r - 6, ex + r * 1.12, ey + r + 6],  # v8 patch covers eye, fur-matched
                      fill=g["patch"])
            if eyes == "closed-happy":
                d.arc([ex - r * 0.8, ey - r * 0.2, ex + r * 0.8,
                       ey + r * 1.1], start=200, end=340,
                      fill=OUTLINE, width=6)
            elif eyes == "closed":
                d.arc([ex - r * 0.8, ey - r * 0.9, ex + r * 0.8,
                       ey + r * 0.5], start=20, end=160,
                      fill=OUTLINE, width=6)
            else:  # half: lid over top half
                d.pieslice([ex - r - 4, ey - r - 4, ex + r + 4, ey + r + 4],
                           start=180, end=360, fill=g["patch"])
                d.line([(ex - r, ey), (ex + r, ey)], fill=OUTLINE, width=4)
        elif eyes == "wide":
            d.ellipse([ex - r * 0.62, ey - r * 0.78, ex + r * 0.62,
                       ey + r * 0.78], fill=(40, 26, 20, 255))
            d.ellipse([ex - r * 0.3, ey - r * 0.55, ex + r * 0.05,
                       ey - r * 0.2], fill=(255, 255, 255, 255))
    # brows (drawn thick over baked brows)
    by = g["brow_y"]
    for i, (ex, ey, r) in enumerate(g["eyes"]):
        s = -1 if i == 0 else 1
        lift = {"up": 0, "up-high": -14, "flat": 6, "one-up": -12 if i == 0 else 4,
                "sad": 2, "angry": 10}[brows]
        inner_dy = {"sad": -12, "angry": 14}.get(brows, 0)
        x0, x1 = ex - r * 0.95, ex + r * 0.95
        y_outer = by + lift + (0 if brows != "angry" else -8)
        y_inner = by + lift + inner_dy
        pts = [(x0, y_inner if s < 0 else y_outer),
               (ex, by + lift - 6),
               (x1, y_outer if s < 0 else y_inner)]
        # cover baked brow first
        d.line([(x0, by + 2), (ex, by - 4), (x1, by + 2)],
               fill=g["patch"], width=13, joint="curve")
        d.line(pts, fill=g["brow_col"], width=9, joint="curve")
    draw_mouth(d, g["mouth"][0], g["mouth"][1], g["mw"], mouth)
    return im


def make_props():
    # grey stone with highlight + outline
    im = Image.new("RGBA", (160, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(18, 88), (34, 40), (78, 18), (124, 30), (146, 72),
               (128, 100), (52, 106)], fill=(148, 152, 158, 255),
              outline=(70, 74, 82, 255), width=5)
    d.polygon([(34, 40), (78, 18), (96, 52), (52, 74)],
              fill=(178, 182, 188, 255))
    d.line([(96, 52), (128, 100)], fill=(110, 114, 122, 255), width=4)
    im.save(ASSETS / "props" / "prop-stone.png")
    # soft contact shadow ellipse
    sh = Image.new("RGBA", (320, 90), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([8, 8, 312, 82], fill=(40, 26, 16, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    sh.save(ASSETS / "props" / "prop-contact-shadow.png")


def main():
    rigs = {}
    for char, builder, rig in (("arif", build_arif, ARIF_RIG),
                               ("puchu", build_puchu, PUCHU_RIG)):
        src = Image.open(ASSETS / "characters" / f"{char}-front.png"
                         ).convert("RGBA")
        parts = builder(src)
        out = OUT / char
        out.mkdir(parents=True, exist_ok=True)
        for name, im in parts.items():
            im.save(out / f"{name}.png")
        rigs[char] = rig
        FACE.mkdir(parents=True, exist_ok=True)
        for expr in EXPRS:
            draw_face(char, expr, src.size).save(FACE / f"{char}-{expr}.png")
        print(char, sorted(parts))
    (OUT / "anchors.json").write_text(json.dumps(rigs, indent=1))
    make_props()
    print("parts-v2 + face-v2 + stone/shadow props done")


if __name__ == "__main__":
    main()
