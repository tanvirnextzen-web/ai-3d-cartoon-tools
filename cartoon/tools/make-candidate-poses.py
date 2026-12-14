#!/usr/bin/env python3
"""Blueprint 1.5: cut candidate expression/walk sheets into transparent poses.

Sheets are generated candidates (assets-library/candidates/*.png, white bg).
rembg (isnet-anime) removes bg+ground shadow for the whole sheet, then the
grid is split and each cell alpha-trimmed. Output goes to
candidates/poses/ — locked model sheets / installed expressions are NOT
overwritten (show/lock rule: Tanvir locks, then install).
Walk mid_pass for rasel/karim reuses the locked side pose (legs together =
passing position) because the generator returned stride variants only;
arif mid is the generated narrower stride. Documented in candidates/README.
"""
import shutil, subprocess, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CAND = ROOT / "assets-library" / "candidates"
POSES = CAND / "poses"
REMBG = Path.home() / ".local/share/rembg-venv/bin/rembg"

SHEETS = [
    # (sheet glob, cols, rows, names row-major)
    ("media-generation-rasel-expression-candidate-0-*.png", 3, 2,
     ["rasel-angry", "rasel-laughing", "rasel-shocked",
      "rasel-confused", "rasel-happy", "rasel-teasing"]),
    ("media-generation-karim-expression-candidate-0-*.png", 3, 2,
     ["karim-chacha-angry", "karim-chacha-laughing", "karim-chacha-shocked",
      "karim-chacha-confused", "karim-chacha-happy", "karim-chacha-worried"]),
    # walk v2: row1 arif x3, row2 rasel x2 + karim x2 (4 cols bottom)
    ("media-generation-walk-cycle-candidate-v2-0-*.png", 0, 0, []),
]

def rembg_sheet(src: Path) -> Image.Image:
    out = CAND / (src.stem + "-cutout.png")
    if not out.exists():
        subprocess.run([str(REMBG), "i", "-m", "isnet-anime", str(src), str(out)],
                       check=True)
    return Image.open(out).convert("RGBA")

def keep_largest(cell):
    """Drop stray fragments from neighbouring grid cells (keep biggest blob)."""
    import numpy as np
    a = np.array(cell.split()[3]) > 40
    seen = np.zeros_like(a)
    best = []
    ys, xs = np.nonzero(a)
    pts = set(zip(ys.tolist(), xs.tolist()))
    while pts:
        seed = pts.pop()
        stack, comp = [seed], [seed]
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    n = (y + dy, x + dx)
                    if n in pts:
                        pts.discard(n); stack.append(n); comp.append(n)
        if len(comp) > len(best):
            best = comp
    mask = np.zeros_like(a)
    for y, x in best:
        mask[y, x] = True
    alpha = np.array(cell.split()[3])
    alpha[~mask] = 0
    cell.putalpha(Image.fromarray(alpha))
    return cell

def save_trim(im: Image.Image, box, name: str):
    cell = keep_largest(im.crop(box))
    bbox = cell.split()[3].getbbox()
    if not bbox:
        print("EMPTY", name); return
    cell = cell.crop(bbox)
    # drop faint shadow remnants: alpha < 40 -> 0, re-trim
    a = cell.split()[3].point(lambda v: 0 if v < 40 else v)
    cell.putalpha(a)
    bbox = a.getbbox()
    if bbox:
        cell = cell.crop(bbox)
    cell.save(POSES / f"{name}.png")
    print(name, cell.size)

def main():
    POSES.mkdir(parents=True, exist_ok=True)
    for glob, cols, rows, names in SHEETS:
        src = sorted(CAND.glob(glob))[0]
        im = rembg_sheet(src)
        w, h = im.size
        print(src.name, im.size)
        if cols:
            for i, name in enumerate(names):
                c, r = i % cols, i // cols
                save_trim(im, (c * w // cols, r * h // rows,
                               (c + 1) * w // cols, (r + 1) * h // rows), name)
        else:
            # walk: top half 3 arif; bottom half rasel,rasel,karim,karim
            for i, name in enumerate(["arif-walk-1", "arif-walk-2", "arif-walk-3"]):
                save_trim(im, (i * w // 3, 0, (i + 1) * w // 3, h // 2), name)
            # custom x bounds: rasel-walk-3 hand crosses the 960 grid line
            bounds = [(0, 480), (480, 1010), (1010, 1440), (1440, w)]
            for (x0, x1), name in zip(bounds, ["rasel-walk-1", "rasel-walk-3",
                                      "karim-chacha-walk-1", "karim-chacha-walk-3"]):
                save_trim(im, (x0, h // 2, x1, h), name)
    # mid_pass from locked side poses (legs together under body)
    lib = ROOT / "assets-library" / "characters"
    for char in ["rasel", "karim-chacha"]:
        shutil.copy(lib / f"{char}-right.png", POSES / f"{char}-walk-2.png")
        print(f"{char}-walk-2 (locked side pose = passing)")

if __name__ == "__main__":
    main()
