#!/usr/bin/env python3
"""V30 redraws (Gemini v29 flaws): stubby arm, shoe, fall hem, stone.

1. arif-walk-opp: far arm was a cut stump at the sleeve, a detached
   shoe shard floated left of the legs, shorts hem had a triangular
   fin, near shoe heel was a white shard, far shoe toe was cropped.
   Redraw full far arm swinging back (fist clear of torso), sleeve +
   fist outline on the near pump arm, clean hem, whole shoes.
2. arif-fall (new drawing from confused): support arm was stubby
   behind the back, one shoe a sliver, shorts hem a diagonal wedge.
   Redraw arm braced to the ground, both shoes whole, hem band clean.
3. prop-stone: flat grey diamond -> rounded shaded stone w/ speckles.

All drawing at 4x supersample, colours sampled from the locked art.
Idempotent: fall/stone regenerate from source; walk-opp patch redraws
the same shapes over itself.
"""
from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path
import random

CARTOON = Path(__file__).resolve().parent.parent
A = CARTOON / "assets-library"
SS = 4
SKIN = (232, 168, 118, 255)
SKIN_SH = (198, 128, 82, 255)
OUT = (74, 44, 34, 255)
CORAL = (242, 118, 92, 255)
CORAL_SH = (214, 92, 72, 255)
NAVY = (38, 72, 110, 255)
NAVY_SH = (28, 54, 86, 255)
SHOE = (66, 128, 196, 255)
SHOE_SH = (44, 96, 160, 255)
WHITE = (246, 246, 242, 255)


