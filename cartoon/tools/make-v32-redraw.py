#!/usr/bin/env python3
"""V32 redraws (target 100): stubby arm / true opposite / fall sprawl /
hem / stone.

1. arif-walk-opp REBUILT from walk-3 (v31 art was a sleeve stump +
   arm across the belly + detached shoe): far arm full-length swung
   BACK behind the torso (fist clear left), near arm pumped FORWARD
   (elbow down, forearm horizontal, fist clear of belly), far leg
   forward bent, near leg back toe-off, whole shoes, clean two-opening
   shorts hem (no wedge/fin). True opposite phase vs walk-1/2/3.
2. arif-fall REBUILT as a seated ground sprawl: legs spread wide to
   both sides with whole shoes, support arm braced straight down to a
   flat hand on the ground, clean shorts hem. (Motion rot lowered in
   deform_motions so it no longer reads as tilted kneeling.)
3. prop-stone: warmer grey, bigger facets; prop-stone-fingers: skin
   finger curls + thumb overlay shown only while held, so the stone
   reads gripped in the palm, not a blue glove over the hand.
"""
import importlib.util
from pathlib import Path
from PIL import Image, ImageDraw

CARTOON = Path(__file__).resolve().parent.parent
A = CARTOON / "assets-library"
spec = importlib.util.spec_from_file_location(
    "v30", CARTOON / "tools/make-v30-redraw.py")
v30 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v30)
layer, P, poly, rpoly, limb, fist, shoe, finish, erase, transplant = (
    v30.layer, v30.P, v30.poly, v30.rpoly, v30.limb, v30.fist,
    v30.shoe, v30.finish, v30.erase, v30.transplant)
SKIN, SKIN_SH, OUT = v30.SKIN, v30.SKIN_SH, v30.OUT
CORAL, CORAL_SH, NAVY, NAVY_SH, WHITE = (
    v30.CORAL, v30.CORAL_SH, v30.NAVY, v30.NAVY_SH, v30.WHITE)
SS = v30.SS


def walk_opp():
    src = A / "candidates/poses/arif-walk-3.png"
    out = A / "candidates/poses/arif-walk-opp.png"
    im = Image.open(src).convert("RGBA")
    # erase both arms (below head) and everything below the shirt
    im = erase(im, [(10, 245), (120, 245), (100, 410), (10, 410)])
    im = erase(im, [(195, 255), (362, 280), (362, 375), (200, 360)])
    im = erase(im, [(0, 392), (362, 392), (362, 589), (0, 589)])
    lay, d = layer(im.size)
    # far arm swung BACK, full length, fist clear of the torso (left)
    limb(d, [(220, 292), (150, 338), (72, 368)], [34, 31, 27],
         fill=(214, 148, 102, 255))
    fist(d, 56, 374, 20)
    # far leg FORWARD, bent knee
    limb(d, [(202, 448), (256, 490), (290, 536)], [42, 37, 29],
         fill=(214, 148, 102, 255))
    d.line(P([(282, 520), (292, 540)]), fill=WHITE, width=17 * SS)
    pass  # shoe transplanted below
    im = finish(im, lay)
    # torso/shirt back over far-limb roots (locked art, stripe intact)
    im = transplant(im, src,
                    [(78, 240), (242, 240), (246, 398), (84, 398)],
                    pivot=(160, 320), deg=0, dx=0, dy=0)
    lay, d = layer(im.size)
    # near leg BACK, toe-off
    limb(d, [(148, 450), (104, 500), (60, 536)], [45, 39, 30])
    d.line(P([(72, 522), (58, 540)]), fill=WHITE, width=18 * SS)
    pass  # shoe transplanted below
    # near arm pumped FORWARD: elbow down, forearm horizontal
    limb(d, [(110, 290), (134, 354), (208, 340)], [36, 32, 27])
    fist(d, 228, 338, 19)
    # clean shorts: two leg openings, small centre notch, no wedge
    poly(d, [(90, 384), (240, 384), (248, 452), (186, 470),
             (162, 430), (140, 470), (82, 454)], NAVY)
    d.line(P(v30.smooth([(86, 448), (112, 464), (138, 462)], 2)),
           fill=NAVY_SH, width=5 * SS)
    d.line(P(v30.smooth([(168, 462), (210, 466), (244, 446)], 2)),
           fill=NAVY_SH, width=5 * SS)
    d.line(P([(160, 400), (160, 434)]), fill=NAVY_SH, width=3 * SS)
    # sleeves over arm roots
    pass  # sleeves transplanted from locked art below
    im = finish(im, lay)
    im = transplant(im, src,
                    [(52, 232), (138, 242), (124, 322), (58, 318),
                     (44, 272)],
                    pivot=(95, 280), deg=0, dx=0, dy=0)
    im = transplant(im, src,
                    [(192, 252), (258, 272), (242, 332), (198, 320)],
                    pivot=(225, 292), deg=0, dx=0, dy=0)
    # whole locked shoes: front shoe forward, back shoe toe-off
    im = transplant(im, src,
                    [(196, 500), (262, 496), (330, 516), (338, 556),
                     (300, 584), (214, 580), (196, 544)],
                    pivot=(260, 540), deg=6, dx=14, dy=6)
    im = transplant(im, src,
                    [(0, 492), (58, 488), (86, 512), (88, 560),
                     (60, 584), (8, 578), (0, 540)],
                    pivot=(44, 520), deg=-6, dx=-4, dy=8)
    im.save(out)
    print("wrote", out, im.size, im.getbbox())


