"""Deform-rig actors: locked drawings bent as one piece (no cut parts).

Any character in the rig library (assets-library/rigs/deform-rigs.json:
hand-tuned drawings + every "_cast" drawing auto-rigged by
deform_autorig.py) can act with "rig": "deform" — on the actor, or once
on the scene as the default for every actor without its own "rig".
Coords are canvas px, times seconds.

Episode format (same keys the cut-part engine reads, so episode
builders need no change beyond "rig": "deform"):
{
  "char": "arif", "rig": "deform", "x": 430, "y": 650, "height": 460,
  "z": 1, "mirror": false,
  "segments": [{"motion": "walk", "start": 9, "end": 12,
                "params": {...}, "dx_from": 0, "dx_to": 0.33}, ...],
  "face": [{"expr": "happy"|"confused"|"shocked"|"laugh"|"angry"|
            "sad"|"talk"|"talk2"|"blink"|"sleep"|"neutral",
            "start": s, "end": e}, ...],
  "speaking": [[s, e], ...],          # lip-sync windows
  "mouth_env": [[t, level0..1], ...], # optional audio envelope
  "look_target": {"actor": 1},        # turn head/body toward an actor
  "head_turn": [[t, -1..1], ...],     # explicit turn keys
  "facing": "left"|"right"|"front"|"back" or [[t, view], ...],
  "face_target": true                 # use side views to face target
}
Test format (kept): "poses": [[t, drawing]], "bone_keys", "waves",
"flicks", "blinks", "boost", "path" (see synfig/README.md).

Per frame the actor picks ONE locked drawing: locomotion cycle frames
while travelling (if the rig has them) > expression drawing (face
track, else the motion's hint; swaps shorter than MIN_HOLD are dropped)
> side view while travelling or facing a target > the facing/default
view. Drawing swaps (not cycle frames) get anticipation squash before
and overshoot stretch after. Motions add lift, lean, squash and bone
angles (deform_motions.py). Lip-sync swaps the art to its mouthless
copy and shows viseme mouths (mouths/<char>-A..X.png) on twos.
Shadows: contact ellipse and a cast silhouette stay on the ground
(shrink/fade with lift), cast away from the scene light.
"""
import hashlib
import json
import math
from pathlib import Path

from PIL import Image

from . import deform, deform_autorig, deform_motions
from .generate import PX_PER_UNIT, _group_layer, _import_layer

CARTOON = Path(__file__).resolve().parent.parent
ASSETS = CARTOON / "assets-library"
RIGS_PATH = ASSETS / "rigs" / "deform-rigs.json"
DERIVED = ASSETS / "rig-drawings"
AUTO_CACHE = DERIVED / "auto-rigs.json"
ANTIC = 0.30            # anticipation squash before a pose swap (s)
SHADOW_RGB = (58, 40, 22)
MIN_HOLD = 0.5          # shortest expression-drawing hold (s)
BLEND = 0.22            # crossfade between motion segments (s)
FACE_TO_DRAWING = {"happy": "happy", "confused": "confused",
                   "shocked": "shocked", "laugh": "laughing",
                   "laughing": "laughing", "angry": "angry", "sad": "sad",
                   "wince": "shocked", "teasing": "happy",
                   "worried": "confused"}
TALK_EXPRS = {"talk", "talk2"}
VISEMES = "ABCDEX"
# lip flap on twos when there is no audio envelope: open/close rhythm
# of ordinary speech, never two identical shapes in a row
FLAP = "BCDBAECBDCAB"
# Exact fractions: 6 walk / 7 run drawings per second, so a 1fps
# sample lands on a DIFFERENT cycle pose every second (0.167/0.125
# aliased back to the same drawing each second = frozen at 1fps).
CYCLE_STEP = {"walk": 1/6, "run": 1/7, "hop": 0.17}


# ---------------- library + derived art ----------------
_rigs = None


def load_rigs():
    """Hand-tuned rigs + auto rigs for every _cast drawing (cached)."""
    global _rigs
    if _rigs is None:
        hand = json.loads(RIGS_PATH.read_text(encoding="utf-8"))
        _rigs = deform_autorig.library(hand, ASSETS, AUTO_CACHE)
    return _rigs


def _apply_clean(im, ops):
    px = im.load()
    w, h = im.size
    for op in ops:
        if op["op"] == "erase":
            x0, y0, x1, y1 = op["box"]
            for y in range(max(0, y0), min(h, y1)):
                for x in range(max(0, x0), min(w, x1)):
                    r, g, b, a = px[x, y]
                    if not a:
                        continue
                    lum = (r + g + b) / 3
                    sat = max(r, g, b) - min(r, g, b)
                    if "max_alpha" in op and a > op["max_alpha"]:
                        continue
                    if "min_lum" in op and lum <= op["min_lum"]:
                        continue
                    if "max_sat" in op and sat >= op["max_sat"]:
                        continue
                    if "lum" in op and not (op["lum"][0] < lum < op["lum"][1]):
                        continue
                    px[x, y] = (0, 0, 0, 0)
        elif op["op"] == "feather_bottom":
            n = int(op["px"])
            for y in range(h - n, h):
                k = (h - y) / (n + 1.0)
                for x in range(w):
                    r, g, b, a = px[x, y]
                    px[x, y] = (r, g, b, int(a * k))
        else:
            raise ValueError(f"unknown clean op {op['op']!r}")
    return im


