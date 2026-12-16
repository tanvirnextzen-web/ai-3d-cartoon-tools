#!/usr/bin/env python3
"""V33 redraws: paddle-arm fix on ALL Arif run frames + clean hem + stone.

Gemini v32 flaw: walk-opp near arm was a flat rectangular L "paddle"
(elbow a sharp corner, forearm a slab, fist merged), far arm a stump
behind the torso; walk-1/2/3 all shared one identical arm phase so the
cycle never alternated; shorts hem read as a flat wedge/triangle on
walk-opp; stone was small and sat on the fingertips.

Fix, every run frame (walk-1, walk-2, walk-3, walk-opp):
- both arms redrawn as tapered rounded limbs (upper arm -> round elbow
  -> forearm -> separate outlined fist), never a slab/paddle/stump;
- arm phase alternates against the legs frame to frame:
  walk-1 near back / far fwd, walk-2 passing mid-swing,
  walk-3 near fwd pump / far back, walk-opp near fwd pump / far back
  full-length with fist clear behind the torso;
- clean shorts hem: two leg openings, centre notch, curved hem stitch
  lines, no wedge/fin/triangle, on all four frames;
- walk-opp legs get knee shading so they are not flat triangles.
Stone: bigger warm-grey faceted stone + finger-curl/thumb overlay so it
sits IN the palm (scene prop enlarged to match in pilot-v33.scene.json).

Pristine v32 art is backed up once to candidates/poses/pristine-v32/
and every run rebuilds from that backup (idempotent).
"""
import importlib.util
import shutil
from pathlib import Path
from PIL import Image, ImageDraw

CARTOON = Path(__file__).resolve().parent.parent
A = CARTOON / "assets-library"
POSES = A / "candidates/poses"
BACKUP = POSES / "pristine-v32"
spec = importlib.util.spec_from_file_location(
    "v30", CARTOON / "tools/make-v30-redraw.py")
v30 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v30)
layer, P, poly, rpoly, limb, fist, finish, erase, transplant = (
    v30.layer, v30.P, v30.poly, v30.rpoly, v30.limb, v30.fist,
    v30.finish, v30.erase, v30.transplant)
SKIN, SKIN_SH, OUT = v30.SKIN, v30.SKIN_SH, v30.OUT
NAVY, NAVY_SH, WHITE = v30.NAVY, v30.NAVY_SH, v30.WHITE
SS = v30.SS
FAR_SKIN = (214, 148, 102, 255)  # far side slightly darker

# arm poses per frame: (far_pts, far_fist, near_pts, near_fist)
# shoulder near ~(105,285), far ~(225,290); coords in 362-wide art.
ARMS = {
    "arif-walk-1": (  # near leg fwd -> near arm back, far arm fwd
        [(225, 292), (262, 332), (308, 320)], (326, 318),
        [(105, 288), (66, 344), (44, 390)], (40, 402)),
    "arif-walk-2": (  # passing: both mid-swing, elbows bent
        [(225, 292), (252, 340), (292, 344)], (308, 344),
        [(105, 288), (80, 348), (74, 392)], (72, 404)),
    "arif-walk-3": (  # near arm fwd pump, far arm back behind torso
        [(225, 292), (150, 344), (92, 374)], (76, 380),
        [(105, 288), (122, 354), (182, 336)], (200, 334)),
    "arif-walk-opp": (  # opposite legs: near fwd pump, far back full
        [(225, 292), (142, 340), (80, 366)], (62, 372),
        [(105, 288), (126, 358), (188, 340)], (206, 338)),
}


def backup():
    BACKUP.mkdir(exist_ok=True)
    for name in list(ARMS) + ["arif-fall"]:
        dst = BACKUP / f"{name}.png"
        if not dst.exists():
            shutil.copy(POSES / f"{name}.png", dst)
    for f in ("prop-stone.png", "prop-stone-fingers.png"):
        dst = BACKUP / f
        if not dst.exists():
            shutil.copy(A / "props" / f, dst)


def hem(d, sx):
    """Clean two-opening shorts hem, curved stitch, no wedge/fin."""
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    rpoly(d, X([(90, 392), (240, 392), (250, 448), (188, 468),
               (163, 426), (140, 468), (80, 450)]), NAVY)
    # far leg opening shade + hem stitch curves
    poly(d, X([(163, 426), (188, 468), (250, 448), (246, 420),
               (200, 412)]), NAVY_SH, outline=NAVY_SH, w=1)
    d.line(P(X(v30.smooth([(84, 444), (110, 462), (138, 462)], 2))),
           fill=NAVY_SH, width=5 * SS)
    d.line(P(X(v30.smooth([(168, 462), (212, 464), (246, 442)], 2))),
           fill=(70, 104, 142, 255), width=5 * SS)
    d.line(P(X([(163, 398), (163, 424)])), fill=NAVY_SH, width=3 * SS)
    d.line(P(X(v30.smooth([(96, 392), (112, 410), (126, 414)], 2))),
           fill=NAVY_SH, width=3 * SS)  # pocket stitch


