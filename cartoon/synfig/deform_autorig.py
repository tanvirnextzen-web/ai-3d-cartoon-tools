"""Automatic deform rigs for locked drawings (no hand measuring).

Hand-tuned drawings in assets-library/rigs/deform-rigs.json always win;
this module fills in every other drawing listed in that file's "_cast"
section (views, usable expressions, locomotion cycles) so any character
can act in a deform scene.

Per drawing it measures, from the drawing's own alpha:
- the main body (largest connected blob; detached symbols such as "?",
  "!" or sparkles are kept on their own "fx" bone so they ride the head
  instead of being dropped),
- feet (ground contact) and art_h (feet to top of head),
- a body bone (feet -> neck) and a head bone (neck -> head top); the
  neck comes from the anchors' eye/mouth when known, else a species
  default fraction,
- two leg bones when the legs are separated by a gap (front/back views),
- capsule radii from the pixels nearest each bone, so every opaque
  pixel lies inside a capsule (Synfig drops anything outside),
- eye boxes for generated blinks (front views with anchors only, each
  box sanity-checked), mouth position for lip-sync, and named joints
  (head, mouth, handL/handR, footL/footR) for props and the timeline.

Scale across drawings: humans stand in every view, so art_h is the
measured height. Animals change silhouette between sitting/standing/
running, so their views carry "rel_h" (body height in that drawing /
height in the front drawing, matched by head size) in "_cast".
"""
import json
import math
from collections import deque

from PIL import Image

ALPHA_MIN = 40
DOWN = 3            # analysis grid (px) for blobs and capsule radii


def _mask(im):
    a = im.getchannel("A")
    w, h = a.size
    small = a.resize((max(1, w // DOWN), max(1, h // DOWN)), Image.BOX)
    sw, sh = small.size
    px = small.load()
    return [[px[x, y] >= ALPHA_MIN for x in range(sw)] for y in range(sh)]


def _blobs(mask):
    """Connected components (8-way) of the analysis grid."""
    h, w = len(mask), len(mask[0])
    seen = [[False] * w for _ in range(h)]
    out = []
    for y in range(h):
        for x in range(w):
            if not mask[y][x] or seen[y][x]:
                continue
            q, cells = deque([(x, y)]), []
            seen[y][x] = True
            while q:
                cx, cy = q.popleft()
                cells.append((cx, cy))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] \
                                and not seen[ny][nx]:
                            seen[ny][nx] = True
                            q.append((nx, ny))
            out.append(cells)
    out.sort(key=len, reverse=True)
    return out


def _seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy)
                     / (vx * vx + vy * vy or 1.0)))
    return math.hypot(px - ax - vx * t, py - ay - vy * t)


def _cap_dist(px, py, cap):
    """(distance to the capsule centre line, capsule radius there)."""
    _p, (ax, ay), (bx, by), r0, r1 = cap[:5]
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy)
                     / (vx * vx + vy * vy or 1.0)))
    return (math.hypot(px - ax - vx * t, py - ay - vy * t),
            r0 + (r1 - r0) * t)


def cover_art(im, bones):
    """Grow capsule radii so every opaque pixel lies in some capsule.

    Synfig's skeleton_deformation drops pixels outside every bone
    capsule, so a hand-tuned rig with a misplaced or thin bone silently
    cuts locked art (v38: Arif's back arm, front hand, toes and hair
    were missing in all three walk drawings). Each uncovered pixel goes
    to its nearest bone, whose radius grows just enough to reach it.
    Returns (bones, number of grid cells that were uncovered)."""
    mask = _mask(im)
    out = {n: list(c) for n, c in bones.items()}
    need = {}
    missed = 0
    for gy, row in enumerate(mask):
        for gx, on in enumerate(row):
            if not on:
                continue
            px, py = (gx + 0.5) * DOWN, (gy + 0.5) * DOWN
            best, bd = None, 1e9
            inside = False
            for n, c in out.items():
                d, r = _cap_dist(px, py, c)
                if d <= r:
                    inside = True
                    break
                if d < bd:
                    best, bd = n, d
            if inside:
                continue
            missed += 1
            need[best] = max(need.get(best, 0.0), bd + DOWN * 1.5 + 3)
    for n, r in need.items():
        c = out[n]
        c[3] = round(max(c[3], r), 1)
        c[4] = round(max(c[4], r), 1)
    return out, missed