def fall():
    src = A / "candidates/poses/arif-fall.png"
    out = src
    im = Image.open(src).convert("RGBA")
    # keep head + facepalm + torso; erase shorts/legs/support arm
    im = erase(im, [(0, 302), (218, 302), (218, 397), (0, 397)])
    im = erase(im, [(150, 240), (218, 240), (218, 330), (158, 320)])
    lay, d = layer(im.size)
    # legs spread wide, seated sprawl, whole shoes both sides
    limb(d, [(84, 330), (48, 358), (28, 378)], [46, 40, 31])
    pass
    limb(d, [(140, 330), (170, 354), (188, 374)], [46, 40, 31])
    for pts, toe in ([(0, 364), (40, 358), (56, 376), (50, 392),
                      (4, 394)], (12, 380)), ([(162, 362), (204, 358),
                      (216, 378), (208, 392), (166, 392)], (202, 378)):
        rpoly(d, pts, v30.SHOE)
        d.line(P([(pts[0][0] + 2, 388), (pts[-2][0] - 2, 388)]),
               fill=WHITE, width=7 * SS)
        d.ellipse([(toe[0] - 10) * SS, (toe[1] - 8) * SS,
                   (toe[0] + 10) * SS, (toe[1] + 8) * SS],
                  fill=WHITE, outline=OUT, width=2 * SS)
    # support arm braced straight down, flat hand on the ground
    limb(d, [(166, 256), (184, 322), (192, 378)], [27, 24, 20])
    d.ellipse(P([(176, 380), (214, 396)]), fill=SKIN, outline=OUT,
              width=3 * SS // 2)
    for fx in (186, 196, 206):
        d.line(P([(fx, 384), (fx + 2, 393)]), fill=SKIN_SH, width=2 * SS)
    # clean shorts hem over leg roots
    poly(d, [(46, 298), (174, 298), (178, 346), (126, 356),
             (110, 326), (94, 356), (42, 344)], NAVY)
    d.line(P(v30.smooth([(46, 340), (70, 354), (92, 352)], 2)),
           fill=NAVY_SH, width=4 * SS)
    d.line(P(v30.smooth([(128, 352), (156, 354), (176, 342)], 2)),
           fill=NAVY_SH, width=4 * SS)
    # support sleeve
    pass  # sleeve transplanted below
    im = finish(im, lay)
    im = transplant(im, A / "expressions/arif-confused.png",
                    [(142, 232), (196, 242), (190, 298), (148, 290)],
                    pivot=(168, 265), deg=0, dx=0, dy=0)
    im.save(out)
    print("wrote", out, im.size, im.getbbox())


def stone():
    out = A / "props/prop-stone.png"
    W, H = 160, 120
    lay, d = layer((W, H))
    body = [(24, 80), (30, 44), (60, 20), (104, 14), (136, 36),
            (144, 72), (124, 100), (76, 108), (40, 100)]
    rpoly(d, body, (156, 148, 140, 255), outline=(82, 74, 66, 255), w=3)
    poly(d, [(60, 20), (104, 14), (122, 42), (84, 58), (50, 46)],
         (192, 184, 174, 255), outline=(138, 130, 120, 255), w=2)
    poly(d, [(84, 58), (122, 42), (144, 72), (124, 100), (92, 94)],
         (132, 124, 116, 255), outline=(102, 96, 88, 255), w=2)
    poly(d, [(40, 100), (76, 108), (124, 100), (110, 88), (58, 88)],
         (112, 104, 96, 255), outline=(88, 82, 74, 255), w=2)
    d.arc([40 * SS, 22 * SS, 106 * SS, 60 * SS], start=180, end=320,
          fill=(232, 226, 216, 220), width=4 * SS)
    lay.resize((W, H), Image.LANCZOS).save(out)
    print("wrote", out)
    # finger-curl overlay (held only): fingers wrap the lower front,
    # thumb on the left side — stone sits IN the palm
    lay, d = layer((W, H))
    for i, fx in enumerate((58, 82, 106)):
        d.rounded_rectangle(
            [(fx - 11) * SS, (76 + (i % 2) * 4) * SS,
             (fx + 11) * SS, 112 * SS], radius=10 * SS,
            fill=SKIN, outline=OUT, width=3 * SS // 2)
        d.arc([(fx - 7) * SS, 82 * SS, (fx + 7) * SS, 98 * SS],
              start=300, end=120, fill=SKIN_SH, width=2 * SS)
    d.rounded_rectangle([18 * SS, 58 * SS, 44 * SS, 92 * SS],
                        radius=12 * SS, fill=SKIN, outline=OUT,
                        width=3 * SS // 2)  # thumb
    lay.resize((W, H), Image.LANCZOS).save(
        A / "props/prop-stone-fingers.png")
    print("wrote", A / "props/prop-stone-fingers.png")


if __name__ == "__main__":
    walk_opp()
    fall()
    stone()