def frame(name):
    src = BACKUP / f"{name}.png"
    out = POSES / f"{name}.png"
    im = Image.open(src).convert("RGBA")
    sx = im.width / 362.0
    def X(pts):
        return [(x * sx, y) for x, y in pts]
    # erase both old arms (paddle/stump/same-phase) outside the torso
    im = erase(im, X([(0, 240), (118, 240), (104, 416), (0, 416)]))
    im = erase(im, X([(196, 252), (362, 252), (362, 386), (202, 362)]))
    far_pts, far_fist, near_pts, near_fist = ARMS[name]
    lay, d = layer(im.size)
    # far arm first (behind torso), full length, round elbow + fist
    limb(d, X(far_pts), [37, 33, 27], fill=FAR_SKIN)
    fist(d, far_fist[0] * sx, far_fist[1], 20)
    im = finish(im, lay)
    # locked torso/shirt back over the far-arm root + stripe intact
    im = transplant(im, BACKUP / "arif-walk-3.png",
                    [(86, 260), (150, 246), (228, 254), (246, 398), (84, 398)],
                    pivot=(160, 320), deg=0, dx=int((im.width-362)/2), dy=0)
    lay, d = layer(im.size)
    if name == "arif-walk-opp":
        # knee shading so legs are not flat triangles
        for kx, ky in ((250, 492), (104, 500)):
            d.arc([(kx - 16) * SS, (ky - 12) * SS, (kx + 16) * SS,
                   (ky + 14) * SS], start=20, end=200, fill=SKIN_SH,
                  width=3 * SS)
        d.line(P([(214, 462), (262, 512)]), fill=SKIN_SH, width=3 * SS)
        d.line(P([(128, 466), (92, 514)]), fill=SKIN_SH, width=3 * SS)
    # near arm: tapered, round elbow, separate fist — no paddle slab
    limb(d, X(near_pts), [39, 34, 27])
    fist(d, near_fist[0] * sx, near_fist[1], 20)
    # elbow crease
    ex, ey = near_pts[1]
    d.arc([(ex*sx-14)*SS, (ey-14)*SS, (ex*sx+14)*SS, (ey+14)*SS],
          start=300, end=80, fill=SKIN_SH, width=3*SS)
    hem(d, sx)
    im = finish(im, lay)
    # locked sleeves over both arm roots, tight mask (no seam box)
    dx = int((im.width - 362) / 2)
    im = transplant(im, BACKUP / "arif-walk-3.png",
                    [(56, 244), (112, 236), (136, 268), (126, 318),
                     (84, 330), (54, 300)],
                    pivot=(95, 280), deg=0, dx=dx, dy=0)
    im = transplant(im, BACKUP / "arif-walk-3.png",
                    [(198, 258), (244, 268), (248, 318), (214, 330),
                     (196, 296)],
                    pivot=(225, 292), deg=0, dx=dx, dy=0)
    im.save(out)
    print("wrote", out, im.size, im.getbbox())


def stone():
    out = A / "props/prop-stone.png"
    W, H = 200, 150
    lay, d = layer((W, H))
    body = [(28, 102), (34, 54), (72, 24), (128, 16), (170, 42),
            (182, 90), (156, 126), (94, 136), (48, 126)]
    rpoly(d, body, (158, 150, 142, 255), outline=(80, 72, 64, 255), w=3)
    poly(d, [(72, 24), (128, 16), (152, 52), (102, 72), (60, 56)],
         (196, 188, 178, 255), outline=(138, 130, 120, 255), w=2)
    poly(d, [(102, 72), (152, 52), (182, 90), (156, 126), (112, 118)],
         (132, 124, 116, 255), outline=(100, 94, 86, 255), w=2)
    poly(d, [(48, 126), (94, 136), (156, 126), (138, 110), (70, 110)],
         (110, 102, 94, 255), outline=(86, 80, 72, 255), w=2)
    d.arc([48 * SS, 26 * SS, 132 * SS, 74 * SS], start=180, end=320,
          fill=(236, 230, 220, 220), width=5 * SS)
    for x, y in ((86, 88), (122, 96), (70, 104), (140, 76)):
        d.ellipse([(x - 4) * SS, (y - 3) * SS, (x + 4) * SS,
                   (y + 3) * SS], fill=(120, 112, 104, 255))
    lay.resize((W, H), Image.LANCZOS).save(out)
    print("wrote", out)
    # finger-curl overlay: four fingers wrap the lower front, thumb on
    # the left — stone seated IN the palm, hand visible around it
    lay, d = layer((W, H))
    for i, fx in enumerate((66, 96, 126, 154)):
        d.rounded_rectangle(
            [(fx - 13) * SS, (106 + (i % 2) * 4) * SS,
             (fx + 13) * SS, 140 * SS], radius=12 * SS,
            fill=SKIN, outline=OUT, width=3 * SS // 2)
        d.arc([(fx - 8) * SS, 112 * SS, (fx + 8) * SS, 130 * SS],
              start=300, end=120, fill=SKIN_SH, width=2 * SS)
    d.rounded_rectangle([24 * SS, 82 * SS, 52 * SS, 122 * SS],
                        radius=15 * SS, fill=SKIN, outline=OUT,
                        width=3 * SS // 2)  # thumb
    d.arc([28 * SS, 78 * SS, 48 * SS, 104 * SS], start=270, end=90,
          fill=SKIN_SH, width=2 * SS)
    lay.resize((W, H), Image.LANCZOS).save(
        A / "props/prop-stone-fingers.png")
    print("wrote", A / "props/prop-stone-fingers.png")


if __name__ == "__main__":
    backup()
    for n in ARMS:
        frame(n)
    stone()
