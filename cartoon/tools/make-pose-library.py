#!/usr/bin/env python3
"""Phase 3 pose library: 3/4/profile heads cropped from LOCKED model sheets.

Side panels of characters/profile/<char>/model-sheet.webp are true
profile heads (front part art can only squash). Crops are de-backgrounded
(flood-fill from crop edges over the cream panel), trimmed, and pasted
into the exact parts-v2 head canvas/bbox so Synfig can swap front<->
profile head at |head_turn|>=0.62 with no scale/anchor change.
Output: assets-library/pose-library/<char>-head-{left,right}.png
+ pose-library.json manifest. No redesign: pixels come from the
locked sheets Tanvir approved.
"""
import json
import os
from collections import deque

os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from PIL import Image

CARTOON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(CARTOON, "assets-library", "pose-library")

# crop boxes (x0,y0,x1,y1) in the 2096x1184 model sheet: head only,
# neck cut included so the swap sits on the torso like the front head.
CROPS = {
    # panel2 = right profile (faces right), panel3 = left (faces left)
    "arif": {"right": (625, 285, 930, 575), "left": (1125, 285, 1435, 575)},
    # panel2 = left profile (faces left), panel3 = right (faces right)
    "puchu": {"left": (555, 400, 790, 675), "right": (1225, 400, 1490, 675)},
}


def debackground(im):
    """Alpha out the cream panel via edge flood fill (colour-gated)."""
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    seeds = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
             (w // 2, 0), (0, h // 2), (w - 1, h // 2)]
    bg = [px[s][:3] for s in seeds]

    def is_bg(c):
        return any(sum((c[i] - b[i]) ** 2 for i in range(3)) < 450
                   for b in bg)

    seen = [[False] * w for _ in range(h)]
    q = deque()
    for x in range(w):
        q += [(x, 0), (x, h - 1)]
    for y in range(h):
        q += [(0, y), (w - 1, y)]
    while q:
        x, y = q.popleft()
        if seen[y][x] or not is_bg(px[x, y][:3]):
            continue
        seen[y][x] = True
        px[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx]:
                q.append((nx, ny))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = {"version": "pose-library-v12", "source": "locked model sheets",
                "swap_at_abs_head_turn": 0.62, "heads": {}}
    for char, sides in CROPS.items():
        sheet = Image.open(os.path.join(
            CARTOON, "characters", "profile", char, "model-sheet.webp"))
        head = Image.open(os.path.join(
            CARTOON, "assets-library", "parts-v2", char, "head.png"))
        bbox = head.getbbox()  # front head placement to match
        for side, box in sides.items():
            crop = debackground(sheet.crop(box))
            cb = crop.getbbox()
            crop = crop.crop(cb)
            # scale into front-head bbox (keep aspect, centre-x, top-y)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            s = min(tw / crop.width, th / crop.height)
            crop = crop.resize((max(1, int(crop.width * s)),
                                max(1, int(crop.height * s))),
                               Image.LANCZOS)
            canvas = Image.new("RGBA", head.size, (0, 0, 0, 0))
            canvas.alpha_composite(
                crop, (bbox[0] + (tw - crop.width) // 2, bbox[1]))
            name = f"{char}-head-{side}.png"
            canvas.save(os.path.join(OUT, name))
            manifest["heads"][name] = {
                "char": char, "side": side, "sheet_crop": list(box),
                "canvas": list(head.size), "bbox": list(canvas.getbbox())}
            print(name, canvas.size, canvas.getbbox())
    json.dump(manifest, open(os.path.join(OUT, "pose-library.json"), "w"),
              indent=1)
    print("manifest", os.path.join(OUT, "pose-library.json"))


if __name__ == "__main__":
    main()
