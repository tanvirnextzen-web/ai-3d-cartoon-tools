#!/usr/bin/env python3
"""Arif opposite-stride walk art from walk-3 (all 3 cycle drawings share
one stride: near leg forward / near arm back). Limbs are cut out and
rotated about hip/shoulder to the opposite phase (near leg back, far
leg forward, near arm forward, far arm back), far limbs behind torso,
near limbs in front, shorts/sleeve restored over the roots. Output:
candidates/poses/arif-walk-opp.png (same canvas as walk-3)."""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from pathlib import Path

CARTOON = Path(__file__).resolve().parent.parent
SRC = CARTOON / "assets-library/candidates/poses/arif-walk-3.png"
OUT = CARTOON / "assets-library/candidates/poses/arif-walk-opp.png"
src = Image.open(SRC).convert("RGBA")
W, H = src.size

def mask(poly, erode=0, expand=0):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    if expand: m = m.filter(ImageFilter.MaxFilter(expand * 2 + 1))
    if erode: m = m.filter(ImageFilter.MinFilter(erode * 2 + 1))
    return m

def masked(poly, erode=2):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(src, (0, 0), mask(poly, erode))
    return out

def rot(layer, pivot, deg, dx=0, dy=0):
    r = layer.rotate(deg, center=pivot, resample=Image.BICUBIC)
    if dx or dy:
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        c.alpha_composite(r, (dx, dy)); return c
    return r

NEAR_ARM = [(50,268),(95,282),(80,352),(62,408),(24,402),(36,320)]
FAR_ARM  = [(198,278),(262,288),(362,305),(362,380),(238,362),(202,328)]
NEAR_LEG = [(162,432),(238,448),(252,500),(345,536),(340,586),(232,582),(182,510),(152,464)]
FAR_LEG  = [(92,440),(152,452),(108,515),(72,540),(78,588),(0,580),(34,505),(64,460)]

base = src.copy()
erase = Image.new("L", (W, H), 0)
for p in (NEAR_ARM, FAR_ARM, NEAR_LEG, FAR_LEG):
    erase = Image.composite(Image.new("L", (W, H), 255), erase, mask(p, expand=3))
base.putalpha(Image.composite(Image.new("L", (W, H), 0), base.getchannel("A"), erase))

out = base.copy()
out.alpha_composite(rot(masked(FAR_LEG), (145,455), 58, dx=26))    # far leg forward
out.alpha_composite(rot(masked(FAR_ARM), (212,305), -105, dx=-28)) # far arm back
out.alpha_composite(masked([(62,245),(225,245),(245,360),(232,455),(125,455),(72,390)], 0))
out.alpha_composite(rot(masked(NEAR_LEG), (190,455), -84))         # near leg back
out.alpha_composite(rot(masked(NEAR_ARM), (70,290), 82, dx=34))    # near arm forward
out.alpha_composite(masked([(80,388),(230,388),(234,462),(122,462),(84,432)], 0))  # shorts over roots
out.alpha_composite(masked([(48,262),(105,278),(92,322),(52,318)], 0))             # sleeve cap

# clean: kill faint matting + small disconnected shards
a = np.array(out)
a[a[:, :, 3] < 70] = 0
try:
    from scipy import ndimage
    lab, n = ndimage.label(a[:, :, 3] > 10)
    sizes = ndimage.sum(a[:, :, 3] > 10, lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= 700])
    a[~keep] = 0
except ImportError:
    pass
Image.fromarray(a).save(OUT)
print("wrote", OUT)