def layer(size):
    im = Image.new("RGBA", (size[0] * SS, size[1] * SS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def P(pts):
    return [(x * SS, y * SS) for x, y in pts]


def poly(d, pts, fill, outline=OUT, w=3):
    d.polygon(P(pts), fill=fill)
    d.line(P(pts + [pts[0]]), fill=outline, width=w * SS // 2, joint="curve")


def smooth(pts, it=3):
    for _ in range(it):
        out=[]
        for a,b in zip(pts, pts[1:]+pts[:1]):
            out += [(a[0]*.75+b[0]*.25, a[1]*.75+b[1]*.25),
                    (a[0]*.25+b[0]*.75, a[1]*.25+b[1]*.75)]
        pts=out
    return pts


def rpoly(d, pts, fill, outline=OUT, w=3):
    pts=smooth(pts)
    d.polygon(P(pts), fill=fill)
    d.line(P(pts+[pts[0]]), fill=outline, width=w*SS//2, joint="curve")


def limb(d, pts, widths, fill=SKIN):
    """Tapered limb: thick polyline segments + round joints, outlined."""
    for (x0, y0), (x1, y1), w0, w1 in zip(pts, pts[1:], widths, widths[1:]):
        d.line(P([(x0, y0), (x1, y1)]), fill=OUT, width=int(max(w0, w1) * SS) + 5)
    for (x, y), w in zip(pts, widths):
        r = w * SS / 2 + 2
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=OUT)
    for (x0, y0), (x1, y1), w0, w1 in zip(pts, pts[1:], widths, widths[1:]):
        d.line(P([(x0, y0), (x1, y1)]), fill=fill, width=int(min(w0, w1) * SS))
    for (x, y), w in zip(pts, widths):
        r = w * SS / 2
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=fill)
    # shade underside
    sh = [(x + 3, y + w * 0.28) for (x, y), w in zip(pts, widths)]
    d.line(P(sh), fill=SKIN_SH, width=3 * SS, joint="curve")


def fist(d, cx, cy, r=17):
    d.ellipse([(cx - r) * SS, (cy - r * 0.88) * SS,
               (cx + r) * SS, (cy + r * 0.88) * SS], fill=SKIN, outline=OUT,
              width=3 * SS // 2)
    for i, dx in enumerate((-0.45, -0.05, 0.35)):
        x = cx + dx * r
        d.arc([(x - r * 0.34) * SS, (cy - r * 0.72) * SS,
               (x + r * 0.34) * SS, (cy + r * 0.1) * SS],
              start=300, end=120, fill=SKIN_SH, width=2 * SS)
    d.arc([(cx - r * 0.9) * SS, (cy - r * 0.2) * SS,
           (cx - r * 0.1) * SS, (cy + r * 0.75) * SS],
          start=90, end=300, fill=SKIN_SH, width=2 * SS)


def shoe(d, pts, toe):
    """Whole sneaker from outline pts; toe = (x,y) of toe cap centre."""
    poly(d, pts, SHOE, w=3)
    # sole band along the bottom edge
    sole = pts[-3:] + [(pts[-1][0], pts[-1][1] - 9), (pts[-3][0], pts[-3][1] - 9)]
    poly(d, sole, WHITE, w=2)
    tx, ty = toe
    d.ellipse([(tx - 16) * SS, (ty - 13) * SS, (tx + 16) * SS, (ty + 13) * SS],
              fill=WHITE, outline=OUT, width=2 * SS)
    for i in range(3):  # laces
        y = ty - 16 + i * 8
        d.line(P([(tx - 34 + i * 3, y), (tx - 14 + i * 3, y + 3)]),
               fill=WHITE, width=3 * SS)


def finish(base, lay):
    lay = lay.resize(base.size, Image.LANCZOS)
    base.alpha_composite(lay)
    return base


def erase(base, pts):
    m = Image.new("L", base.size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    a = base.getchannel("A")
    from PIL import ImageChops
    base.putalpha(ImageChops.subtract(a, m))
    return base


def transplant(base, src_path, poly_pts, pivot, deg, dx=0, dy=0, scale=1.0):
    """Cut a locked-art piece (arm/shoe) and paste it transformed."""
    src = Image.open(src_path).convert("RGBA")
    m = Image.new("L", src.size, 0)
    ImageDraw.Draw(m).polygon(poly_pts, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.2))
    piece = Image.new("RGBA", src.size, (0, 0, 0, 0))
    piece.paste(src, (0, 0), m)
    if scale != 1.0:
        piece = piece.resize((int(src.width * scale), int(src.height * scale)),
                             Image.LANCZOS)
        pivot = (pivot[0] * scale, pivot[1] * scale)
    piece = piece.rotate(deg, center=pivot, resample=Image.BICUBIC)
    canvas = Image.new("RGBA", base.size, (0, 0, 0, 0))
    # pivot in piece coords must land at pivot+dx,dy in base coords
    canvas.alpha_composite(piece, (int(dx), int(dy)))
    base.alpha_composite(canvas)
    return base


# ---------------- 1. walk-opp ----------------
def walk_opp():
    src = A / "candidates/poses/arif-walk-opp.png"
    walk3 = A / "candidates/poses/arif-walk-3.png"
    im = Image.open(src).convert("RGBA")
    # detached shoe shard + shorts fin + stubby far-arm stump
    im = erase(im, [(0, 468), (52, 468), (52, 560), (0, 560)])
    im = erase(im, [(58, 408), (104, 408), (104, 462), (70, 452), (58, 436)])
    im = erase(im, [(38, 262), (88, 262), (88, 330), (44, 326)])
    # far arm transplanted whole from walk-3 near arm (sleeve+fist),
    # swung back behind the torso
    im = transplant(im, walk3,
                    [(58, 238), (108, 252), (92, 330), (70, 402), (24, 402),
                     (30, 322), (44, 272)],
                    pivot=(80, 270), deg=14, dx=-8, dy=2)
    lay, d = layer(im.size)
    # shirt/shorts gap patches where the stump/fin were erased
    rpoly(d, [(82, 256), (118, 252), (120, 302), (88, 306)], CORAL)
    rpoly(d, [(94, 432), (124, 430), (126, 460), (100, 462)], NAVY)
    # near pump fist outlined, clear of the belly
    fist(d, 196, 316, 16)
    d.line(P([(112, 292), (168, 306)]), fill=OUT, width=2 * SS)
    d.line(P([(116, 326), (172, 330)]), fill=SKIN_SH, width=3 * SS)
    # hem edge where the fin was erased
    d.line(P(smooth([(100, 420), (104, 448), (122, 458)], 2)),
           fill=NAVY_SH, width=4 * SS)
    im = finish(im, lay)
    # whole shoes transplanted from walk-3 (back shoe -> near,
    # front shoe -> far toe), replacing shard/cropped shoes
    im = erase(im, [(62, 498), (160, 498), (160, 589), (62, 589)])
    im = transplant(im, walk3,
                    [(0, 492), (58, 488), (86, 512), (88, 560), (60, 584),
                     (8, 578), (0, 540)],
                    pivot=(44, 520), deg=8, dx=68, dy=18)
    im = erase(im, [(150, 562), (262, 540), (262, 589), (150, 589)])
    im = transplant(im, walk3,
                    [(196, 500), (262, 496), (330, 516), (338, 556),
                     (300, 584), (214, 580), (196, 544)],
                    pivot=(260, 540), deg=10, dx=5, dy=119, scale=0.82)
    im.save(src)
    print("wrote", src)


# ---------------- 2. fall drawing ----------------
def fall():
    src = A / "expressions/arif-confused.png"
    front = A / "characters/arif-front.png"
    out = A / "candidates/poses/arif-fall.png"
    im = Image.open(src).convert("RGBA")
    # stubby arm behind back + shoe sliver
    im = erase(im, [(156, 248), (196, 248), (196, 330), (160, 322)])
    im = erase(im, [(0, 330), (58, 330), (58, 397), (0, 397)])
    # whole shoes transplanted from front drawing, behind the knees
    im = transplant(im, front,
                    [(58, 636), (128, 636), (138, 672), (128, 696),
                     (62, 696), (52, 668)],
                    pivot=(96, 660), deg=35, dx=-22, dy=-41, scale=0.62)
    im = transplant(im, front,
                    [(164, 636), (236, 636), (244, 672), (232, 696),
                     (170, 696), (160, 668)],
                    pivot=(200, 660), deg=-35, dx=64, dy=-39, scale=0.62)
    # original shorts+knees back over shoe tops (clean hem, real knees)
    im = transplant(im, src,
                    [(52, 306), (182, 306), (186, 350), (170, 392),
                     (60, 392), (50, 350)],
                    pivot=(110, 350), deg=0, dx=0, dy=0)
    # support arm transplanted whole from front armR, braced down
    im = transplant(im, front,
                    [(232, 318), (288, 330), (296, 440), (290, 550),
                     (250, 552), (242, 440), (234, 362)],
                    pivot=(262, 350), deg=-24, dx=18, dy=47, scale=0.58)
    im.save(out)
    print("wrote", out)


# ---------------- 3. stone ----------------
def stone():
    out = A / "props/prop-stone.png"
    W, H = 160, 120
    lay, d = layer((W, H))
    body = [(28, 78), (34, 46), (62, 24), (102, 18), (132, 38),
            (140, 70), (122, 96), (78, 104), (44, 98)]
    rpoly(d, body, (148, 152, 158, 255), outline=(70, 74, 84, 255), w=3)
    poly(d, [(62, 24), (102, 18), (118, 44), (84, 58), (52, 48)],
         (186, 190, 196, 255), outline=(120, 126, 136, 255), w=2)  # top facet
    poly(d, [(84, 58), (118, 44), (140, 70), (122, 96), (92, 92)],
         (124, 130, 140, 255), outline=(96, 102, 114, 255), w=2)   # side shade
    poly(d, [(44, 98), (78, 104), (122, 96), (110, 86), (60, 86)],
         (104, 110, 120, 255), outline=(84, 90, 102, 255), w=2)    # base shade
    d.line(P([(52, 48), (84, 58), (92, 92)]), fill=(96, 102, 114, 255),
           width=2 * SS)
    rnd = random.Random(30)
    for _ in range(38):  # speckles
        x, y = rnd.uniform(40, 128), rnd.uniform(28, 96)
        r = rnd.uniform(0.8, 1.9)
        c = rnd.choice([(170, 174, 180, 200), (110, 116, 126, 200),
                        (200, 204, 210, 180)])
        d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS],
                  fill=c)
    d.arc([44 * SS, 26 * SS, 104 * SS, 62 * SS], start=180, end=320,
          fill=(225, 228, 232, 220), width=4 * SS)  # rim light
    im = lay.resize((W, H), Image.LANCZOS)
    im.save(out)
    print("wrote", out)


if __name__ == "__main__":
    walk_opp()
    fall()
    stone()