def _skin_near(px, w, h, cx, cy, r):
    """Median colour of opaque pixels on a ring around (cx, cy)."""
    ring = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        x, y = int(cx + r * math.cos(a)), int(cy + r * math.sin(a))
        if 0 <= x < w and 0 <= y < h and px[x, y][3] > 200:
            ring.append(px[x, y][:3])
    if not ring:
        return None
    ring.sort(key=sum)
    return ring[len(ring) // 2]


def find_eye_box(im, cx, cy, size_hint):
    """Eye box (incl. outline) around an anchor eye centre: the blob of
    pixels that differ from the surrounding skin, grown from the centre.
    None when the result does not look like an eye."""
    px = im.load()
    w, h = im.size
    skin = _skin_near(px, w, h, cx, cy, size_hint * 1.25)
    if skin is None:
        return None
    lim = int(size_hint * 1.1)

    def is_eye(x, y):
        r, g, b, a = px[x, y]
        if a < 200:
            return False
        return abs(r - skin[0]) + abs(g - skin[1]) + abs(b - skin[2]) > 90

    start = None
    for rad in range(0, int(size_hint * 0.5)):
        for dx, dy in ((0, 0), (rad, 0), (-rad, 0), (0, rad), (0, -rad)):
            x, y = int(cx + dx), int(cy + dy)
            if 0 <= x < w and 0 <= y < h and is_eye(x, y):
                start = (x, y)
                break
        if start:
            break
    if not start:
        return None
    q, seen = deque([start]), {start}
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) in seen or not (0 <= nx < w and 0 <= ny < h):
                continue
            if abs(nx - cx) > lim or abs(ny - cy) > lim:
                continue
            if is_eye(nx, ny):
                seen.add((nx, ny))
                q.append((nx, ny))
    xs = [p[0] for p in seen]
    ys = [p[1] for p in seen]
    box = [min(xs), min(ys), max(xs) + 1, max(ys) + 1]
    bw, bh = box[2] - box[0], box[3] - box[1]
    if not (0.35 * size_hint <= bw <= 2.0 * size_hint
            and 0.35 * size_hint <= bh <= 2.2 * size_hint
            and 0.45 <= bw / bh <= 2.2):
        return None
    if bw >= 2 * lim - 2 or bh >= 2 * lim - 2:   # leaked into hair/brow
        return None
    return box


def _row_center(mask, y, x0=0, x1=None):
    row = mask[y]
    x1 = len(row) if x1 is None else x1
    xs = [x for x in range(x0, x1) if row[x]]
    return (sum(xs) / len(xs)) if xs else None