def make_blink(im, eyes, ss=4, close=1.0):
    """Closed-eye overlay for a drawing: each eye box (incl. outline) is
    covered by a lid in the skin/fur colour sampled just above it, with
    a dark closed-lid line. Replaces the old code-drawn blink PNGs whose
    lids covered only half the eye (pupils showed through).
    close < 1 gives the in-between frame: the upper lid comes down that
    fraction of the eye, its lower edge drawn as a dark lash line."""
    from PIL import ImageChops, ImageDraw, ImageFilter
    px = im.load()
    w, h = im.size
    big = None
    for x0, y0, x1, y1 in eyes:
        band = [px[x, y] for y in range(max(0, y0 - 16), max(1, y0 - 5))
                for x in range(x0 + (x1 - x0) // 4, x1 - (x1 - x0) // 4)
                if px[x, y][3] > 200]
        band.sort(key=lambda c: sum(c[:3]))
        # 70th percentile, not median: brows/lashes just above an eye
        # are dark and can fill half the sample band
        lid = band[int(len(band) * 0.7)][:3] + (255,) if band \
            else (230, 170, 120, 255)
        dark = min((px[x, y] for y in range(y0, y1) for x in range(x0, x1)
                    if px[x, y][3] > 200), key=lambda c: sum(c[:3]))
        if big is None:
            # transparent pixels carry the lid colour, so downscaling
            # does not leave a dark fringe around the lid
            big = Image.new("RGBA", (w * ss, h * ss), lid[:3] + (0,))
            dr = ImageDraw.Draw(big)
        ex, ey = (x1 - x0) * 0.14, (y1 - y0) * 0.14
        if close < 1.0:
            # lid = eye ellipse above a downward-curving edge
            mask = Image.new("L", big.size, 0)
            ImageDraw.Draw(mask).ellipse(
                [(x0 - ex) * ss, (y0 - ey) * ss, (x1 + ex) * ss,
                 (y1 + ey) * ss], fill=255)
            cut = y0 - ey + (y1 - y0 + 2 * ey) * close
            sag = (y1 - y0) * 0.12
            n = 24
            edge = [((x0 - ex + (x1 - x0 + 2 * ex) * i / n) * ss,
                     (cut + sag * math.sin(math.pi * i / n)) * ss)
                    for i in range(n + 1)]
            keep = Image.new("L", big.size, 0)
            ImageDraw.Draw(keep).polygon(
                [((x0 - ex) * ss, 0), ((x1 + ex) * ss, 0)]
                + edge[::-1], fill=255)
            m = ImageChops.multiply(mask, keep)
            big.paste(Image.new("RGBA", big.size, lid), (0, 0), m)
            lw = max(3, int((y1 - y0) * 0.09)) * ss
            inside = [q for q in edge
                      if m.getpixel((min(big.width - 1, int(q[0])),
                                     max(0, int(q[1]) - ss))) > 0]
            if len(inside) > 1:
                dr.line(inside, fill=dark[:3] + (255,), width=lw,
                        joint="curve")
            continue
        dr.ellipse([(x0 - ex) * ss, (y0 - ey) * ss, (x1 + ex) * ss,
                    (y1 + ey) * ss], fill=lid)
        cy = y0 + (y1 - y0) * 0.58
        sag = (y1 - y0) * 0.16
        lw = max(3, int((y1 - y0) * 0.09)) * ss
        dr.arc([x0 * ss, (cy - sag) * ss, x1 * ss, (cy + sag) * ss],
               start=10, end=170, fill=dark[:3] + (255,), width=lw)
    # colour and alpha are downscaled separately: an RGBA resize is
    # premultiplied, so fully transparent pixels come back black and
    # the alpha blur below then drew a dark ring round every lid
    small = big.convert("RGB").resize((w, h), Image.LANCZOS)
    a = big.getchannel("A").resize((w, h), Image.LANCZOS) \
        .filter(ImageFilter.GaussianBlur(1.2))
    small.putalpha(a)
    return small


def _derived(char, key, kind=""):
    return DERIVED / f"{char}-{key}{kind}.png"


def ensure_drawing(char, key):
    """(art_png, silhouette_png) for a drawing. Derived copies (cleaned
    art, silhouette, blink lids, mouthless art) are rebuilt when the
    locked source, the rig library or this module is newer."""
    d = load_rigs()[char]["drawings"][key]
    src = ASSETS / d["source"]
    DERIVED.mkdir(parents=True, exist_ok=True)
    art, sil = _derived(char, key), _derived(char, key, "-sil")
    want = [art, sil]
    if d.get("blink_eyes"):
        want += [_derived(char, key, "-blink"),
                 _derived(char, key, "-blink-half")]
    mless = ASSETS / "mouthless" / Path(d["source"]).name
    if d.get("mouth") and mless.exists():
        want.append(_derived(char, key, "-mouthless"))
    newest = max(src.stat().st_mtime, RIGS_PATH.stat().st_mtime,
                 Path(__file__).stat().st_mtime)
    if all(p.exists() and p.stat().st_mtime >= newest for p in want):
        return art, sil
    im = _apply_clean(Image.open(src).convert("RGBA"), d.get("clean", []))
    im.save(art)
    s = Image.new("RGBA", im.size, SHADOW_RGB + (255,))
    s.putalpha(im.getchannel("A"))
    s.save(sil)
    if d.get("blink_eyes"):
        make_blink(im, d["blink_eyes"]).save(_derived(char, key, "-blink"))
        make_blink(im, d["blink_eyes"], close=0.5).save(
            _derived(char, key, "-blink-half"))
    if d.get("mouth") and mless.exists():
        m = _apply_clean(Image.open(mless).convert("RGBA"),
                         d.get("clean", []))
        m.save(_derived(char, key, "-mouthless"))
    return art, sil


def blink_path(char, key):
    """Blink overlay for a drawing, or None (generated by ensure_drawing
    from blink_eyes boxes; an explicit "blink" asset path also works)."""
    d = load_rigs()[char]["drawings"][key]
    if d.get("blink_eyes"):
        ensure_drawing(char, key)
        return _derived(char, key, "-blink")
    return ASSETS / d["blink"] if d.get("blink") else None


def blink_half_path(char, key):
    """Half-closed lid for the in-between blink frames, or None."""
    d = load_rigs()[char]["drawings"][key]
    if not d.get("blink_eyes"):
        return None
    ensure_drawing(char, key)
    return _derived(char, key, "-blink-half")


def mouthless_path(char, key):
    """Mouthless art for lip-sync, or None if the drawing has no slot."""
    d = load_rigs()[char]["drawings"][key]
    if not d.get("mouth"):
        return None
    ensure_drawing(char, key)
    p = _derived(char, key, "-mouthless")
    return p if p.exists() else None


def viseme_path(rig, shape):
    p = ASSETS / "mouths" / f"{rig.get('mouths')}-{shape}.png"
    return p if rig.get("mouths") and p.exists() else None


# TV blink at 24fps: half, closed, closed, half (frames from blink start)
BLINK_HALF = ((0.0, 1 / 24), (3 / 24, 4 / 24))
BLINK_SHUT = (1 / 24, 3 / 24)


# ---------------- motion helpers ----------------
def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ease_back(u, s=1.6):
    u = min(1.0, max(0.0, u)) - 1
    return u * u * ((s + 1) * u + s) + 1


def spring(t, t0, amp, freq=2.6, damp=5.5):
    if t < t0:
        return 0.0
    dt = t - t0
    return amp * math.exp(-damp * dt) * math.cos(2 * math.pi * freq * dt)


def keyed(keys, t):
    """[[t, value(, "back")], ...] hold-then-ease interpolation."""
    pts = sorted(keys, key=lambda k: float(k[0]))
    if t <= float(pts[0][0]):
        return float(pts[0][1])
    for a, b in zip(pts, pts[1:]):
        t0, t1 = float(a[0]), float(b[0])
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0)
            e = ease_back(u) if len(b) > 2 and b[2] == "back" else smooth(u)
            return float(a[1]) + (float(b[1]) - float(a[1])) * e
    return float(pts[-1][1])


def _guid(*parts):
    return hashlib.md5("|".join(map(str, parts)).encode()).hexdigest().upper()


def _vec(x, y):
    return f"<vector><x>{x:.5f}</x><y>{y:.5f}</y></vector>"


def _static_group(desc, inner, w, h, scale=(1, 1), angle=0.0, amount=None):
    amt = (f'<param name="amount"><real value="{amount}"/></param>'
           if amount is not None else "")
    ang = (f'<angle value="{angle}"/>' if isinstance(angle, (int, float))
           else deform._angle(angle))
    return (f'<layer type="group" active="true" version="0.3" '
            f'desc="{desc}"><param name="origin">{_vec(0, 0)}</param>'
            f'<param name="transformation"><composite type="transformation">'
            f"<offset>{_vec(0, 0)}</offset>"
            f'<angle>{ang}</angle>'
            f'<skew_angle><angle value="0"/></skew_angle>'
            f"<scale>{_vec(*scale)}</scale></composite></param>{amt}"
            f'<param name="canvas"><canvas version="1.2" width="{w}" '
            f'height="{h}">{inner}</canvas></param></layer>')


