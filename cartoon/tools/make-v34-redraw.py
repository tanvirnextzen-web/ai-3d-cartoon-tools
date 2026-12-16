#!/usr/bin/env python3
"""V34 redraws (Gemini v33 flaws): paddle arm, fall arm/shoe/hem, stone.

v33 contact-sheet flaws, still visible at 1fps:
- walk-3 / walk-opp near arm = flat L "paddle": vertical upper arm,
  horizontal rectangular forearm slab across the belly, fist merged
  into the stripe. Redraw as a runner's pump: upper arm angled down-
  back, round elbow low, forearm diagonal UP-forward, separate fist
  clear of the belly; far arm full-length behind torso, fist clear.
- arif-fall lower body = rectangular shorts slab, triangular legs,
  blue shoe blobs cropped at canvas edge, support arm a thin stick.
  Rebuild seated sprawl inside the same canvas: two angled shorts
  openings following the thighs, bent spread legs with knees, white
  socks, WHOLE sneakers (toe cap + laces + sole) inside the canvas,
  support arm tapered to a flat open hand on the ground.
- walk hem = blocky wedge. Redraw all four run frames with two
  curved leg openings + stitch arcs following each thigh.
- walk-opp back shoe cropped/shard. Redraw whole toe-off sneaker.
- stone sat on fingertips, finger overlay invisible. Bigger finger
  wrap: four fingers up the front face, thumb up the side, palm cup
  under the stone (scene attach lowered so it seats in the palm).

Pristine v33 art backed up once to candidates/poses/pristine-v33/;
every run rebuilds from that backup (idempotent).
"""
import importlib.util
import shutil
from pathlib import Path
from PIL import Image, ImageDraw

CARTOON = Path(__file__).resolve().parent.parent
A = CARTOON / "assets-library"
POSES = A / "candidates/poses"
BACKUP = POSES / "pristine-v33"
spec = importlib.util.spec_from_file_location(
    "v30", CARTOON / "tools/make-v30-redraw.py")
v30 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v30)
layer, P, poly, rpoly, limb, fist, finish, erase, transplant = (
    v30.layer, v30.P, v30.poly, v30.rpoly, v30.limb, v30.fist,
    v30.finish, v30.erase, v30.transplant)
SKIN, SKIN_SH, OUT = v30.SKIN, v30.SKIN_SH, v30.OUT
NAVY, NAVY_SH, WHITE = v30.NAVY, v30.NAVY_SH, v30.WHITE
CORAL, CORAL_SH = v30.CORAL, v30.CORAL_SH
SHOE, SHOE_SH = v30.SHOE, v30.SHOE_SH
SS = v30.SS
FAR_SKIN = (214, 148, 102, 255)
NAMES = ["arif-walk-1", "arif-walk-2", "arif-walk-3", "arif-walk-opp",
         "arif-fall"]


def backup():
    BACKUP.mkdir(exist_ok=True)
    for name in NAMES:
        dst = BACKUP / f"{name}.png"
        if not dst.exists():
            shutil.copy(POSES / f"{name}.png", dst)
    for f in ("prop-stone.png", "prop-stone-fingers.png"):
        dst = BACKUP / f
        if not dst.exists():
            shutil.copy(A / "props" / f, dst)


def hem(d, sx):
    """Shorts with two curved leg openings following the thighs.

    Bottom edge is two arcs (one per leg) meeting at a raised centre
    notch — no flat wedge, no triangle fin.
    """
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    # main shorts body, sides taper in toward the openings
    rpoly(d, X([(88, 390), (242, 390), (252, 430), (226, 462),
                (186, 466), (164, 428), (142, 466), (102, 462),
                (78, 432)]), NAVY)
    # far-leg opening shade (right leg, behind)
    poly(d, X([(164, 428), (186, 466), (226, 462), (238, 436),
               (196, 420)]), NAVY_SH, outline=NAVY_SH, w=1)
    # curved stitch arcs hugging each opening
    d.line(P(X(v30.smooth([(92, 444), (112, 456), (134, 454)], 2))),
           fill=NAVY_SH, width=3 * SS)
    d.line(P(X(v30.smooth([(180, 454), (206, 456), (230, 444)], 2))),
           fill=NAVY_SH, width=3 * SS)
    # centre seam + pocket stitch + fold lines
    d.line(P(X([(164, 396), (164, 426)])), fill=NAVY_SH, width=3 * SS)
    d.line(P(X(v30.smooth([(96, 394), (112, 412), (128, 416)], 2))),
           fill=NAVY_SH, width=3 * SS)
    d.line(P(X(v30.smooth([(120, 404), (124, 432), (118, 452)], 2))),
           fill=NAVY_SH, width=2 * SS)
    d.line(P(X(v30.smooth([(206, 404), (212, 430), (220, 446)], 2))),
           fill=NAVY_SH, width=2 * SS)


def far_arm(d, sx):
    """Far arm full length swung back, fist clear behind torso.
    Drawn BEFORE the torso transplant so it stays behind the shirt."""
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    limb(d, X([(228, 294), (168, 348), (104, 376)]), [34, 30, 24],
         fill=FAR_SKIN)
    fist(d, 86 * sx, 380, 18)


