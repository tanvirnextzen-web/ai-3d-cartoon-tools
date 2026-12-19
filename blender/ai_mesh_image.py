"""ai_mesh_image.py: read the front picture an AI mesh was made from (for import_ai_mesh.py).

TripoSG builds the shape from one front picture, cropped to the character. That picture
lines up with the mesh seen from the front, so it tells us:
  - which colour each part has (shirt, stripe, shorts, skin, hair, shoes, soles), snapped
    to the locked palette of the character and cleaned up so the borders are tidy;
  - where the eyes and the mouth are (dark irises inside white, lips below).
numpy only (no scipy inside Blender). Light.
"""
import math
from collections import deque

import bpy
import numpy as np


def hex_rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def _opp(rgb):
    """Colour space where hue differences count more than light and shade."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return np.stack([(r - g) / math.sqrt(2), (r + g - 2 * b) / math.sqrt(6),
                     0.6 * (r + g + b) / math.sqrt(3)], axis=-1)


class FrontImage:
    """The picture, bottom row first (Blender order), with its character mask."""

    def __init__(self, path):
        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        self.px = px.reshape(h, w, 4)
        a = self.px[..., 3]
        if a.min() > 0.99:                       # no alpha: near-white is background
            a = np.where(self.px[..., :3].min(axis=2) > 0.93, 0.0, 1.0)
        self.mask = a > 0.5
        rows = np.where(self.mask.any(1))[0]
        cols = np.where(self.mask.any(0))[0]
        if not len(rows):
            raise SystemExit(f'{path}: no character found in the picture')
        self.r0, self.r1, self.c0, self.c1 = rows[0], rows[-1], cols[0], cols[-1]
        self.h, self.w = h, w
        self.frame_set = False

    def frame(self, xmin, xmax, zmin, zmax):
        """Mesh front view (x right, z up) <-> character box in the picture."""
        self.x0, self.x1, self.z0, self.z1 = xmin, xmax, zmin, zmax
        self.frame_set = True

    def to_px(self, x, z):
        col = self.c0 + (np.asarray(x) - self.x0) / (self.x1 - self.x0) * (self.c1 - self.c0)
        row = self.r0 + (np.asarray(z) - self.z0) / (self.z1 - self.z0) * (self.r1 - self.r0)
        return col, row

    def to_xz(self, col, row):
        x = self.x0 + (col - self.c0) / (self.c1 - self.c0) * (self.x1 - self.x0)
        z = self.z0 + (row - self.r0) / (self.r1 - self.r0) * (self.z1 - self.z0)
        return x, z

    def sample(self, x, z):
        col, row = self.to_px(x, z)
        c = np.clip(np.round(col).astype(int), 0, self.w - 1)
        r = np.clip(np.round(row).astype(int), 0, self.h - 1)
        return self.px[r, c, :3], self.mask[r, c]


# --------------------------------------------------------------------------
# colours
# --------------------------------------------------------------------------
def palette_of(spec):
    """Label -> locked colour of this character (only what it wears)."""
    top, bottom, shoes = spec.get('top', {}), spec.get('bottom', {}), spec.get('shoes') or {}
    pal = {'skin': spec['skin'], 'hair': spec.get('hair', '#2b1a12'),
           'top': top.get('color'), 'stripe': top.get('stripe'),
           'bottom': bottom.get('color'), 'shoes': shoes.get('color'), 'sole': shoes.get('sole')}
    return {k: hex_rgb(v) for k, v in pal.items() if v}


ZONES = {'head': ('skin', 'hair'),
         'body': ('skin', 'top', 'stripe', 'bottom'),
         'legs': ('skin', 'bottom', 'shoes', 'sole')}


def label_vertices(img, co, normals, knots, pal):
    """One colour label per vertex: picture colour at its (x, z), snapped to the palette
    allowed in its zone (head / body / legs). The back of the head is hair."""
    names = list(pal)
    _, crotch, neck, top = knots
    rgb, inside = img.sample(co[:, 0], co[:, 2])
    o = _opp(rgb)
    lab = np.full(len(co), -1, dtype=np.int64)
    for zone, allowed in ZONES.items():
        idx = [names.index(n) for n in allowed if n in pal]
        if not idx:
            continue
        if zone == 'head':
            sel = co[:, 2] >= neck
        elif zone == 'body':
            sel = (co[:, 2] >= crotch) & (co[:, 2] < neck)
        else:
            sel = co[:, 2] < crotch
        sel &= inside
        if not sel.any():
            continue
        po = _opp(np.array([pal[names[i]] for i in idx]))
        d = np.linalg.norm(o[sel][:, None, :] - po[None, :, :], axis=2)
        lab[sel] = np.array(idx)[d.argmin(1)]
    if 'hair' in pal:
        back = (co[:, 2] > neck + 0.12 * (top - neck)) & (normals[:, 1] > 0.25)
        lab[back] = names.index('hair')
    return names, lab


def smooth_labels(lab, edges, passes=4):
    """Majority vote with the neighbours: tidy borders, fill unlabelled vertices."""
    n, k = len(lab), max(1, int(lab.max()) + 1)
    for _ in range(passes):
        cnt = np.zeros((n, k))
        ok = lab >= 0
        cnt[np.where(ok)[0], lab[ok]] += 1.0
        for a, b in ((0, 1), (1, 0)):
            e = edges[lab[edges[:, b]] >= 0]
            np.add.at(cnt, (e[:, a], lab[e[:, b]]), 1.0)
        has = cnt.sum(1) > 0
        lab = np.where(has, cnt.argmax(1), -1)
    return lab


# --------------------------------------------------------------------------
# face features
# --------------------------------------------------------------------------
def _components(mask, max_size):
    """Connected groups of True pixels (4-neighbour), smaller than max_size."""
    seen = np.zeros_like(mask)
    h, w = mask.shape
    out = []
    for r0, c0 in zip(*np.nonzero(mask)):
        if seen[r0, c0]:
            continue
        q, pts = deque([(r0, c0)]), []
        seen[r0, c0] = True
        while q:
            r, c = q.popleft()
            pts.append((r, c))
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < h and 0 <= cc < w and mask[rr, cc] and not seen[rr, cc]:
                    seen[rr, cc] = True
                    q.append((rr, cc))
        if len(pts) < max_size:
            out.append(np.array(pts))
    return out


def detect_face(img, head_z0, head_z1):
    """Eye centres, iris radius and mouth centre in mesh (x, z), or None if not found."""
    _, ra = img.to_px(0.0, head_z0)
    _, rb = img.to_px(0.0, head_z1)
    ra, rb = int(max(0, ra)), int(min(img.h - 1, rb))
    if rb - ra < 20:
        return None
    sub, m = img.px[ra:rb, :, :3], img.mask[ra:rb]
    cols = np.where(m.any(0))[0]
    ca, cb = cols[0], cols[-1] + 1
    sub, m = sub[:, ca:cb], m[:, ca:cb]
    lum = sub @ np.array([0.299, 0.587, 0.114])
    sat = sub.max(2) - sub.min(2)
    dark = (lum < 0.2) & m
    white = (lum > 0.78) & (sat < 0.18) & m
    eyes = []
    for pts in _components(dark, max_size=int(0.03 * dark.size)):
        if len(pts) < 12:
            continue
        rc, cc = pts.mean(0)
        req = math.sqrt(len(pts) / math.pi)
        hits = 0
        for k in range(16):
            a = 2 * math.pi * k / 16
            rr, cx = int(round(rc + 1.9 * req * math.sin(a))), int(round(cc + 1.9 * req * math.cos(a)))
            if 0 <= rr < white.shape[0] and 0 <= cx < white.shape[1] and white[rr, cx]:
                hits += 1
        if hits >= 4:                                  # dark blob with white around: an eye
            eyes.append((len(pts), rc, cc, req))
    best = None
    for i, a in enumerate(eyes):
        for b in eyes[i + 1:]:
            if abs(a[1] - b[1]) < 1.5 * max(a[3], b[3]) and abs(a[2] - b[2]) > 3 * max(a[3], b[3]):
                score = a[0] + b[0]
                if best is None or score > best[0]:
                    best = (score, a, b)
    if best is None:
        return None
    _, a, b = best
    L, R = (a, b) if a[2] > b[2] else (b, a)          # +X is to the right in the picture
    sep = L[2] - R[2]
    row_e, col_mid = (L[1] + R[1]) / 2, (L[2] + R[2]) / 2
    # mouth: lips (strong red) or a dark line, centred below the eyes
    r_lo, r_hi = int(max(0, row_e - 1.4 * sep)), int(max(0, row_e - 0.35 * sep))
    c_lo, c_hi = int(max(0, col_mid - 0.35 * sep)), int(min(sub.shape[1], col_mid + 0.35 * sep))
    mouth = None
    if r_hi - r_lo > 3 and c_hi - c_lo > 3:
        w = sub[r_lo:r_hi, c_lo:c_hi]
        lw = lum[r_lo:r_hi, c_lo:c_hi]
        lips = ((w[..., 0] > 1.7 * w[..., 1]) | (lw < 0.25)) & m[r_lo:r_hi, c_lo:c_hi]
        comps = [p for p in _components(lips, max_size=lips.size) if len(p) >= 6]
        if comps:
            p = max(comps, key=len).mean(0)
            mouth = (r_lo + p[0], c_lo + p[1])

    def xz(row, col):
        return img.to_xz(ca + col, ra + row)
    out = {'eye_L': xz(L[1], L[2]), 'eye_R': xz(R[1], R[2]),
           'iris_r': (img.to_xz(ca + L[3], 0)[0] - img.to_xz(ca, 0)[0])}
    out['mouth'] = xz(*mouth) if mouth else None
    return out