def build(im, meta, anchors=None):
    """Drawing dict (same shape as a hand-tuned one) for a locked image.

    meta: {"species": "human"|"animal", "view": "front"|"left"|...,
           "rel_h": float, "front_art_h": float(optional),
           "mouth": {"mx","my","mw","front_size"} (optional)}
    anchors: anchors.json pose entry for this exact image, or None."""
    w, h = im.size
    mask = _mask(im)
    blobs = _blobs(mask)
    if not blobs:
        raise ValueError("empty drawing")
    main = set(blobs[0])
    mxs = [c[0] for c in main]
    mys = [c[1] for c in main]
    bx0, bx1 = min(mxs) * DOWN, (max(mxs) + 1) * DOWN
    by0, by1 = min(mys) * DOWN, (max(mys) + 1) * DOWN
    # small blobs touching the main box belong to the body (whisker
    # tips, a detached tail tip); the rest are symbols -> fx bone
    body_cells, fx_cells = set(main), []
    for b in blobs[1:]:
        bxs = [c[0] * DOWN for c in b]
        bys = [c[1] * DOWN for c in b]
        inside = (min(bxs) >= bx0 - 6 and max(bxs) <= bx1 + 6
                  and min(bys) >= by0 - 6)
        (body_cells.update(b) if inside else fx_cells.extend(b))
    species = meta.get("species", "human")
    view = meta.get("view", "front")

    # feet: bottom of the main body, x = centre of the lowest rows
    bot, topc = max(mys), min(mys)
    lim_low = bot - max(2, (bot - topc) // 40)
    low = [c[0] for c in main if c[1] >= lim_low]
    feet = [round((sum(low) / len(low) + 0.5) * DOWN), by1]
    height_px = by1 - by0
    art_h = height_px / float(meta.get("rel_h", 1.0))

    # neck height
    if anchors and view == "front":
        ey = anchors["eyeY"] * h
        my = anchors["mouthY"] * h
        k = 1.9 if species == "human" else 0.9
        neck_y = my + k * (my - ey)
    else:
        frac = 0.42 if species == "human" else 0.50
        if view in ("left", "right") and species == "animal":
            frac = 0.55
        neck_y = by0 + frac * height_px
    neck_y = max(by0 + 0.2 * height_px, min(by0 + 0.75 * height_px, neck_y))
    gy = min(len(mask) - 1, int(neck_y / DOWN))
    if view in ("left", "right") and species == "animal":
        # head sits at the facing end: centre of the top part on that side
        top_cells = [c for c in main if c[1] * DOWN < neck_y]
        xs = sorted(c[0] for c in top_cells)
        side = meta.get("faces", "right")
        cut = xs[len(xs) // 2] if xs else 0
        head_cells = [c for c in top_cells if
                      (c[0] >= cut if side == "right" else c[0] <= cut)]
        hx = sum(c[0] for c in head_cells) / len(head_cells) * DOWN
        neck = [hx, neck_y]
        head_top = [hx, min(c[1] for c in head_cells) * DOWN]
    else:
        cxn = _row_center(mask, gy)
        neck = [(cxn + 0.5) * DOWN if cxn is not None else feet[0], neck_y]
        top_rows = [c[0] for c in main if c[1] <= topc + 2]
        head_top = [(sum(top_rows) / len(top_rows) + 0.5) * DOWN, by0]

    bones = {"body": [None, [feet[0], feet[1] + 8], [neck[0], neck[1] + 6]],
             "head": ["body", [neck[0], neck[1] + 6], [head_top[0], head_top[1]]]}

    # legs: a transparent gap between two runs near the feet
    if species == "human" and view in ("front", "back"):
        yrow = int((by1 - 0.05 * height_px) / DOWN)
        row = mask[min(yrow, len(mask) - 1)]
        runs, x = [], 0
        while x < len(row):
            if row[x]:
                s = x
                while x < len(row) and row[x]:
                    x += 1
                runs.append((s, x))
            x += 1
        runs = [r for r in runs if (r[1] - r[0]) * DOWN > 0.04 * w]
        if len(runs) == 2:
            gap = (runs[0][1], runs[1][0])
            hip = yrow
            while hip > 0 and not any(mask[hip][gap[0]:gap[1]]) \
                    and (yrow - hip) * DOWN < 0.28 * height_px:
                hip -= 1
            hip_y = (hip + 1) * DOWN
            if (by1 - hip_y) > 0.08 * height_px:
                for name, (s, e) in (("legL", runs[0]), ("legR", runs[1])):
                    lx = (s + e) / 2 * DOWN
                    bones[name] = ["body", [lx, hip_y], [lx, by1]]
    if fx_cells:
        fx = [(c[0] + 0.5) * DOWN for c in fx_cells], \
             [(c[1] + 0.5) * DOWN for c in fx_cells]
        cx = sum(fx[0]) / len(fx[0])
        cy = sum(fx[1]) / len(fx[1])
        bones["fx"] = ["head", [head_top[0], head_top[1]], [cx, cy]]

    # capsule radii: every pixel goes to its nearest bone
    rad = {n: 4.0 for n in bones}
    cells = [(c, False) for c in body_cells] + [(c, True) for c in fx_cells]
    for (cx, cy), is_fx in cells:
        px, py = (cx + 0.5) * DOWN, (cy + 0.5) * DOWN
        names = ["fx"] if is_fx else [n for n in bones if n != "fx"]
        best, bd = None, 1e9
        for n in names:
            _p, a, b = bones[n][:3]
            d = _seg_dist(px, py, a[0], a[1], b[0], b[1])
            if d < bd:
                best, bd = n, d
        rad[best] = max(rad[best], bd + DOWN * 1.5 + 3)
    out_bones = {}
    for n, (p, a, b) in bones.items():
        out_bones[n] = [p, [round(a[0], 1), round(a[1], 1)],
                        [round(b[0], 1), round(b[1], 1)],
                        round(rad[n], 1), round(rad[n], 1)]

    d = {"feet": feet, "art_h": round(art_h, 1), "bones": out_bones,
         "auto": True, "view": view}
    if "faces" in meta:
        d["faces"] = meta["faces"]

    # eyes -> blink boxes: measured boxes from _cast win; else the
    # pupil-pair finder (front views; anchor eye centres are too rough)
    if meta.get("blink_eyes"):
        d["blink_eyes"] = meta["blink_eyes"]
    elif view == "front" and not meta.get("expression"):
        found = find_eyes(im, head_top[1], neck[1] + 6, neck[0])
        if found:
            d["blink_eyes"] = found
    # joints (drawing px)
    hc = [(neck[0] + head_top[0]) / 2, (neck[1] + head_top[1]) / 2]
    joints = {"head": hc, "footL": [feet[0] - 0.16 * (bx1 - bx0), by1],
              "footR": [feet[0] + 0.16 * (bx1 - bx0), by1]}
    if anchors:
        joints["mouth"] = [anchors["mouthX"] * w, anchors["mouthY"] * h]
        hx, hy = anchors["handX"] * w, anchors["handY"] * h
        other = [w - hx, hy]
        if hx >= w / 2:
            joints["handR"], joints["handL"] = [hx, hy], other
        else:
            joints["handL"], joints["handR"] = [hx, hy], other
    else:
        joints["mouth"] = [hc[0], neck[1] - 0.30 * (neck[1] - head_top[1])]
        yh = by0 + (0.55 if species == "human" else 0.80) * height_px
        joints["handL"] = [bx0 + 0.06 * (bx1 - bx0), yh]
        joints["handR"] = [bx1 - 0.06 * (bx1 - bx0), yh]
    joints["pawL"], joints["pawR"] = joints["handL"], joints["handR"]
    d["joints"] = {k: [round(v[0], 1), round(v[1], 1)]
                   for k, v in joints.items()}
    # lip-sync mouth slot: only on the exact image the viseme set was
    # measured on (mouths/anchors.json front_png, same pixel size)
    # v38: explicit per-drawing mouth slot (side/cycle drawings) so
    # baked open mouths are gated by speaking windows like front
    slot = meta.get("mouth_slot")
    if slot:
        d["mouth"] = {"x": slot[0], "y": slot[1], "w": slot[2]}
    mouth = meta.get("mouth")
    if mouth and view == "front" and (w, h) == tuple(mouth["front_size"]):
        d["mouth"] = {"x": round(mouth["mx"] * w, 1),
                      "y": round(mouth["my"] * h, 1),
                      "w": round(mouth["mw"] * w, 1)}
    return d


def bone_for_point(d, x, y):
    """Name of the bone whose capsule centre line is nearest (x, y)."""
    best, bd = None, 1e9
    for n, (_p, a, b, _r, _t) in d["bones"].items():
        dd = _seg_dist(x, y, a[0], a[1], b[0], b[1])
        if dd < bd:
            best, bd = n, dd
    return best


def dump(d):
    return json.dumps(d, ensure_ascii=False)


def drawing_source(char, key, cast_entry):
    """Locked image path (relative to assets-library) for a cast key."""
    v = cast_entry.get("views", {}).get(key)
    if v and v.get("src"):
        return v["src"]
    if v is not None:
        return f"characters/{char}-{key}.png"
    if key in cast_entry.get("expressions", []):
        return f"expressions/{char}-{key}.png"
    raise KeyError(f"{char}: {key!r} is not in _cast")


def library(hand, assets, cache_path):
    """Hand-tuned rigs + auto rigs for every _cast drawing.

    Auto results are cached in cache_path keyed by the image mtime and
    this module's mtime, so editing either rebuilds just what changed."""
    import os
    cast = hand.get("_cast", {})
    anchors = json.loads((assets / "characters" / "anchors.json")
                         .read_text(encoding="utf-8")).get("poses", {})
    mouths = json.loads((assets / "mouths" / "anchors.json")
                        .read_text(encoding="utf-8")).get("characters", {})
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    me = os.path.getmtime(__file__)
    changed = False
    out = {k: v for k, v in hand.items()}
    for char, ce in cast.items():
        if char.startswith("_"):
            continue
        rig = out.setdefault(char, {"default": "front", "drawings": {}})
        rig.setdefault("default", "front")
        rig.setdefault("breath", 0.010 if ce.get("species") == "human"
                       else 0.012)
        rig["species"] = ce.get("species", "human")
        rig["cycles"] = ce.get("cycles", {})
        rig["mouths"] = ce.get("mouths")
        keys = list(ce.get("views", {})) + list(ce.get("expressions", []))
        if "front" not in rig["drawings"] and "front" not in keys:
            keys.insert(0, "front")
            ce.setdefault("views", {})["front"] = {}
        for key in keys:
            if key in rig["drawings"]:
                continue        # hand-tuned wins
            src = drawing_source(char, key, ce)
            path = assets / src
            if not path.exists():
                continue
            meta = dict(ce.get("views", {}).get(key, {}))
            meta["species"] = ce.get("species", "human")
            meta["expression"] = key in ce.get("expressions", [])
            meta["view"] = ("front" if key in ce.get("expressions", [])
                            else key if key in ("front", "back", "left",
                                                "right") else "side")
            if meta["view"] == "side":
                meta["view"] = "left" if meta.get("faces") == "left" \
                    else "right"
            m = mouths.get(ce.get("mouths") or "")
            if m and src == m.get("front_png"):
                meta["mouth"] = {"mx": m["mx"], "my": m["my"], "mw": m["mw"],
                                 "front_size": m["front_size"]}
            an = anchors.get(f"{char}-{key}")
            if an and an.get("source") != src:
                an = None       # anchors measured on a different image
            stamp = f"{os.path.getmtime(path)}|{me}|{json.dumps(meta, sort_keys=True)}|{bool(an)}"
            ck = f"{char}/{key}"
            if cache.get(ck, {}).get("stamp") == stamp:
                d = cache[ck]["d"]
            else:
                d = build(Image.open(path).convert("RGBA"), meta, an)
                cache[ck] = {"stamp": stamp, "d": d}
                changed = True
            d = dict(d)
            d["source"] = src
            if "faces" in meta:
                d["faces"] = meta["faces"]
            if meta.get("expression") and meta["species"] == "human" \
                    and "front" in rig["drawings"]:
                d["art_h"] = rig["drawings"]["front"]["art_h"]
            rig["drawings"][key] = d
    for char, rig in out.items():
        if char.startswith("_"):
            continue
        # a hand-tuned drawing whose PNG is not on this machine (art is
        # gitignored, synced separately) is dropped with a warning; the
        # actor falls back to its other drawings instead of the whole
        # library failing to load
        gone = [k for k, d in rig["drawings"].items()
                if not (assets / d["source"]).exists()]
        if gone:
            import warnings
            warnings.warn(f"deform rig {char}: missing art, dropped "
                          + ", ".join(f"{k} ({rig['drawings'][k]['source']})"
                                      for k in gone))
            rig["drawings"] = {k: d for k, d in rig["drawings"].items()
                               if k not in gone}
            cyc = {}
            for name, frames in (rig.get("cycles") or {}).items():
                frames = [f for f in frames if f in rig["drawings"]]
                if len(frames) >= 2:
                    cyc[name] = frames
            rig["cycles"] = cyc
            if rig.get("default") not in rig["drawings"]:
                rig["default"] = "front"
        ce = cast.get(char, {})
        m = mouths.get(ce.get("mouths") or "")
        for key, d in rig["drawings"].items():
            d.setdefault("view", "front")
            if d.get("auto") or ("joints" in d and "mouth" in d):
                continue
            # hand-tuned drawing: keep its bones, take joints and the
            # lip-sync mouth slot from the same measurements
            path = assets / d["source"]
            meta = {"species": ce.get("species", "human"),
                    "view": d["view"], "blink_eyes": [[0, 0, 1, 1]]}
            if m and d["source"] == m.get("front_png"):
                meta["mouth"] = {"mx": m["mx"], "my": m["my"],
                                 "mw": m["mw"], "front_size": m["front_size"]}
            an = anchors.get(f"{char}-{key}")
            if an and an.get("source") != d["source"]:
                an = None
            stamp = f"{os.path.getmtime(path)}|{me}|{json.dumps(meta, sort_keys=True)}|{bool(an)}"
            ck = f"{char}/{key}/hand"
            if cache.get(ck, {}).get("stamp") != stamp:
                b = build(Image.open(path).convert("RGBA"), meta, an)
                cache[ck] = {"stamp": stamp,
                             "d": {"joints": b["joints"],
                                   "mouth": b.get("mouth")}}
                changed = True
            got = cache[ck]["d"]
            d.setdefault("joints", got["joints"])
            if got.get("mouth") and "mouth" not in d:
                d["mouth"] = got["mouth"]
    # no locked pixel may fall outside every capsule (hand-tuned rigs;
    # auto rigs are fitted by construction)
    for char, rig in out.items():
        if char.startswith("_"):
            continue
        for key, d in rig["drawings"].items():
            if d.get("auto"):
                continue
            path = assets / d["source"]
            # no locked pixel may fall outside every capsule
            cstamp = f"{os.path.getmtime(path)}|{me}|" + \
                json.dumps(d["bones"], sort_keys=True)
            cck = f"{char}/{key}/cover"
            if cache.get(cck, {}).get("stamp") != cstamp:
                fixed, missed = cover_art(
                    Image.open(path).convert("RGBA"), d["bones"])
                cache[cck] = {"stamp": cstamp, "bones": fixed,
                              "missed": missed}
                changed = True
            if cache[cck]["missed"]:
                import warnings
                grown = {n: c[3:5] for n, c in cache[cck]["bones"].items()
                         if c[3:5] != list(d["bones"][n][3:5])}
                warnings.warn(f"deform rig {char}/{key}: "
                              f"{cache[cck]['missed']} art cells outside "
                              f"every capsule; radii grown {grown}")
                d["bones"] = {n: list(c)
                              for n, c in cache[cck]["bones"].items()}
    # viseme sprites (mouths/<char>-A..X) are drawn for a FRONT face: on
    # a profile/back drawing they stick out past the cheek (v38 run
    # "protruding O"). Side, back and cycle drawings keep their own
    # baked mouth; lip-sync there needs side-view mouth art.
    for char, rig in out.items():
        if char.startswith("_"):
            continue
        for key, d in rig["drawings"].items():
            if d.get("faces", "front") != "front" or \
                    d.get("view", "front") in ("left", "right", "back"):
                d.pop("mouth", None)
    if changed:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache), encoding="utf-8")
    return out