def pump_arm(d, sx):
    """Near arm pump, NOT a paddle: elbow low at belly side, forearm
    diagonal up-forward, fist separate + clear right of the stripe."""
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    limb(d, X([(112, 292), (158, 352), (210, 330)]), [36, 27, 21])
    fist(d, 228 * sx, 326, 19)
    d.arc([(160 * sx - 12) * SS, (350 - 12) * SS,
           (160 * sx + 12) * SS, (350 + 12) * SS],
          start=200, end=20, fill=SKIN_SH, width=3 * SS)
    d.line(P(X([(168, 358), (206, 340)])), fill=SKIN_SH, width=3 * SS)


def walk_frame(name):
    src = BACKUP / f"{name}.png"
    out = POSES / f"{name}.png"
    im = Image.open(src).convert("RGBA")
    sx = im.width / 362.0
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    if name in ("arif-walk-3", "arif-walk-opp"):
        # erase paddle arm + far stump, restore locked torso/stripe,
        # then draw the diagonal pump over it
        im = erase(im, X([(60, 262), (252, 262), (252, 400),
                          (60, 400)]))
        im = transplant(im, BACKUP / "arif-walk-1.png",
                        [(84, 258), (150, 244), (230, 252), (248, 398),
                         (82, 398)],
                        pivot=(160, 320), deg=0,
                        dx=int((im.width - 362) / 2), dy=0)
        lay, d = layer(im.size)
        far_arm(d, sx)
        im = finish(im, lay)
        # torso back over far-arm root (arm stays behind shirt)
        im = transplant(im, BACKUP / "arif-walk-1.png",
                        [(84, 258), (150, 244), (230, 252), (248, 398),
                         (82, 398)],
                        pivot=(160, 320), deg=0,
                        dx=int((im.width - 362) / 2), dy=0)
        lay, d = layer(im.size)
        pump_arm(d, sx)
        hem(d, sx)
        im = finish(im, lay)
        # locked sleeves over arm roots
        dx = int((im.width - 362) / 2)
        im = transplant(im, BACKUP / "arif-walk-1.png",
                        [(54, 242), (114, 234), (138, 266), (128, 320),
                         (82, 332), (52, 298)],
                        pivot=(95, 280), deg=0, dx=dx, dy=0)
        im = transplant(im, BACKUP / "arif-walk-1.png",
                        [(196, 256), (246, 266), (250, 318), (214, 332),
                         (194, 294)],
                        pivot=(225, 292), deg=0, dx=dx, dy=0)
    else:
        lay, d = layer(im.size)
        hem(d, sx)
        im = finish(im, lay)
    if name == "arif-walk-opp":
        # whole toe-off back shoe (was cropped shard at canvas edge):
        # sock + sneaker angled down-back, toe cap + sole + laces
        im = erase(im, X([(0, 492), (150, 492), (150, 589), (0, 589)]))
        lay, d = layer(im.size)
        limb(d, X([(118, 486), (92, 522)]), [34, 28])      # shin
        limb(d, X([(96, 516), (84, 534)]), [30, 28], fill=WHITE)  # sock
        # sneaker body, toe pointing down-left (toe-off)
        poly(d, X([(62, 514), (100, 510), (118, 530), (108, 556),
                    (70, 570), (36, 558), (34, 532)]), SHOE)
        poly(d, X([(34, 550), (70, 562), (108, 550), (106, 564),
                    (68, 578), (36, 564)]), WHITE)          # sole
        d.ellipse([(28 * sx) * SS, 532 * SS, (62 * sx) * SS, 562 * SS],
                  fill=WHITE, outline=OUT, width=2 * SS)    # toe cap
        for i in range(3):                                   # laces
            d.line(P(X([(62 + i * 10, 524 + i * 4),
                        (76 + i * 10, 534 + i * 4)])),
                   fill=WHITE, width=3 * SS)
        d.line(P(X([(96, 516), (104, 548)])), fill=SHOE_SH, width=3 * SS)
        im = finish(im, lay)
    im.save(out)
    print("wrote", out, im.size, im.getbbox())


def sneaker(d, cx, cy, flip=1):
    """Whole front-ish sneaker: body, sole, toe cap, laces."""
    def X(pts):
        return [(cx + flip * x, cy + y) for x, y in pts]
    rpoly(d, X([(-24, -20), (12, -22), (30, -8), (30, 8),
                (-22, 10), (-28, -4)]), SHOE)
    rpoly(d, X([(-28, 4), (30, 4), (30, 12), (-24, 12)]), WHITE)
    d.ellipse([(cx + flip * 12 - 13) * SS, (cy - 12) * SS,
               (cx + flip * 12 + 13) * SS, (cy + 6) * SS],
              fill=WHITE, outline=OUT, width=2 * SS)
    for i in range(3):
        d.line(P(X([(-16 + i * 8, -12 + i * 2),
                    (-6 + i * 8, -6 + i * 2)])),
               fill=WHITE, width=3 * SS)
    d.line(P(X([(-24, -8), (-18, 6)])), fill=SHOE_SH, width=3 * SS)