def _blur(size):
    return (f'<layer type="blur" active="true" version="0.2" desc="blur">'
            f'<param name="size">{_vec(size, size)}</param>'
            f'<param name="type"><integer value="1"/></param></layer>')


def _shade_onto(p1, p2, rgba):
    r, g, b, a = rgba
    return (f'<layer type="linear_gradient" active="true" version="0.0" '
            f'desc="shade"><param name="blend_method">'
            f'<integer value="13"/></param>'
            f'<param name="p1">{_vec(*p1)}</param>'
            f'<param name="p2">{_vec(*p2)}</param>'
            f'<param name="gradient"><gradient>'
            f'<color pos="0"><r>{r}</r><g>{g}</g><b>{b}</b><a>0</a></color>'
            f'<color pos="1"><r>{r}</r><g>{g}</g><b>{b}</b><a>{a}</a></color>'
            f'</gradient></param></layer>')


def _runs(pairs):
    """Keep only value changes of a constant-interpolated track."""
    out = []
    for t, v in pairs:
        if not out or out[-1][1] != v:
            out.append((t, v))
    return out or [(0, 0.0)]


def _visible_only(vals, visible):
    """Drop waypoints of frames where the layer is hidden (and not next
    to a visible frame): the value cannot be seen there anyway."""
    n = len(vals)
    keep = [vals[i] for i in range(n)
            if visible[i] or (i and visible[i - 1])
            or (i + 1 < n and visible[i + 1])]
    return keep or vals[:1]


def _rot(x, y, deg):
    r = math.radians(deg)
    return (x * math.cos(r) - y * math.sin(r),
            x * math.sin(r) + y * math.cos(r))