def find_eyes(im, head_top, neck_y, cx_hint):
    """Two eye boxes on a front drawing without trusted anchors: the
    most symmetric pair of compact dark blobs (pupils) in the face band,
    each grown out to the eye outline by find_eye_box. None if no pair
    passes the shape checks."""
    w, h = im.size
    px = im.load()
    y0 = int(head_top + 0.30 * (neck_y - head_top))
    y1 = int(head_top + 0.85 * (neck_y - head_top))
    hh = neck_y - head_top
    step = 2
    dark = {}
    for y in range(max(0, y0), min(h, y1), step):
        for x in range(0, w, step):
            r, g, b, a = px[x, y]
            if a > 200 and (r + g + b) < 200:
                dark[(x, y)] = True
    blobs, seen = [], set()
    for p in dark:
        if p in seen:
            continue
        q, cells = deque([p]), []
        seen.add(p)
        while q:
            x, y = q.popleft()
            cells.append((x, y))
            for nx, ny in ((x + step, y), (x - step, y), (x, y + step),
                           (x, y - step)):
                if (nx, ny) in dark and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    q.append((nx, ny))
        xs = [c[0] for c in cells]
        ys = [c[1] for c in cells]
        bw, bh = max(xs) - min(xs) + step, max(ys) - min(ys) + step
        if not (0.03 * hh <= bw <= 0.30 * hh and 0.03 * hh <= bh <= 0.30 * hh
                and 0.4 <= bw / bh <= 2.5):
            continue
        fill = len(cells) * step * step / float(bw * bh)
        if fill < 0.35:          # thin strokes: brows, outlines, hair
            continue
        blobs.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2,
                      bw, bh))
    best, score = None, 1e9
    for i, a in enumerate(blobs):
        for b in blobs[i + 1:]:
            l, r = (a, b) if a[0] < b[0] else (b, a)
            if not (l[0] < cx_hint < r[0]):
                continue
            sep = r[0] - l[0]
            if not (0.15 * hh <= sep <= 0.95 * hh):
                continue
            s = (abs(l[1] - r[1]) * 3 + abs((cx_hint - l[0]) - (r[0] - cx_hint))
                 + abs(l[2] - r[2]) + abs(l[3] - r[3]))
            if s < score:
                best, score = (l, r), s
    if not best or score > 0.25 * hh:
        return None
    boxes = []
    for bx, by, bw, bh in best:
        box = find_eye_box(im, bx, by, max(bw, bh) * 1.6)
        if not box:
            return None
        boxes.append(box)
    return boxes
