#!/usr/bin/env python3
"""V35 redraws: fall / arm / hand / fingers / shoe / hem / stone.

V34 contact flaws (visible, not claimed-fixed):
- walk-3/opp pump arm = thin stick V, fist small merged into stripe,
  far fist detached blob left of torso, ghost transplant rectangles
  on the shirt. Fix: redraw whole torso (coral+stripe+sleeves, no
  transplant ghosts), THICK pump arm (48/40/34) elbow low, fist r26
  clear right of torso; far arm thick behind torso, fist connected.
- shorts = huge slab to mid-thigh with pocket rectangles, hem wedge.
  Fix: skin thigh fill, smaller shorts, two curved openings + stitch.
- walk-opp back shoe = big flat blue block, toe cap white circle.
  Fix: proper angled toe-off sneaker, sole/laces/toe aligned to shin.
- fall = crouch: support arm thin stick, hand blob beside shoe,
  legs hidden under shorts blob. Fix: seated sprawl redrawn - hips
  low, thighs spread horizontal, knees bent, shins down, WHOLE big
  sneakers toes out, support arm thick to flat hand, fingers spread
  individually on the ground.
- stone fingers = 4 bumps under stone only. Fix: fingers tall up
  the front face (tips near stone top), thumb tall up left side,
  palm cup; scene overlay scaled up so wrap reads at 1fps.

Backup pristine-v34 once; rebuild from it (idempotent).
"""
import importlib.util
import shutil
from pathlib import Path
from PIL import Image

CARTOON = Path(__file__).resolve().parent.parent
A = CARTOON / "assets-library"
POSES = A / "candidates/poses"
BACKUP = POSES / "pristine-v34"
spec = importlib.util.spec_from_file_location(
    "v30", CARTOON / "tools/make-v30-redraw.py")
v30 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v30)
layer, P, poly, rpoly, limb, fist, finish, erase = (
    v30.layer, v30.P, v30.poly, v30.rpoly, v30.limb, v30.fist,
    v30.finish, v30.erase)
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


def shorts(d, sx):
    """Smaller shorts, two curved openings, stitch, no slab/pockets."""
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    poly(d, X([(92, 380), (238, 380), (246, 418), (224, 450),
                (188, 452), (166, 416), (144, 452), (108, 450),
                (84, 420)]), NAVY)
    poly(d, X([(166, 416), (188, 452), (224, 450), (234, 424),
               (198, 410)]), NAVY_SH, outline=NAVY_SH, w=1)
    d.line(P(X(v30.smooth([(94, 434), (116, 446), (138, 444)], 2))),
           fill=NAVY_SH, width=3 * SS)
    d.line(P(X(v30.smooth([(182, 444), (206, 446), (228, 434)], 2))),
           fill=NAVY_SH, width=3 * SS)
    d.line(P(X([(165, 392), (165, 414)])), fill=NAVY_SH, width=3 * SS)
    d.line(P(X(v30.smooth([(100, 392), (114, 406), (130, 410)], 2))),
           fill=NAVY_SH, width=2 * SS)


def torso(d, sx):
    """Clean shirt redraw: no transplant ghost rectangles."""
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    poly(d, X([(96, 246), (138, 228), (196, 230), (228, 244), (244, 286),
                (238, 392), (92, 392), (82, 300)]), CORAL)
    # yellow stripe, slight curve
    poly(d, X([(86, 322), (240, 314), (239, 352), (90, 358)]),
         (246, 196, 92, 255), outline=(214, 158, 62, 255), w=2)
    d.line(P(X(v30.smooth([(104, 268), (112, 330), (108, 384)], 2))),
           fill=CORAL_SH, width=3 * SS)
    d.line(P(X(v30.smooth([(224, 272), (230, 330), (226, 382)], 2))),
           fill=CORAL_SH, width=3 * SS)
    # collar
    d.arc([(140 * sx) * SS, 232 * SS, (196 * sx) * SS, 268 * SS],
          start=20, end=160, fill=CORAL_SH, width=4 * SS)
    # sleeves
    poly(d, X([(84, 252), (128, 244), (140, 292), (104, 318),
               (72, 292)]), CORAL)
    poly(d, X([(206, 250), (246, 264), (250, 310), (216, 320),
               (202, 284)]), CORAL)
    d.line(P(X([(78, 290), (106, 314)])), fill=CORAL_SH, width=3 * SS)
    d.line(P(X([(214, 316), (246, 306)])), fill=CORAL_SH, width=3 * SS)


