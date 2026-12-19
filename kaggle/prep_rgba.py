"""prep_rgba.py: white-background character picture -> RGBA PNG with a transparent background.

    python kaggle/prep_rgba.py front.jpg front_rgba.png [--tol 18]

TripoSG keeps a real alpha channel and then never runs its BRIA RMBG background
remover (that model is non-commercial, so we must not use it). This makes that alpha
from a plain white background: near-white pixels connected to the picture border
become transparent; white inside the character (eyes, teeth, shoe soles) stays.
Needs Pillow + numpy (Colab/Kaggle have them); uses scipy when available.
"""
import sys
from collections import deque

import numpy as np
from PIL import Image


def background_mask(rgb, tol):
    near_white = (255 - rgb.astype(np.int16)).max(axis=2) <= tol
    try:
        from scipy import ndimage
        lab, _ = ndimage.label(near_white)
        border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        return np.isin(lab, list(border))
    except ImportError:                      # plain flood fill from the border
        h, w = near_white.shape
        bg = np.zeros_like(near_white)
        q = deque((y, x) for y in range(h) for x in (0, w - 1) if near_white[y, x])
        q.extend((y, x) for x in range(w) for y in (0, h - 1) if near_white[y, x])
        while q:
            y, x = q.popleft()
            if bg[y, x] or not near_white[y, x]:
                continue
            bg[y, x] = True
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and near_white[ny, nx]:
                    q.append((ny, nx))
        return bg


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        raise SystemExit(__doc__)
    tol = int(a[a.index('--tol') + 1]) if '--tol' in a else 18
    rgb = np.array(Image.open(a[0]).convert('RGB'))
    bg = background_mask(rgb, tol)
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    share = bg.mean()
    if not 0.02 < share < 0.98:
        raise SystemExit(f'background is {share:.0%} of the picture: use a plain white background '
                         f'with the whole character inside (try --tol)')
    Image.fromarray(np.dstack([rgb, alpha]), 'RGBA').save(a[1])
    print(f'[prep_rgba] {a[1]}: background {share:.0%} transparent, character {1 - share:.0%}')


if __name__ == '__main__':
    main()
