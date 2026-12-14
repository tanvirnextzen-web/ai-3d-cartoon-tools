#!/usr/bin/env python3
"""Blueprint 1.4: eyes_closed overlay PNG per main character.

Transparent full-sprite-size overlay (same canvas as characters/<char>-front.png)
with skin-tone lid + closed-eye arc at the FACE eye positions used by
engine/src/CharacterRig.tsx. CharacterRig renders this sprite during
blinkActive() instead of the old CSS lids. Re-run if front poses change.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "assets-library"
OUT = LIB / "eyes"
# char -> (eyeY frac, [eyeX fracs], skin, eye width frac)
FACE = {
    "arif": (0.250, [0.305, 0.695], (238, 169, 116), 0.18),
    "puchu": (0.290, [0.280, 0.580], (245, 183, 92), 0.20),
    "rasel": (0.225, [0.320, 0.680], (232, 155, 104), 0.17),
    "karim-chacha": (0.175, [0.380, 0.620], (217, 142, 95), 0.13),
}

def main():
    OUT.mkdir(exist_ok=True)
    for char, (ey, exs, skin, ew) in FACE.items():
        base = Image.open(LIB / "characters" / f"{char}-front.png").convert("RGBA")
        w, h = base.size
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for ex in exs:
            cx, cy = ex * w, ey * h
            rx, ry = ew * w / 2, ew * w * 0.50
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=skin + (255,))
            # closed lid arc (downward curve) + lash line
            d.arc([cx - rx * 0.85, cy - ry * 1.5, cx + rx * 0.85, cy + ry * 1.5],
                  start=15, end=165, fill=(74, 44, 23, 255), width=max(3, w // 90))
        ov = ov.filter(ImageFilter.GaussianBlur(0.6))
        ov.save(OUT / f"{char}-eyes-closed.png")
        print(char, ov.size)

if __name__ == "__main__":
    main()