def walk_frame(name):
    src = BACKUP / f"{name}.png"
    out = POSES / f"{name}.png"
    im = Image.open(src).convert("RGBA")
    sx = im.width / 362.0
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    if name in ("arif-walk-3", "arif-walk-opp"):
        # keep locked torso; THICK pump arm over thin stick arm,
        # far arm thick connecting detached fist, smaller shorts
        im = erase(im, X([(70, 384), (262, 384), (262, 486),
                          (70, 472)]))
        lay, d = layer(im.size)
        limb(d, X([(108, 362), (84, 380), (72, 386)]), [36, 33, 30],
             fill=FAR_SKIN)                       # far arm to fist
        fist(d, 64 * sx, 392, 24)
        limb(d, X([(124, 420), (110, 488)]), [46, 36])   # thighs
        limb(d, X([(208, 420), (214, 488)]), [46, 36])
        shorts(d, sx)
        limb(d, X([(112, 296), (152, 362), (222, 330)]), [48, 40, 33])
        fist(d, 244 * sx, 324, 26)
        d.arc([(152 * sx - 14) * SS, (362 - 14) * SS,
               (152 * sx + 14) * SS, (362 + 14) * SS],
              start=190, end=30, fill=SKIN_SH, width=3 * SS)
        poly(d, X([(84, 256), (122, 248), (134, 292), (102, 314),
                   (76, 290)]), CORAL, outline=CORAL_SH)  # sleeve
        d.line(P(X([(78, 292), (108, 316)])), fill=CORAL_SH,
               width=3 * SS)
        im = finish(im, lay)
    else:
        # walk-1/2: arms read fine; just smaller shorts + thigh fill
        im = erase(im, X([(70, 384), (262, 384), (262, 486),
                          (70, 472)]))
        lay, d = layer(im.size)
        limb(d, X([(124, 420), (110, 488)]), [46, 36])
        limb(d, X([(208, 420), (214, 488)]), [46, 36])
        shorts(d, sx)
        im = finish(im, lay)
    im = erase(im, X([(138, 458), (190, 458), (190, 502), (138, 502)]))
    if name == "arif-walk-opp":
        # proper toe-off back sneaker aligned to shin, not a block
        im = erase(im, X([(0, 486), (150, 486), (150, 589), (0, 589)]))
        lay, d = layer(im.size)
        limb(d, X([(122, 480), (98, 518)]), [38, 32])          # shin
        limb(d, X([(102, 510), (92, 530)]), [34, 32], fill=WHITE)
        # sneaker angled toe-down-left, heel up at ankle
        poly(d, X([(78, 508), (116, 516), (122, 542), (96, 562),
                    (52, 566), (30, 548), (42, 522)]), SHOE)
        poly(d, X([(30, 544), (52, 560), (96, 556), (94, 570),
                    (50, 576), (28, 558)]), WHITE)              # sole
        d.ellipse([(28 * sx) * SS, 532 * SS, (56 * sx) * SS, 558 * SS],
                  fill=WHITE, outline=OUT, width=2 * SS)        # toe
        for i in range(3):
            d.line(P(X([(58 + i * 12, 524 + i * 5),
                        (74 + i * 12, 536 + i * 5)])),
                   fill=WHITE, width=4 * SS)                    # laces
        d.line(P(X([(104, 518), (108, 552)])), fill=SHOE_SH,
               width=3 * SS)
        im = finish(im, lay)
    im.save(out)
    print("wrote", out, im.size, im.getbbox())


def sneaker(d, cx, cy, flip=1, s=1.25):
    def X(pts):
        return [(cx + flip * x * s, cy + y * s) for x, y in pts]
    rpoly(d, X([(-24, -20), (12, -22), (30, -8), (30, 8),
                (-22, 10), (-28, -4)]), SHOE)
    rpoly(d, X([(-28, 4), (30, 4), (30, 12), (-24, 12)]), WHITE)
    d.ellipse([(cx + flip * 14 * s - 13 * s) * SS, (cy - 12 * s) * SS,
               (cx + flip * 14 * s + 13 * s) * SS, (cy + 6 * s) * SS],
              fill=WHITE, outline=OUT, width=2 * SS)
    for i in range(3):
        d.line(P(X([(-16 + i * 8, -12 + i * 2),
                    (-6 + i * 8, -6 + i * 2)])),
               fill=WHITE, width=3 * SS)
    d.line(P(X([(-24, -8), (-18, 6)])), fill=SHOE_SH, width=3 * SS)