# ---------------- actor ----------------
class DeformActor:
    def __init__(self, scene, spec, index, others=None):
        self.scene, self.spec, self.index = scene, spec, index
        self.others = others if others is not None else []
        self.char = spec["char"]
        rigs = load_rigs()
        if self.char not in rigs:
            raise KeyError(f"no deform rig for {self.char!r}; have "
                           f"{sorted(k for k in rigs if not k.startswith('_'))}")
        self.rig = rigs[self.char]
        self.drawings = self.rig["drawings"]
        self.height = float(spec["height"])
        self.mirror = bool(spec.get("mirror"))
        poses = spec.get("poses")
        self.poses = sorted(([float(t), k] for t, k in poses),
                            key=lambda p: p[0]) if poses else None
        for _t, k in self.poses or []:
            if k not in self.drawings:
                raise KeyError(f"{self.char}: no drawing {k!r}; have "
                               f"{sorted(self.drawings)}")
        self.segments = sorted(spec.get("segments", []),
                               key=lambda s: float(s["start"]))
        if spec.get("motion") and not self.segments:
            self.segments = [{"motion": spec["motion"], "start": 0,
                              "end": scene.duration}]
        for s in self.segments:
            if s["motion"] not in deform_motions.NAMES:
                raise KeyError(f"{self.char}: unknown motion "
                               f"{s['motion']!r}")
        self.face = sorted(spec.get("face", []),
                           key=lambda f: float(f["start"]))
        blinks = spec.get("blinks")
        if blinks is None:  # auto: irregular natural rhythm
            blinks, t = [], 1.1 + 0.37 * index
            while t < scene.duration:
                blinks.append(round(t, 3))
                t += 3.4 + 0.9 * math.sin(7.0 * t + index)
            blinks += [float(f["start"]) for f in self.face
                       if f["expr"] == "blink"]
        self.blinks = sorted(float(b) for b in blinks)
        self._expr_spans = self._expression_spans()
        self.frames = None
        self.swaps = None

    # ---------- timing tracks ----------
    def _expression_spans(self):
        """[(start, end, drawing)] from the face track, mapped to drawings
        this character has; holds shorter than MIN_HOLD are dropped and
        touching spans of one drawing merged (no flicker)."""
        spans = []
        for f in self.face:
            dk = FACE_TO_DRAWING.get(f["expr"])
            if dk and dk in self.drawings:
                s, e = float(f["start"]), float(f["end"])
                if spans and spans[-1][2] == dk and s - spans[-1][1] < 0.25:
                    spans[-1] = (spans[-1][0], max(e, spans[-1][1]), dk)
                else:
                    spans.append((s, e, dk))
        return [sp for sp in spans if sp[1] - sp[0] >= MIN_HOLD]

    def _face_at(self, t):
        for f in self.face:
            if float(f["start"]) <= t < float(f["end"]) \
                    and f["expr"] not in TALK_EXPRS and f["expr"] != "blink":
                return f["expr"]
        return None

    def _seg_index(self, t):
        for i, s in enumerate(self.segments):
            if float(s["start"]) <= t < float(s["end"]):
                return i
        # the scene's closing frame sits exactly on the last segment's end:
        # hold that motion instead of popping to idle for one frame
        if self.segments and abs(t - float(self.segments[-1]["end"])) < 1e-6:
            return len(self.segments) - 1
        return None

    def _seg_channels(self, i, t):
        s = self.segments[i]
        s0, s1 = float(s["start"]), float(s["end"])
        dur = max(1e-6, s1 - s0)
        tin = min(dur, max(0.0, t - s0))
        return deform_motions.channels(s["motion"], tin / dur, tin, dur,
                                       s.get("params"))

    def channels(self, t):
        """Motion channels at t, crossfaded over BLEND at segment joins."""
        i = self._seg_index(t)
        if i is None:
            return deform_motions.channels("idle", 0, 0, 1)
        c = self._seg_channels(i, t)
        s0 = float(self.segments[i]["start"])
        if i and t - s0 < BLEND and \
                float(self.segments[i - 1]["end"]) >= s0 - 1e-6:
            p = self._seg_channels(i - 1, t)
            w = smooth((t - s0) / BLEND)
            for k in ("dy", "rot", "shake"):
                c[k] = p[k] + (c[k] - p[k]) * w
            for k in ("sx", "sy"):
                if (p[k] > 0) == (c[k] > 0):    # spin flips: no blend
                    c[k] = p[k] + (c[k] - p[k]) * w
            for b in set(p["bones"]) | set(c["bones"]):
                pv, cv = p["bones"].get(b, 0.0), c["bones"].get(b, 0.0)
                c["bones"][b] = pv + (cv - pv) * w
        return c

    def dx_at(self, t):
        """Root x offset, fraction of height (dx_from -> dx_to)."""
        dx = None
        for s in self.segments:
            s0, s1 = float(s["start"]), float(s["end"])
            a = float(s.get("dx_from", dx if dx is not None else 0.0))
            b = float(s.get("dx_to", a))
            if t < s0:
                return a if dx is None else dx
            if t < s1:
                u = (t - s0) / max(1e-6, s1 - s0)
                if s["motion"] in ("walk", "run", "sneak"):
                    # steady speed with a short ease at both ends
                    # (trapezoid speed: accelerate over e, cruise,
                    # decelerate over e; raw distance ends at 1 - e)
                    e = min(0.45, 0.25 / max(0.5, s1 - s0))
                    if u < e:
                        q = u * u / (2 * e)
                    elif u > 1 - e:
                        q = (1 - e) - (1 - u) ** 2 / (2 * e)
                    else:
                        q = u - e / 2
                    q = min(1.0, max(0.0, q / (1 - e)))
                else:
                    q = smooth(u)
                return a + (b - a) * q
            dx = b
        return dx if dx is not None else 0.0

    def base_xy(self, t):
        """Ground point (x, y) before lift: spec x/y (+path) + travel."""
        path = self.spec.get("path")
        if path:
            x = keyed([[p[0], p[1]] for p in path], t)
            y = keyed([[p[0], p[2]] for p in path], t)
        else:
            x, y = float(self.spec["x"]), float(self.spec["y"])
        return x + self.dx_at(t) * self.height, y

    def _travel_dir(self, t):
        a = self.base_xy(max(0.0, t - 0.05))[0]
        b = self.base_xy(t + 0.05)[0]
        v = (b - a) / 0.1
        return 0 if abs(v) < 0.04 * self.height else (1 if v > 0 else -1)

    def _target_dir(self, t):
        lt = self.spec.get("look_target")
        if lt is None or not self.others:
            return 0
        ti = int(lt.get("actor", 1 - self.index)) if isinstance(lt, dict) \
            else int(lt)
        if not (0 <= ti < len(self.others)) or ti == self.index:
            return 0
        other = self.others[ti]
        if hasattr(other, "base_xy"):
            ox = other.base_xy(t)[0]
        else:
            ox = float(other.get("x", 0))
        mx = self.base_xy(t)[0]
        return 0 if abs(ox - mx) < 1 else (1 if ox > mx else -1)

    def head_turn(self, t):
        keys = self.spec.get("head_turn")
        if keys:
            v = keyed(keys, t)
        else:
            v = 0.6 * self._target_dir(t)
        return max(-1.0, min(1.0, v))

    def _facing(self, t):
        f = self.spec.get("facing")
        if not f:
            return None
        if isinstance(f, str):
            return f
        cur = None
        for t0, v in sorted(f, key=lambda k: float(k[0])):
            if t >= float(t0):
                cur = v
        return cur

    def _side(self, want):
        """(drawing, mirror) showing the character looking `want`
        (-1 left / +1 right) with a side view, or None."""
        sides = {}
        for k in ("left", "right"):
            d = self.drawings.get(k)
            if d and d.get("faces") in ("left", "right"):
                sides[d["faces"]] = k
        name = "right" if want > 0 else "left"
        if name in sides:
            return sides[name], False
        other = "left" if name == "right" else "right"
        if other in sides:
            return sides[other], True
        return None

    def _pick(self, t, c):
        """(drawing, mirror, is_cycle) at t."""
        default = self.rig.get("default", "front")
        if self.poses:
            k = self.poses[0][1]
            for t0, key in self.poses:
                if t >= t0:
                    k = key
            return k, self.mirror, False
        trav = self._travel_dir(t) if c["travel"] else 0
        if c["travel"] and not trav:
            # segment start/end: trapezoid speed ~0 but the actor IS
            # travelling -- show the cycle pose, not a standing frame
            i = self._seg_index(t)
            if i is not None:
                d = float(self.segments[i].get("dx_to", 0)) - \
                    float(self.segments[i].get("dx_from", 0))
                trav = 1 if d > 0 else -1 if d < 0 else 0
        # 1. locomotion cycle frames
        cyc = self.rig.get("cycles", {})
        name = c["cycle"] if c["cycle"] in cyc else \
            ("walk" if "walk" in cyc else "run" if "run" in cyc else
             "hop" if "hop" in cyc else None)
        if trav and name:
            frames = cyc[name]
            i = self._seg_index(t)
            t0 = float(self.segments[i]["start"]) if i is not None else 0
            if c.get("cycle_phase") is not None and len(frames) == 4:
                # Sync drawing to stride phase: sin(ph)=+1 -> frame 2
                # (opposite-stride pose), 0 -> passing frame, -1 ->
                # frame 0. A free-running step timer paired extreme
                # bone swing with the wrong drawing and cancelled the
                # stride (v26: same stride at every 1fps sample).
                idx = int(round(c["cycle_phase"] / (math.pi / 2) + 1)) \
                    % len(frames)
                k = frames[idx]
            else:
                step = CYCLE_STEP.get(name, 0.2)
                k = frames[int((t - t0) / step + 1e-6) % len(frames)]
            faces = self.drawings[k].get("faces", "right")
            mir = (faces == "right") != (trav > 0)
            return k, mir, True
        # 2. fall: dazed/shocked face wins over face track (never a
        # smiling/sleeping face while knocked down)
        i = self._seg_index(t)
        if i is not None and self.segments[i]["motion"] == "fall" \
                and t - float(self.segments[i]["start"]) > 0.25:
            for dk in ("fall", "shocked", "confused", "angry"):
                if dk in self.drawings:
                    return dk, self.mirror, False
        # 3. expression drawing: face track, else the motion's hint
        for s, e, dk in self._expr_spans:
            if s <= t < e:
                return dk, self.mirror, False
        if not self._expr_spans and c["hint"] and c["hint"] in self.drawings:
            return c["hint"], self.mirror, False
        # 3. side view while travelling
        if trav:
            sv = self._side(trav)
            if sv:
                return sv[0], sv[1], False
        # 4. explicit facing / facing the target
        f = self._facing(t)
        if f in ("left", "right"):
            sv = self._side(1 if f == "right" else -1)
            if sv:
                return sv[0], sv[1], False
        if f == "back" and "back" in self.drawings:
            return "back", self.mirror, False
        if self.spec.get("face_target"):
            d = self._target_dir(t)
            if d:
                sv = self._side(d)
                if sv:
                    return sv[0], sv[1], False
        return default, self.mirror, False

    def _talking(self, t):
        for s, e in self.spec.get("speaking", []):
            if float(s) <= t < float(e):
                return True
        return False  # strict gate: face track never opens mouth

    def _viseme(self, t, fi):
        env = self.spec.get("mouth_env")
        if env:
            lv = keyed(env, t)
            return "A" if lv < 0.08 else "B" if lv < 0.3 else \
                "C" if lv < 0.55 else "D"
        # closed at the very start/end of a line, flap on twos between
        fps = self.scene.fps
        if not self._talking(t - 1.0 / fps) or \
                not self._talking(t + 2.0 / fps):
            return "A"
        return FLAP[(fi // 2 + 3 * self.index) % len(FLAP)]

    # ---------- bake ----------
    def bake(self, times):
        """Per-frame state; computed once, shared by emit/timeline/props."""
        if self.frames is not None and len(self.frames) == len(times):
            return self.frames
        frames = []
        for fi, t in enumerate(times):
            c = self.channels(t)
            dk, mir, cyc = self._pick(t, c)
            gx, gy = self.base_xy(t)
            lift = max(0.0, -c["dy"]) * self.height
            shake = c["shake"] * self.height
            closed = c["eyes"] == "closed" or self._face_at(t) == "sleep"
            blink = 2 if closed else 0
            if not closed:
                for b in self.blinks:
                    if b + BLINK_SHUT[0] - 1e-6 <= t < \
                            b + BLINK_SHUT[1] - 1e-6:
                        blink = 2
                    elif blink == 0 and any(
                            b + lo - 1e-6 <= t < b + hi - 1e-6
                            for lo, hi in BLINK_HALF):
                        blink = 1
            talk = self._talking(t) and bool(self.drawings[dk].get("mouth"))
            frames.append({
                "t": t, "drawing": dk, "mirror": mir, "cycle": cyc,
                "x": gx + shake, "gy": gy, "y": gy - lift, "lift": lift,
                "rot": c["rot"], "csx": c["sx"], "csy": c["sy"],
                "bones": dict(c["bones"]), "blink": blink, "talk": talk,
                "viseme": self._viseme(t, fi) if talk else "A",  # listener: closed mouth
                "turn": self.head_turn(t), "msign": -1 if mir else 1,
            })
        # drawing swaps (not cycle frames) -> anticipation + overshoot
        self.swaps = [b["t"] for a, b in zip(frames, frames[1:])
                      if a["drawing"] != b["drawing"]
                      and not (a["cycle"] and b["cycle"])]
        self.frames = frames
        self.by_t = {f["t"]: f for f in frames}
        for f in frames:
            sx, sy = self.squash(f["t"])
            v = sx * f["csx"]
            # squash clamp, but spin must pass through edge-on (small/
            # negative sx) or the mirror flip pops at full width (strobe)
            f["sx"] = v if f["csx"] < 0.75 else max(0.75, v)
            f["sy"] = sy * f["csy"]
        return frames

    def squash(self, t):
        breath = float(self.rig.get("breath", 0.01)) \
            * math.sin(2 * math.pi * t / 2.2 + self.index)
        sy, sx = 1 + breath, 1 - 0.5 * breath
        swaps = self.swaps if self.swaps is not None else \
            [t0 for t0, _k in (self.poses or [])[1:]]
        for swap in swaps:
            a = smooth((t - (swap - ANTIC)) / ANTIC) if t < swap else 0.0
            sy -= 0.10 * a
            sx += 0.06 * a
            s = spring(t, swap, 1.0)
            sy += 0.10 * s
            sx -= 0.06 * s
        return sx, sy

    def bone_delta(self, dkey, bone, t):
        d = self.drawings[dkey]
        boost = 1.0
        for b in self.spec.get("boost", []):
            boost += (float(b.get("k", 1.5)) - 1.0) \
                * smooth((t - b["start"]) / 0.6) \
                * (1 - smooth((t - b["end"]) / 0.8))
        v = 0.0
        for name, amp, per, ph in d.get("idle", []):
            if name == bone:
                v += amp * boost * math.sin(2 * math.pi * t / per + ph
                                            + self.index)
        keys = (self.spec.get("bone_keys") or {}).get(bone)
        if keys:
            v += keyed(keys, t)
        for w in self.spec.get("waves", []):
            # "delay" (s) makes a child bone trail its parent's swing:
            # overlapping action (paw drags behind the arm)
            lag = float(w.get("delay", 0.0))
            if w["bone"] == bone and w["start"] + lag <= t \
                    <= w["end"] + lag + 0.3:
                u = t - w["start"] - lag
                env = smooth(u / 0.18) \
                    * (1 - smooth((t - w["end"] - lag) / 0.3))
                v += w["amp"] * env * math.sin(2 * math.pi * w["freq"] * u)
        for f in self.spec.get("flicks", []):
            if f["bone"] == bone and f["t"] <= t <= f["t"] + f.get("dur", 0.28):
                v += f["amp"] * math.sin(math.pi * (t - f["t"])
                                         / f.get("dur", 0.28))
        v += d.get("pose", {}).get(bone, 0.0)  # per-drawing rest pose
        fr = self.by_t.get(t) if self.frames else None
        if fr is not None:
            v += fr["bones"].get(bone, 0.0)
            if bone == "head" and d.get("view", "front") in ("front", "back"):
                # lean the head toward whoever is spoken to (mirror-aware)
                v -= 5.0 * fr["turn"] * fr["msign"]
        lim = d.get("limits", {}).get(bone)
        if lim:  # art has no hidden pixels beyond this (stretches)
            v = min(lim[1], max(lim[0], v))
        return v

    # --- geometry (local units = drawing px / 100, origin at feet) ---
    def _loc(self, d, px, py):
        return ((px - d["feet"][0]) / 100.0, (d["feet"][1] - py) / 100.0)

    def _bone_abs(self, d, name):
        _p, a, b, _w, _t = d["bones"][name]
        (x0, y0), (x1, y1) = self._loc(d, *a), self._loc(d, *b)
        return (x0, y0), math.degrees(math.atan2(y1 - y0, x1 - x0)), \
            math.hypot(x1 - x0, y1 - y0)

    def joint_px(self, fi, name):
        """Canvas px of a named joint (handR, head, mouth, footL...) in
        frame fi, following the bones, squash, lean and mirror."""
        f = self.frames[fi]
        d = self.drawings[f["drawing"]]
        joints = d.get("joints", {})
        j = joints.get(name)
        if j is None:
            alias = {"handR": "pawR", "handL": "pawL", "pawR": "handR",
                     "pawL": "handL", "hand": "handR",
                     "paw": "pawR"}.get(name)
            j = joints.get(alias)
        if j is None:
            raise KeyError(f"{self.char}/{f['drawing']}: no joint {name!r}"
                           f"; have {sorted(joints)}")
        bone = deform_autorig.bone_for_point(d, *j)
        chain = []
        while bone:
            chain.append(bone)
            bone = d["bones"][bone][0]
        x, y = self._loc(d, *j)
        for b in chain:                     # leaf -> root
            (ox, oy), _ang, _l = self._bone_abs(d, b)
            dx, dy = _rot(x - ox, y - oy, self.bone_delta(f["drawing"], b,
                                                          f["t"]))
            x, y = ox + dx, oy + dy
        k = self.height / float(d["art_h"])
        x, y = x * k * f["sx"] * f["msign"], y * k * f["sy"]
        x, y = _rot(x, y, -f["rot"])
        return (f["x"] + x * PX_PER_UNIT, f["y"] - y * PX_PER_UNIT)

    # ---------- emit ----------
    def _bones(self, dkey, times, visible):
        d = self.drawings[dkey]
        out, pairs = [], []
        g = lambda name, kind: _guid(self.index, self.char, dkey,  # noqa
                                     name, kind)
        for name, (parent, _a, _b, wpx, tpx) in d["bones"].items():
            p0, ang, length = self._bone_abs(d, name)
            if parent:
                pp0, pang, _l = self._bone_abs(d, parent)
                r = math.radians(-pang)
                dx, dy = p0[0] - pp0[0], p0[1] - pp0[1]
                origin = (dx * math.cos(r) - dy * math.sin(r),
                          dx * math.sin(r) + dy * math.cos(r))
                local = ang - pang
            else:
                origin, local = p0, ang
            rp = g(parent, "rest") if parent else deform.ROOT_GUID
            pp = g(parent, "pose") if parent else deform.ROOT_GUID
            vals = [(t, local + self.bone_delta(dkey, name, t))
                    for t in times]
            if all(abs(v - local) < 1e-6 for _t, v in vals):
                vals = local
            else:
                vals = _visible_only(vals, visible)
            out.append(deform.bone(g(name, "rest"), f"{name}R", rp, origin,
                                   local, length, wpx / 100, tpx / 100))
            out.append(deform.bone(g(name, "pose"), f"{name}P", pp, origin,
                                   vals, length, wpx / 100, tpx / 100))
            pairs.append((g(name, "rest"), g(name, "pose")))
        return out, pairs

    def _deform_layer(self, d, size, pairs, dkey):
        (x0, y0) = self._loc(d, 0, 0)
        (x1, y1) = self._loc(d, *size)
        m = 0.6
        cols = max(24, int((x1 - x0 + 2 * m) / 0.075))
        rows = max(24, int((y0 - y1 + 2 * m) / 0.075))
        return deform.skeleton_deformation_layer(
            pairs, (x0 - m, y0 + m), (x1 + m, y1 - m), cols, rows,
            desc=f"{self.char}-{dkey}-deform")

    def _overlay(self, resolve, path, tl, br, desc, amounts, W, H):
        lay = _import_layer(resolve(path), tl, br, desc)
        return _group_layer(f"{desc}g", [(0, (0, 0))], [(0, 0)],
                            [(0, (1, 1))], lay, W, H,
                            amounts=_runs(amounts))

    def emit(self, times, resolve):
        """-> (bones_xml list, layers xml: ground shadows + actor)."""
        frames = self.bake(times)
        W, H = self.scene.width, self.scene.height
        light_left = self.scene.spec.get("light", "left") != "right"
        far = 1 if light_left else -1          # far side x sign (screen)
        used = []
        for f in frames:
            if f["drawing"] not in used:
                used.append(f["drawing"])
        bones_all, chars, casts = [], [], []
        contact_w = 0.0
        for dkey in used:
            d = self.drawings[dkey]
            art, sil = ensure_drawing(self.char, dkey)
            size = Image.open(art).size
            visible = [f["drawing"] == dkey for f in frames]
            bx, pairs = self._bones(dkey, times, visible)
            bones_all += bx
            tl, br = self._loc(d, 0, 0), self._loc(d, *size)
            # mouthless+viseme on EVERY frame: speaker flaps, listener
            # gets closed viseme A (baked smile never reads as talking)
            talking = [f["drawing"] == dkey and bool(d.get("mouth"))
                       for f in frames]
            mless = mouthless_path(self.char, dkey) if any(talking) \
                else None
            if mless:
                inner = self._overlay(resolve, art, tl, br, f"{dkey}-art",
                                      [(t, 0.0 if tk else 1.0) for t, tk
                                       in zip(times, talking)], W, H)
                inner += self._overlay(resolve, mless, tl, br,
                                       f"{dkey}-mouthless",
                                       [(t, 1.0 if tk else 0.0) for t, tk
                                        in zip(times, talking)], W, H)
                mo = d["mouth"]
                for shape in VISEMES:
                    vp = viseme_path(self.rig, shape)
                    if not vp or not any(f["viseme"] == shape and tk
                                         for f, tk in zip(frames, talking)):
                        continue
                    vw, vh = Image.open(vp).size
                    mw = mo["w"]
                    mh = mw * vh / vw
                    vtl = self._loc(d, mo["x"] - mw / 2, mo["y"] - mh / 2)
                    vbr = self._loc(d, mo["x"] + mw / 2, mo["y"] + mh / 2)
                    inner += self._overlay(
                        resolve, vp, vtl, vbr, f"{dkey}-mouth-{shape}",
                        [(t, 1.0 if tk and f["viseme"] == shape else 0.0)
                         for t, f, tk in zip(times, frames, talking)], W, H)
            else:
                inner = _import_layer(resolve(art), tl, br, f"{dkey}-art")
            bpath = blink_path(self.char, dkey)
            if bpath:
                inner += self._overlay(
                    resolve, bpath, tl, br, f"{dkey}-blink",
                    [(t, 1.0 if f["blink"] == 2 else 0.0)
                     for t, f in zip(times, frames)], W, H)
                hpath = blink_half_path(self.char, dkey)
                if hpath:
                    inner += self._overlay(
                        resolve, hpath, tl, br, f"{dkey}-blink-half",
                        [(t, 1.0 if f["blink"] == 1 else 0.0)
                         for t, f in zip(times, frames)], W, H)
            vis = [f for f in frames if f["drawing"] == dkey]
            sx = far * vis[0]["msign"]   # shade on the side away from sun
            inner += _shade_onto((-sx * (br[0] - tl[0]) / 2, 0),
                                 (sx * (br[0] - tl[0]) / 2, 0),
                                 (0.35, 0.16, 0.05, 0.26))
            # local unit = 100 art px; 1 art px -> k canvas px
            k = self.height / float(d["art_h"])
            # 2-frame crossfade on pose swaps (not cycle frames): kills
            # the hard 1-frame snap Gemini/Tanvir flagged
            fade = []
            for fi, (t, f) in enumerate(zip(times, frames)):
                amt = 1.0 if f["drawing"] == dkey else 0.0
                for swap in self.swaps or []:
                    if swap <= t < swap + 0.084:
                        si = min(range(len(frames)),
                                 key=lambda i: abs(frames[i]["t"] - swap))
                        if f["drawing"] == dkey:
                            amt = (t - swap) / 0.084
                        elif si and frames[si - 1]["drawing"] == dkey:
                            amt = 1.0 - (t - swap) / 0.084
                fade.append((t, round(amt, 3)))
            chars.append(_group_layer(
                dkey, [(0, (0, 0))], [(0, 0)], [(0, (k, k))],
                _static_group(f"{dkey}-char", inner
                              + self._deform_layer(d, size, pairs, dkey),
                              W, H),
                W, H, amounts=_runs(fade)))
            silbent = _static_group(
                f"{dkey}-silbent",
                _import_layer(resolve(sil), tl, br, f"{dkey}-sil")
                + self._deform_layer(d, size, pairs, dkey), W, H)
            # cast direction stays away from the light whatever the
            # mirror sign (the ground group carries the mirror)
            ang = _runs([(t, -68 * far * f["msign"])
                         for t, f in zip(times, frames)])
            casts.append(_static_group(
                dkey, _static_group(
                    f"{dkey}-cast",
                    _static_group(f"{dkey}-silrot", silbent, W, H,
                                  angle=ang if len(ang) > 1 else ang[0][1])
                    + _blur(0.10), W, H, scale=(1.0, 0.42)),
                W, H, scale=(k, k)))
            if dkey == self.rig.get("default", "front") or not contact_w:
                contact_w = size[0] * k
        keys = []
        for t, f in zip(times, frames):
            if not keys or keys[-1][1] != f["drawing"]:
                keys.append((t, f["drawing"]))
        swkeys = keys if len(keys) > 1 else keys[0][1]
        sw = "".join(chars)  # stacked, crossfaded by amount
        csw = deform.switch_layer(casts, swkeys, desc=f"{self.char}-castsw")
        to_u = self.scene.to_units
        hh = self.height
        offs = [(t, to_u(f["x"], f["y"])) for t, f in zip(times, frames)]
        goffs = [(t, to_u(f["x"], f["gy"])) for t, f in zip(times, frames)]
        angs = [(t, -f["rot"]) for t, f in zip(times, frames)]
        scales = []
        for t, f in zip(times, frames):
            sxm = f["sx"] * f["msign"]
            if abs(sxm) < 0.001:            # spin edge-on: never zero
                sxm = 0.001 if sxm >= 0 else -0.001
            scales.append((t, (sxm, f["sy"])))
        air = [min(1.0, f["lift"] / (0.25 * hh)) for f in frames]
        actor = _group_layer(f"{self.char}-{self.index}", offs, angs,
                             scales, sw, W, H)
        # cast shadow stays on ground plane: NO body rotation (that made
        # an upright ghost behind a fallen actor); flatten+spread by lie
        csc = []
        for t, f in zip(times, frames):
            lie = min(1.0, abs(f["rot"]) / 72.0)
            csc.append((t, (f["sx"] * f["msign"] * (1 + 0.9 * lie),
                            f["sy"] * (1 - 0.55 * lie))))
        cast = _group_layer(
            f"{self.char}-{self.index}-cast", goffs, [(0, 0)], csc, csw, W, H,
            amounts=[(t, round(0.40 * (1 - 0.8 * a), 3))
                     for t, a in zip(times, air)])
        # contact shadow: soft ellipse on the ground, smaller and paler
        # in the air, longer when lying down
        ell = ('<layer type="circle" active="true" version="0.2" desc="c">'
               '<param name="color"><color><r>0.20</r><g>0.12</g>'
               '<b>0.05</b><a>1</a></color></param>'
               '<param name="radius"><real value="1.0"/></param></layer>')
        csize = contact_w * 0.55 / 100.0   # ellipse radius 1 unit
        cscales = []
        for t, f, a in zip(times, frames, air):
            lie = min(1.0, abs(f["rot"]) / 80.0)
            s = csize * abs(f["sx"]) * (1 - 0.55 * a)
            s = max(s, 0.02)
            cscales.append((t, (s * (1 + 1.3 * lie), s * (1 + 0.3 * lie))))
        cshadow = _group_layer(
            f"{self.char}-{self.index}-contact",
            [(t, (o[0], o[1] + 0.02)) for t, o in goffs], [(0, 0)],
            cscales,
            _static_group("ellipse", ell, W, H, scale=(1.0, 0.16))
            + _blur(0.12), W, H,
            amounts=[(t, round(0.55 * (1 - 0.7 * a), 3))
                     for t, a in zip(times, air)])
        return bones_all, cshadow + cast + actor


# ---------------- timeline (single source for props/validators) -------
class DeformTimeline:
    """Baked frames of a scene with deform actors (and, in a mixed
    scene, the cut-part actors' baked frames), in the same JSON shape
    as timeline.BakedSceneTimeline.to_json plus deform fields."""

    def __init__(self, scene, times, actors, cut_frames=None):
        self.scene, self.times, self.actors = scene, times, actors
        self.cut_frames = cut_frames or {}   # actor index -> frame list
        self.frames, self.errors = [], []

    def joint(self, ai, name, ti):
        a = self.actors.get(ai)
        if a is not None:
            return a.joint_px(ti, name)
        _pose, world, _s, _sx = self.cut_frames[ai][ti]
        return world[name][0]

    def actor_root(self, ai, ti):
        """(x, ground y, lift px) of any actor at frame ti."""
        a = self.actors.get(ai)
        if a is not None:
            f = a.frames[ti]
            return f["x"], f["gy"], f["lift"]
        spec = self.scene.spec["actors"][ai]
        pose, _w, _s, _sx = self.cut_frames[ai][ti]
        h = float(spec["height"])
        return (float(spec["x"]) + pose["dx"] * h, float(spec["y"]),
                max(0.0, -pose["dy"]) * h)

    def prop_state(self, prop, pi, ti):
        sc = self.scene
        t = self.times[ti]
        base = {k: v for k, v in prop.items()
                if k not in ("attach", "follow_actor", "follow_joint",
                             "follow_prop")}
        x, y, scale, amount, angle = sc.prop_state(base, t)
        at = prop.get("attach")
        if at and float(at.get("from", 0)) <= t < float(
                at.get("to", sc.duration + 1)):
            jx, jy = self.joint(int(at["actor"]), at["joint"], ti)
            x, y = jx + float(at.get("dx", 0)), jy + float(at.get("dy", 0))
        if "follow_actor" in prop:
            ai = int(prop["follow_actor"])
            if ai in self.actors:
                # deform actors draw their own contact + cast shadow
                amount = 0.0
            else:
                rx, _gy, lift = self.actor_root(ai, ti)
                h = float(sc.spec["actors"][ai]["height"])
                air = lift / h
                x = rx
                base_s = max(0.12, min(1.7, 1.22 - air * 5.2))
                scale = (base_s, base_s * (1.0 - min(0.65, air * 2.2)))
                amount = max(0.05, min(1.0, 1.0 - air * 5.8))
        fj = prop.get("follow_joint")
        if fj:
            jx, jy = self.joint(int(fj["actor"]), fj["joint"], ti)
            ground = float(fj.get("ground", y))
            x, y = jx, ground
            lift = max(0.0, ground - jy)
            scale = (max(0.45, 1.25 - lift / 260.0),
                     max(0.4, 1.0 - lift / 320.0))
            amount = min(amount, max(0.10, 1.0 - lift / 240.0))
        if "follow_prop" in prop:
            tp = int(prop["follow_prop"])
            tx, ty, _s, tam, _a = self.prop_state(
                sc.spec["props"][tp], tp, ti)
            ground = float(prop.get("ground", y))
            x, y = tx, ground
            ha = max(0.0, ground - ty)
            scale = max(0.30, 1.15 - ha / 300.0)
            amount = tam * max(0.18, 1.0 - ha / 280.0)
        return x, y, scale, amount, angle

    def bake(self):
        from .timeline import (prop_lifecycle, validate_lifecycle,
                               validate_mouth_gating,
                               validate_prop_entry_speed,
                               validate_prop_spawn)
        sc = self.scene
        props = sc.spec.get("props", [])
        baked = bool(sc.spec.get("timeline"))
        if baked:
            for prop in props:
                self.errors += validate_lifecycle(prop, sc.duration, sc.fps)
        n = len(sc.spec.get("actors", []))
        for ti, t in enumerate(self.times):
            fprops = []
            for pi, prop in enumerate(props):
                x, y, s, amount, ang = self.prop_state(prop, pi, ti)
                state = prop_lifecycle(prop, t, sc.duration) if baked \
                    else "static"
                if state == "hidden":
                    amount = 0.0
                fprops.append((x, y, s, amount, ang, state))
            faces = [sc.face_at(sc.spec["actors"][ai], t) for ai in range(n)]
            self.frames.append({"t": t, "props": fprops, "faces": faces})
        if baked:
            for pi, prop in enumerate(props):
                if prop.get("follow_actor") in self.actors:
                    continue
                fp = [f["props"][pi] for f in self.frames]
                self.errors += validate_prop_spawn(prop, fp, sc.width,
                                                   sc.height)
                self.errors += validate_prop_entry_speed(prop, fp, sc.fps)
            for ai in range(n):
                self.errors += validate_mouth_gating(
                    sc.spec["actors"][ai],
                    [f["faces"][ai] for f in self.frames], self.times)
        return self

    def _actor_json(self, ai, ti):
        a = self.actors.get(ai)
        if a is None:
            pose, w, _s, _sx = self.cut_frames[ai][ti]
            return {"rig": "cut", "dx": round(pose["dx"], 4),
                    "dy": round(pose["dy"], 4),
                    "head_turn": round(pose.get("head_turn", 0), 3),
                    "angles": {k: round(v, 2)
                               for k, v in pose["angles"].items()},
                    "joints": {k: [round(v[0][0], 1), round(v[0][1], 1)]
                               for k, v in w.items()}}
        f = a.frames[ti]
        h = a.height
        spec = a.spec
        d = a.drawings[f["drawing"]]
        joints = {}
        for jn in d.get("joints", {}):
            jx, jy = a.joint_px(ti, jn)
            joints[jn] = [round(jx, 1), round(jy, 1)]
        return {"rig": "deform", "drawing": f["drawing"],
                "mirror": f["mirror"],
                "dx": round((f["x"] - float(spec["x"])) / h, 4),
                "dy": round((f["y"] - float(spec["y"])) / h, 4),
                "rot": round(f["rot"], 2),
                "head_turn": round(f["turn"], 3),
                "scale": [round(f["sx"], 3), round(f["sy"], 3)],
                "angles": {b: round(a.bone_delta(f["drawing"], b, f["t"]), 2)
                           for b in d["bones"]},
                "blink": f["blink"], "mouth": f["viseme"],
                "joints": joints}

    def to_json(self):
        n = len(self.scene.spec.get("actors", []))
        out = {"version": "baked-deform-1", "fps": self.scene.fps,
               "duration": self.scene.duration, "errors": self.errors,
               "frames": []}
        for ti, f in enumerate(self.frames):
            out["frames"].append({
                "t": f["t"], "faces": f["faces"],
                "actors": [self._actor_json(ai, ti) for ai in range(n)],
                "props": [{"x": round(x, 1), "y": round(y, 1),
                           "amount": round(am, 3), "angle": round(ang, 2),
                           "state": st}
                          for x, y, _s, am, ang, st in f["props"]]})
        return out


def deform_scene_sif(scene, out_dir=None, relative=False, step=None):
    """Full .sif for a scene with deform actors. Cut-part actors in the
    same scene are built by the cut-part engine (generate.Scene) and
    merged by z; props can attach to / follow either kind."""
    spec = scene.spec
    actors = spec.get("actors", [])
    step = step or (1.0 / scene.fps)
    times, t = [], 0.0
    while t < scene.duration - 1e-9:
        times.append(round(t, 4))
        t += step
    times.append(scene.duration)

    def resolve(p):
        return scene._resolve(p, out_dir, relative).replace("\\", "/")

    layers, bones = [], []
    if spec.get("background"):
        layers.append((-10 ** 6, 0, _import_layer(
            resolve(spec["background"]), scene.to_units(0, 0),
            scene.to_units(scene.width, scene.height), "bg")))
    # cut-part actors (mixed scene): their own engine, same z scheme
    cut_ids = [i for i, a in enumerate(actors) if a.get("rig") != "deform"]
    cut_frames = {}
    if cut_ids:
        from .generate import Scene
        # look_target indices refer to the full cast; the sub-scene only
        # holds the cut-part actors, so their gaze keys are dropped there
        sub_actors = [{k: v for k, v in actors[i].items()
                       if k != "look_target"} for i in cut_ids]
        sub_spec = dict(spec, actors=sub_actors, props=[], background=None)
        sub = Scene(sub_spec)
        cut_layers, sub_frames = sub._cut_layers(out_dir, relative, step)
        for z, o, xml in cut_layers:
            layers.append((z, 10 + o, xml))
        for j, i in enumerate(cut_ids):
            cut_frames[i] = sub_frames[j]
    dactors = {i: DeformActor(scene, a, i)
               for i, a in enumerate(actors) if a.get("rig") == "deform"}
    for da in dactors.values():   # look_target reads the others' paths
        da.others = [dactors.get(j) or actors[j] for j in range(len(actors))]
    for da in dactors.values():
        da.bake(times)
    for i, da in dactors.items():
        bx, xml = da.emit(times, resolve)
        bones += bx
        layers.append((actors[i].get("z", 0) * 100 + 5, 1 + i, xml))
    tl = DeformTimeline(scene, times, dactors, cut_frames).bake()
    if spec.get("timeline") and tl.errors:
        raise ValueError("timeline validation: " + "; ".join(tl.errors))
    scene.baked = tl
    for pi, prop in enumerate(spec.get("props", [])):
        w = float(prop.get("w", 56))
        h = float(prop.get("h", w))
        offs, scales, amounts, angles = [], [], [], []
        for ti, t in enumerate(times):
            x, y, s, amount, ang, _st = tl.frames[ti]["props"][pi]
            offs.append((t, scene.to_units(x, y)))
            scales.append((t, s if isinstance(s, tuple) else (s, s)))
            amounts.append((t, amount))
            angles.append((t, -ang))
        inner = _import_layer(
            resolve(prop["file"]), (-w / 2 / PX_PER_UNIT, h / 2 / PX_PER_UNIT),
            (w / 2 / PX_PER_UNIT, -h / 2 / PX_PER_UNIT),
            prop.get("desc", "prop"))
        layers.append((prop.get("z", 50) * 100, 1000 + pi, _group_layer(
            prop.get("desc", "prop"), offs, angles, scales, inner,
            scene.width, scene.height, amounts=amounts)))
    layers.sort(key=lambda it: (it[0], it[1]))
    W, H = scene.width, scene.height
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<canvas version="1.2" width="{W}" height="{H}" '
            f'xres="2834.65" yres="2834.65" '
            f'view-box="{-W/200} {H/200} {W/200} {-H/200}" '
            f'fps="{scene.fps}" begin-time="0s" end-time="{scene.duration}s">\n'
            f"<name>{spec.get('name', 'deform-scene')}</name>\n"
            + deform.bones_section(bones) + "\n"
            + "\n".join(x for _z, _o, x in layers) + "\n</canvas>\n")