def fall():
    src = BACKUP / "arif-fall.png"
    out = POSES / "arif-fall.png"
    im = Image.open(src).convert("RGBA")   # 218x397, keep canvas/rig
    # erase slab shorts + triangle legs + stick support arm + shoe blobs
    im = erase(im, [(0, 296), (218, 296), (218, 397), (0, 397)])
    im = erase(im, [(150, 238), (218, 238), (218, 310), (156, 306)])
    lay, d = layer(im.size)
    # spread bent legs first (behind shorts): hip -> knee -> ankle
    limb(d, [(88, 318), (52, 344), (44, 372)], [40, 34, 26])
    limb(d, [(132, 318), (168, 342), (172, 368)], [40, 34, 26])
    # socks
    limb(d, [(46, 362), (44, 374)], [28, 27], fill=WHITE)
    limb(d, [(171, 358), (172, 370)], [28, 27], fill=WHITE)
    # whole sneakers inside canvas, toes out
    sneaker(d, 42, 380, flip=-1)
    sneaker(d, 174, 378, flip=1)
    # shorts: two angled openings following thighs, raised notch
    rpoly(d, [(58, 292), (162, 292), (176, 322), (150, 346),
              (118, 338), (110, 318), (100, 338), (68, 348),
              (44, 324)], NAVY)
    poly(d, [(110, 318), (118, 338), (150, 346), (166, 326),
             (132, 312)], NAVY_SH, outline=NAVY_SH, w=1)
    d.line(P(v30.smooth([(50, 320), (66, 340), (92, 342)], 2)),
           fill=NAVY_SH, width=3 * SS)   # left hem stitch
    d.line(P(v30.smooth([(124, 336), (148, 340), (168, 322)], 2)),
           fill=NAVY_SH, width=3 * SS)   # right hem stitch
    d.line(P([(110, 298), (110, 316)]), fill=NAVY_SH, width=3 * SS)
    # knee shading
    for kx, ky in ((52, 344), (168, 342)):
        d.arc([(kx - 13) * SS, (ky - 10) * SS, (kx + 13) * SS,
               (ky + 12) * SS], start=20, end=200, fill=SKIN_SH,
              width=3 * SS)
    # support arm: tapered, elbow slight bend, flat open hand on ground
    limb(d, [(160, 254), (194, 308), (188, 364)], [33, 28, 23])
    # sleeve cap over shoulder root
    pass  # original sleeve restored by transplant below
    # flat hand: palm + spread fingers on the ground line
    d.ellipse([(172) * SS, 368 * SS, (210) * SS, 390 * SS],
              fill=SKIN, outline=OUT, width=3 * SS // 2)
    for i, fx in enumerate((180, 190, 200, 207)):
        d.line(P([(fx - 4, 376), (fx, 388)]), fill=SKIN_SH,
               width=2 * SS)
    d.arc([176 * SS, 366 * SS, 204 * SS, 388 * SS], start=300,
          end=140, fill=SKIN_SH, width=2 * SS)
    im = finish(im, lay)
    im = transplant(im, src,
                    [(138, 232), (190, 234), (200, 272), (172, 292),
                     (142, 274)],
                    pivot=(165, 260), deg=0, dx=0, dy=0)
    im.save(out)
    print("wrote", out, im.size, im.getbbox())


def stone():
    # keep v33 stone body; rebuild finger wrap BIG so it reads:
    # four fingers up the front face + thumb up the side + palm cup
    W, H = 200, 150
    lay, d = layer((W, H))
    # palm cup under stone
    d.ellipse([34 * SS, 104 * SS, 172 * SS, 148 * SS],
              fill=SKIN, outline=OUT, width=3 * SS // 2)
    for i, fx in enumerate((62, 94, 126, 156)):
        top = 94 + (i % 2) * 6
        d.rounded_rectangle([(fx - 12) * SS, top * SS,
                             (fx + 12) * SS, 140 * SS],
                            radius=13 * SS, fill=SKIN, outline=OUT,
                            width=3 * SS // 2)
        d.arc([(fx - 9) * SS, (top + 4) * SS, (fx + 9) * SS,
               (top + 26) * SS], start=300, end=120, fill=SKIN_SH,
              width=2 * SS)
        d.line(P([(fx - 10, top + 30), (fx + 10, top + 30)]),
               fill=SKIN_SH, width=2 * SS)
    # thumb up the left side
    d.rounded_rectangle([22 * SS, 72 * SS, 48 * SS, 122 * SS],
                        radius=16 * SS, fill=SKIN, outline=OUT,
                        width=3 * SS // 2)
    d.arc([26 * SS, 68 * SS, 44 * SS, 92 * SS], start=270, end=90,
          fill=SKIN_SH, width=2 * SS)
    lay.resize((W, H), Image.LANCZOS).save(
        A / "props/prop-stone-fingers.png")
    print("wrote stone fingers")


if __name__ == "__main__":
    backup()
    for n in NAMES[:4]:
        walk_frame(n)
    fall()
    stone()