def fall():
    src = BACKUP / "arif-fall.png"
    out = POSES / "arif-fall.png"
    im = Image.open(src).convert("RGBA")   # 218x397 keep canvas/rig
    # wipe everything below neck except facepalm arm (left side x<120
    # above y300 keeps hand-on-face); rebuild seated sprawl
    im = erase(im, [(0, 300), (218, 300), (218, 397), (0, 397)])
    im = erase(im, [(118, 236), (218, 236), (218, 310), (128, 306)])
    lay, d = layer(im.size)
    # seated legs: thigh spread horizontal, shin down to shoe
    limb(d, [(92, 322), (48, 338), (42, 368)], [44, 38, 30])
    limb(d, [(128, 322), (170, 336), (174, 366)], [44, 38, 30])
    limb(d, [(43, 356), (42, 370)], [32, 30], fill=WHITE)   # socks
    limb(d, [(173, 354), (174, 368)], [32, 30], fill=WHITE)
    sneaker(d, 40, 378, flip=-1)
    sneaker(d, 176, 376, flip=1)
    # shorts over hips, openings at thigh roots
    poly(d, [(56, 300), (164, 300), (178, 328), (148, 350),
              (118, 340), (110, 322), (100, 340), (70, 352),
              (44, 328)], NAVY)
    d.line(P(v30.smooth([(50, 326), (68, 346), (94, 346)], 2)),
           fill=NAVY_SH, width=3 * SS)
    d.line(P(v30.smooth([(124, 342), (148, 344), (170, 328)], 2)),
           fill=NAVY_SH, width=3 * SS)
    d.line(P([(110, 306), (110, 320)]), fill=NAVY_SH, width=3 * SS)
    for kx, ky in ((48, 338), (170, 336)):                  # knees
        d.arc([(kx - 14) * SS, (ky - 11) * SS, (kx + 14) * SS,
               (ky + 13) * SS], start=20, end=200, fill=SKIN_SH,
              width=3 * SS)
    # support arm THICK: shoulder -> elbow -> wrist on ground
    limb(d, [(158, 258), (192, 314), (186, 366)], [40, 34, 28])
    poly(d, [(148, 248), (178, 258), (174, 312), (148, 312)],
         CORAL, outline=CORAL_SH)                  # shirt side fill
    poly(d, [(150, 246), (184, 262), (176, 300), (148, 288)],
         CORAL, outline=CORAL_SH)                  # sleeve
    d.line(P([(156, 292), (182, 280)]), fill=CORAL_SH, width=3 * SS)
    # flat open hand: palm + 4 spread fingers + thumb, on ground
    d.ellipse([168 * SS, 362 * SS, 204 * SS, 386 * SS],
              fill=SKIN, outline=OUT, width=3 * SS // 2)
    for fx, fy in ((176, 392), (188, 394), (200, 392), (210, 386)):
        d.rounded_rectangle([(fx - 6) * SS, 372 * SS, (fx + 6) * SS,
                             fy * SS], radius=6 * SS, fill=SKIN,
                            outline=OUT, width=3 * SS // 2)
    d.rounded_rectangle([160 * SS, 366 * SS, 174 * SS, 388 * SS],
                        radius=7 * SS, fill=SKIN, outline=OUT,
                        width=3 * SS // 2)                   # thumb
    im = finish(im, lay)
    im.save(out)
    print("wrote", out, im.size, im.getbbox())


def stone():
    """Tall finger wrap: tips near stone top, thumb up left side."""
    W, H = 200, 150
    lay, d = layer((W, H))
    d.ellipse([30 * SS, 100 * SS, 176 * SS, 150 * SS],
              fill=SKIN, outline=OUT, width=3 * SS // 2)     # palm cup
    for i, fx in enumerate((64, 96, 128, 158)):
        top = 56 + (i % 2) * 9 + (6 if i == 3 else 0)
        d.rounded_rectangle([(fx - 11) * SS, top * SS,
                             (fx + 11) * SS, 142 * SS],
                            radius=14 * SS, fill=SKIN, outline=OUT,
                            width=3 * SS // 2)
        d.ellipse([(fx - 8) * SS, (top + 3) * SS, (fx + 8) * SS,
                   (top + 19) * SS], fill=(246, 206, 168, 255),
                  outline=SKIN_SH, width=2 * SS)              # nail
        d.line(P([(fx - 11, top + 34), (fx + 11, top + 34)]),
               fill=SKIN_SH, width=2 * SS)                    # knuckle
        d.line(P([(fx - 11, top + 62), (fx + 11, top + 62)]),
               fill=SKIN_SH, width=2 * SS)
    d.rounded_rectangle([20 * SS, 48 * SS, 44 * SS, 124 * SS],
                        radius=16 * SS, fill=SKIN, outline=OUT,
                        width=3 * SS // 2)                    # thumb
    d.ellipse([24 * SS, 52 * SS, 40 * SS, 68 * SS],
              fill=(246, 206, 168, 255), outline=SKIN_SH, width=2 * SS)
    lay.resize((W, H), Image.LANCZOS).save(
        A / "props/prop-stone-fingers.png")
    print("wrote stone fingers")


if __name__ == "__main__":
    backup()
    for n in NAMES[:4]:
        walk_frame(n)
    fall()
    stone()
