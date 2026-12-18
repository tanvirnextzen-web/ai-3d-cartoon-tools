"""animate.py — timeline JSON -> animated Blender scene (plan 2.3).

Reads the timeline written by pipeline/build_timeline.py (schema:
pipeline/TIMELINE.md) and builds a fully keyed scene:
  * set spots + only the cast members that appear
  * locomotion with real ground travel: stride-matched walk (biped and
    quadruped) and hop (rabbit); actors turn toward where they go, then to
    their blocking heading. Feet are never animated in place while the body slides.
  * gestures (wave, point, jump, nod, laugh, bark, hold_ears ...) with
    anticipation and squash/stretch, hit-stop on punchlines
  * expressions from line emotions + listener reactions, random-but-seeded blinks
  * lip-sync: per-frame visemes (Rhubarb letters, or the RMS envelope fallback) on
    the speaker's own face mesh, so the mouth is anchored on the speaking face by
    construction
  * look-at: listeners turn heads/eyes to the speaker, speaker to the listener
    or camera
  * camera: one per-frame camera, cut per shot (wide / medium / two_shot /
    closeup), framing computed from the subjects, slow push-ins, punch-in zoom,
    vertical framing keeps the bottom subtitle zone clear
All channels are written as bulk F-curves (one key per frame), so evaluation is
exact and fast.

Use from Blender:
    import animate
    info = animate.build_from_timeline('episodes/pilot-3d/build/v001/timeline.json', 'vertical')
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import cast  # noqa: E402
import common as C  # noqa: E402
from sets import shimulpara as SET  # noqa: E402

RAD = math.pi / 180.0
EMOTION_MAP = {
    'happy': {'happy': 1.0}, 'excited': {'happy': 1.0, 'surprised': 0.35},
    'laughing': {'happy': 1.0}, 'proud': {'happy': 0.75}, 'teasing': {'happy': 0.65, 'angry': 0.2},
    'sad': {'sad': 1.0}, 'crying': {'sad': 1.0}, 'scared': {'scared': 1.0},
    'shocked': {'surprised': 1.0, 'scared': 0.35}, 'surprised': {'surprised': 1.0},
    'confused': {'surprised': 0.35, 'sad': 0.35}, 'angry': {'angry': 1.0},
    'frustrated': {'angry': 0.6, 'sad': 0.3}, 'calm': {'happy': 0.25},
    'explaining': {'happy': 0.35}, 'curious': {'surprised': 0.4, 'happy': 0.2},
    'dizzy': {'sad': 0.4, 'surprised': 0.4}, 'neutral': {}, 'idle': {},
}
EXPR_PROPS = ('happy', 'sad', 'scared', 'surprised', 'angry')
VISEME_PROPS = tuple('mouth_' + c for c in 'ABCDEFGH')

BIPED_BONES = ['root', 'hips', 'spine', 'head'] + [f'{b}_{s}' for b in (
    'arm', 'forearm', 'hand', 'leg', 'shin', 'foot') for s in 'LR']
QUAD_BONES = ['root', 'body', 'head'] + [f'tail_{i}' for i in range(1, 5)] + [
    f'{b}_{l}' for b in ('leg', 'shin') for l in ('FL', 'FR', 'BL', 'BR')]
LOC_BONES = {'root', 'hips', 'body', 'spine'}
SCALE_BONES = {'root', 'ear_L', 'ear_R'}


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def env(t, t0, t1, rin=0.15, rout=0.2):
    """0 -> 1 -> 0 window envelope."""
    if t <= t0 or t >= t1:
        return 0.0
    return min(ease((t - t0) / max(rin, 1e-3)), ease((t1 - t) / max(rout, 1e-3)))


def side_out(side, deg):
    """Raise an arm sideways: + for R, - for L (bones' local Z)."""
    return deg * RAD * (1 if side == 'R' else -1)


# ==========================================================================
# bulk F-curve writer
# ==========================================================================
class Channels:
    def __init__(self, n_frames):
        self.n = n_frames
        self.data = {}     # (owner name, path, index) -> [values per frame]
        self._owners = {}

    def set(self, owner, path, index, frame, value):
        key = (owner.name, path, index)
        arr = self.data.get(key)
        if arr is None:
            arr = self.data[key] = [None] * self.n
            self._owners[owner.name] = owner
        arr[frame] = value

    def flush(self):
        for (oname, path, index), vals in self.data.items():
            owner = self._owners[oname]
            fc = _fcurve(owner, path, index)
            last = 0.0
            co = []
            for f, v in enumerate(vals):
                if v is None:
                    v = last
                last = v
                co += [float(f + 1), float(v)]
            kp = fc.keyframe_points
            kp.add(self.n)
            kp.foreach_set('co', co)
            kp.foreach_set('interpolation', [1] * self.n)   # LINEAR
            fc.update()


def _fcurve(owner, path, index):
    ad = owner.animation_data or owner.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(owner.name + '_anim')
    act = ad.action
    if hasattr(act, 'fcurve_ensure_for_datablock'):          # Blender 4.4+ slotted actions
        return act.fcurve_ensure_for_datablock(owner, path, index=index)
    fc = act.fcurves.find(path, index=index)
    return fc or act.fcurves.new(path, index=index)


# ==========================================================================
# actors
# ==========================================================================
class Actor:
    def __init__(self, cid, rig, n):
        self.cid, self.rig, self.n = cid, rig, n
        self.kind = rig['cast_kind']
        self.gait = rig.get('gait', 'walk')
        self.hip = float(rig['hip_z'])
        self.height = float(rig['height'])
        self.T = float(rig.get('gait_T', 0.8))
        self.A = float(rig.get('gait_A', 22.0)) * RAD
        self.stoop = float(rig.get('stoop', 0.0)) * RAD
        self.speed = self.hip * self.A * 4.0 / self.T          # stance foot speed
        if self.gait == 'hop':
            self.speed = 0.55 * self.height / self.T * 0.5
        self.bones = [b for b in (BIPED_BONES if self.kind == 'biped' else QUAD_BONES)
                      if b in rig.pose.bones]
        self.props = [p for p in EXPR_PROPS + VISEME_PROPS + ('blink', 'look_x', 'look_z')
                      if p in rig.keys()]
        self.present = [False] * n
        self.px = [0.0] * n
        self.py = [0.0] * n
        self.hd = [0.0] * n
        self.s = [0.0] * n        # locomotion speed factor 0..1
        self.phase = [0.0] * n
        self.lift = [0.0] * n     # hop height
        self.gestures = []        # (type, t0, t1, params)
        self.expr = [dict() for _ in range(n)]
        self.vis = [None] * n
        self.speaking = [False] * n
        self.look = [None] * n    # target: actor id | 'camera' | None
        self.blinks = []
        rnd = random.Random(sum(ord(c) for c in cid) * 7919)
        t = rnd.uniform(0.5, 2.0)
        while t < n / C.FPS:
            self.blinks.append(t)
            t += rnd.uniform(2.2, 4.6)

    def head_point(self, f):
        return Vector((self.px[f], self.py[f], self.height * 0.88))

    def has(self, prop):
        return prop in self.rig.keys()


# ==========================================================================
# locomotion simulation
# ==========================================================================
def _angle_to(dx, dy):
    """heading that faces direction (dx, dy): facing = (sin h, -cos h)."""
    return math.atan2(dx, -dy)


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def simulate(actors, tl, n, half_w):
    fps = C.FPS
    dt = 1.0 / fps
    scenes = tl['scenes']
    acts = sorted(tl.get('actions', []), key=lambda a: a['start'])
    for a in actors.values():
        moves = [x for x in acts if x['who'] == a.cid and x['type'] in ('enter', 'exit', 'walk_to', 'turn')]
        cur = None            # active move dict
        x = y = h = 0.0
        goal_h = 0.0
        present = False
        phase = 0.0
        scene_idx = -1
        exited = False
        for f in range(n):
            t = f * dt
            # scene change: teleport to blocking
            si = max([i for i, s in enumerate(scenes) if s['start'] <= t + 1e-6] or [0])
            if si != scene_idx:
                scene_idx = si
                sc = scenes[si]
                o = SET.spot_origin(sc['spot'])
                # an actor who enters later in this scene is off stage until then
                enters_later = any(m['type'] == 'enter' and sc['start'] - 1e-6 <= m['start'] < sc['end']
                                   for m in moves)
                present = a.cid in sc['cast'] and not enters_later
                exited = False
                if a.cid in sc.get('blocking', {}):
                    bx, by, bh = sc['blocking'][a.cid]
                    x, y, h = o.x + bx, o.y + by, bh * RAD
                    goal_h = h
                cur = None
            sc = scenes[scene_idx]
            o = SET.spot_origin(sc['spot'])
            # start moves
            for m in moves:
                if m.get('_done') or m.get('_started') or m['start'] > t + 1e-6:
                    continue
                if not (sc['start'] - 1e-6 <= m['start'] < sc['end']):
                    continue
                m['_started'] = True
                if m['type'] == 'turn':
                    goal_h = m.get('heading', 0.0) * RAD
                    m['_done'] = True
                    continue
                bl = sc.get('blocking', {}).get(a.cid, [0.0, 0.0, 0.0])
                if m['type'] == 'enter':
                    side = -1 if m.get('from', 'left') == 'left' else 1
                    x, y = o.x + side * (half_w + 1.2), o.y + bl[1]
                    tx, ty = o.x + bl[0], o.y + bl[1]
                    h = _angle_to(tx - x, ty - y)
                    present = True
                    exited = False
                    end_h = m.get('heading', bl[2]) * RAD
                elif m['type'] == 'exit':
                    side = -1 if m.get('to', 'right') == 'left' else 1
                    tx, ty = o.x + side * (half_w + 1.6), y
                    end_h = None
                else:
                    tx, ty = o.x + m['to'][0], o.y + m['to'][1]
                    end_h = m['heading'] * RAD if 'heading' in m else None
                cur = dict(m=m, tx=tx, ty=ty, end_h=end_h, t0=t)
            s = 0.0
            if cur:
                dx, dy = cur['tx'] - x, cur['ty'] - y
                dist = math.hypot(dx, dy)
                if dist < 0.02:
                    if cur['end_h'] is not None:
                        goal_h = cur['end_h']
                    if cur['m']['type'] == 'exit':
                        exited = True
                    cur['m']['_done'] = True
                    cur = None
                else:
                    want = _angle_to(dx, dy)
                    diff = _wrap(want - h)
                    h += max(-1, min(1, diff)) * min(abs(diff), 7.0 * dt)
                    goal_h = h
                    if abs(diff) < 0.6:
                        ramp = ease((t - cur['t0']) / 0.25)
                        s = max(0.2, min(1.0, dist / 0.35)) * ramp
                        step = a.speed * s * dt
                        if a.gait == 'hop':
                            p = (phase / (2 * math.pi)) % 1.0
                            step = a.speed * s * dt * (2.0 if 0.25 <= p < 0.75 else 0.0)
                            if p < 0.25 or p >= 0.75:
                                step = 0.0
                        step = min(step, dist)
                        x += dx / dist * step
                        y += dy / dist * step
            else:
                diff = _wrap(goal_h - h)
                h += max(-1, min(1, diff)) * min(abs(diff), 5.0 * dt)
            if s > 0.01 or (a.gait == 'hop' and cur):
                phase += 2 * math.pi / a.T * dt
            a.present[f] = present and not exited
            a.px[f], a.py[f], a.hd[f], a.s[f], a.phase[f] = x, y, h, s, phase
            if a.gait == 'hop':
                p = (phase / (2 * math.pi)) % 1.0
                a.lift[f] = (0.13 * a.height * math.sin(math.pi * (p - 0.25) / 0.5)
                             if (0.25 <= p < 0.75 and s > 0.01) else 0.0)


# ==========================================================================
# performance tracks (emotion, speech, look, gestures)
# ==========================================================================
def fill_tracks(actors, tl, n):
    fps = C.FPS
    for ln in tl['lines']:
        who = ln['speaker']
        f0 = int(round(ln['start'] * fps))
        f1 = int(round((ln['start'] + ln['duration']) * fps))
        emo = EMOTION_MAP.get((ln.get('emotion') or 'neutral').lower(), {})
        listeners = [c for c in actors if c != who]
        if who in actors:
            a = actors[who]
            vis = ln.get('visemes') or ''
            for k in range(max(0, f0), min(n, f1)):
                a.speaking[k] = True
                ch = vis[k - f0] if k - f0 < len(vis) else 'X'
                a.vis[k] = ch
                a.look[k] = ln.get('to')
            _add_emotion(a, emo, ln['start'] - 0.1, ln['start'] + ln['duration'] + 0.35, n)
        for c, emo_name in (ln.get('reactions') or {}).items():
            if c in actors:
                _add_emotion(actors[c], EMOTION_MAP.get(emo_name, {}), ln['start'] + 0.2,
                             ln['start'] + ln['duration'] + 0.6, n)
        for c in listeners:
            if c in actors:
                for k in range(max(0, f0), min(n, f1 + int(0.3 * fps))):
                    if actors[c].look[k] is None:
                        actors[c].look[k] = who
        if who in actors and not ln.get('to'):
            # speaker looks at the nearest present listener; camera on punchlines/outro
            for k in range(max(0, f0), min(n, f1)):
                a = actors[who]
                if ln.get('punchline') or ln.get('outro') or ln.get('to_camera'):
                    a.look[k] = 'camera'
                    continue
                best, bd = None, 1e9
                for c in listeners:
                    if c in actors and actors[c].present[k]:
                        d = math.hypot(actors[c].px[k] - a.px[k], actors[c].py[k] - a.py[k])
                        if d < bd:
                            best, bd = c, d
                a.look[k] = best or 'camera'
    for g in tl.get('actions', []):
        if g['who'] in actors and g['type'] not in ('enter', 'exit', 'walk_to', 'turn'):
            actors[g['who']].gestures.append((g['type'], g['start'], g['start'] + g.get('duration', 1.2), g))


def _add_emotion(a, emo, t0, t1, n):
    fps = C.FPS
    for k in range(max(0, int(t0 * fps)), min(n, int(t1 * fps) + 1)):
        w = env(k / fps, t0, t1, 0.15, 0.25)
        for p, v in emo.items():
            if not a.has(p):           # e.g. Puchu has no 'angry': read it as cross-sad
                p, v = ('sad', v * 0.5) if p == 'angry' else (p, 0.0)
            a.expr[k][p] = max(a.expr[k].get(p, 0.0), v * w)


# ==========================================================================
# gestures
# ==========================================================================
def gesture_pose(a, kind, t, t0, t1, g):
    """Return (pose dict, props dict). pose: {bone: {'rot':(x,y,z) | 'loc' | 'scale'}} absolute."""
    u = (t - t0) / max(t1 - t0, 1e-3)
    lt = t - t0
    P, props = {}, {}
    biped = a.kind == 'biped'
    side = g.get('side', 'R')

    def rot(b, x=0.0, y=0.0, z=0.0):
        P.setdefault(b, {})['rot'] = (x * RAD, y * RAD, z * RAD)

    def loc(b, v):
        P.setdefault(b, {})['loc'] = (0.0, v, 0.0)

    def scale(b, sx, sy, sz):
        P.setdefault(b, {})['scale'] = (sx, sy, sz)

    if kind in ('jump', 'scared_jump', 'happy_jump'):
        h = g.get('height', 0.22 * a.height)
        crouch, air0, air1 = 0.18, 0.25, 0.75
        body = 'hips' if biped else 'body'
        if u < crouch:                                    # anticipation
            k = ease(u / crouch)
            scale('root', 1 + 0.08 * k, 1 - 0.14 * k, 1 + 0.08 * k)
        elif u < air1:
            k = (u - air0) / (air1 - air0)
            z = h * math.sin(math.pi * max(0.0, min(1.0, k)))
            loc(body, z)
            st = 1 + 0.10 * max(0.0, 1 - abs(k - 0.15) * 4)     # stretch on take-off
            scale('root', 1 / math.sqrt(st), st, 1 / math.sqrt(st))
            if biped:
                up = 160 if kind == 'scared_jump' else 140
                for s in 'LR':
                    rot(f'arm_{s}', -10, 0, side_out(s, up) / RAD)
                    rot(f'leg_{s}', -25)
                    rot(f'shin_{s}', 50)
            else:
                for l in ('FL', 'FR'):
                    rot(f'leg_{l}', -35)
                    rot(f'shin_{l}', 55)
                for l in ('BL', 'BR'):
                    rot(f'leg_{l}', 30)
                    rot(f'shin_{l}', 40)
        else:                                             # landing squash
            k = 1 - ease((u - air1) / (1 - air1))
            scale('root', 1 + 0.10 * k, 1 - 0.16 * k, 1 + 0.10 * k)
    elif kind == 'wave':
        osc = math.sin(2 * math.pi * 2.5 * lt)
        if biped:
            rot(f'arm_{side}', -15, 0, side_out(side, 150) / RAD)
            rot(f'forearm_{side}', 0, 0, side_out(side, 15 + 25 * osc) / RAD)
            rot('head', 0, 0, 8)
        else:
            leg, zs = ('FR', 1) if side == 'R' else ('FL', -1)
            # paw up and out beside the cheek (clear of the big head), as in render_test
            rot(f'leg_{leg}', -20, 0, zs * (130 + 14 * osc))
            rot(f'shin_{leg}', -35 - 12 * osc)
            rot('body', -5, 3, -4 * zs)
            rot('head', 0, 0, 9)
    elif kind == 'point':
        if biped:
            rot(f'arm_{side}', -85, 0, side_out(side, 8) / RAD)
            rot(f'forearm_{side}', -5)
            rot('spine', 0, -10 if side == 'R' else 10)
        else:
            leg = 'FR' if side == 'R' else 'FL'
            rot(f'leg_{leg}', -70)
            rot('head', -5)
    elif kind == 'shrug' and biped:
        for s in 'LR':
            rot(f'arm_{s}', -20, 0, side_out(s, 35) / RAD)
            rot(f'forearm_{s}', -70)
        loc('spine', 0.02)
        rot('head', 0, 0, 10)
    elif kind == 'nod':
        rot('head', 12 * math.sin(2 * math.pi * 2.2 * lt))
    elif kind == 'shake_head':
        rot('head', 0, 18 * math.sin(2 * math.pi * 2.5 * lt))
    elif kind == 'laugh':
        b = math.sin(2 * math.pi * 5 * lt)
        if biped:
            rot('spine', -12 + 3 * b)
            rot('head', -15 + 4 * b)
            for s in 'LR':
                rot(f'arm_{s}', -35, 0, side_out(s, 10) / RAD)
                rot(f'forearm_{s}', -60)
        else:
            rot('body', -10 + 3 * b)
            rot('head', -12 + 4 * b)
            for i in range(1, 5):
                rot(f'tail_{i}', 0, 0, 30 * math.sin(2 * math.pi * 4 * lt - 0.7 * i))
        scale('root', 1, 1 + 0.03 * b, 1)
    elif kind == 'facepalm' and biped:
        rot(f'arm_{side}', -110, 0, side_out(side, 15) / RAD)
        rot(f'forearm_{side}', -110)
        rot('head', 12)
    elif kind == 'think' and biped:
        rot(f'arm_{side}', -40)
        rot(f'forearm_{side}', -125)
        rot('head', 0, -8, 10)
    elif kind == 'clap' and biped:
        c = math.sin(2 * math.pi * 4 * lt)
        for s in 'LR':
            rot(f'arm_{s}', -55, 0, -side_out(s, 15) / RAD)
            rot(f'forearm_{s}', -40, 0, -side_out(s, 35 + 15 * c) / RAD)
    elif kind == 'hands_up' and biped:
        for s in 'LR':
            rot(f'arm_{s}', -10, 0, side_out(s, 155) / RAD)
    elif kind == 'talk' and biped:
        b = math.sin(2 * math.pi * 1.6 * lt)
        rot(f'arm_{side}', -20 + 10 * b, 0, side_out(side, 12) / RAD)
        rot(f'forearm_{side}', -45 - 10 * b)
    elif kind == 'bark':
        j = abs(math.sin(2 * math.pi * 3 * lt))
        rot('head', -10 - 14 * j)
        if not biped:
            rot('body', 4 * j)
        props['mouth_D'] = j
    elif kind == 'hold_ears':
        stretch = 1.0 + 0.6 * ease(min(1.0, u * 3))
        for s in 'LR':
            scale(f'ear_{s}', 0.85, stretch, 0.85)
        if biped:
            for s in 'LR':
                rot(f'arm_{s}', -30, 0, side_out(s, 150) / RAD)
                rot(f'forearm_{s}', -100)
        else:
            rot('body', -26)
            rot('head', 8)
            for l, sz in (('FL', -1), ('FR', 1)):
                rot(f'leg_{l}', -150, 0, 14 * sz)
                rot(f'shin_{l}', -40)
            for l in ('BL', 'BR'):
                rot(f'leg_{l}', -18)
                rot(f'shin_{l}', 20)
    elif kind == 'wag' and not biped:
        for i in range(1, 5):
            rot(f'tail_{i}', 0, 0, 35 * math.sin(2 * math.pi * 4 * lt - 0.6 * i))
    elif kind == 'shiver':
        sh = math.sin(2 * math.pi * 11 * lt)
        rot('spine' if biped else 'body', 0, 0, 2.5 * sh)
        scale('root', 1 + 0.01 * sh, 1, 1 + 0.01 * sh)
    elif kind == 'look_around':
        rot('head', 0, 35 * math.sin(2 * math.pi * 0.8 * lt))
    return P, props


# ==========================================================================
# per-frame pose evaluation
# ==========================================================================
def hit_time(t, hitstops):
    for hs in hitstops:
        if hs['start'] <= t < hs['start'] + hs['frames'] / C.FPS:
            return hs['start']
    return t


def base_pose(a, f, tb):
    P = {b: {'rot': [0.0, 0.0, 0.0], 'loc': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0]} for b in a.bones}
    for s in ('L', 'R'):
        if f'ear_{s}' in a.rig.pose.bones:
            P[f'ear_{s}'] = {'rot': None, 'loc': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0]}
    s = a.s[f]
    ph = a.phase[f]
    br = math.sin(2 * math.pi * 0.35 * tb)        # breathing
    if a.kind == 'biped':
        P['spine']['rot'][0] = a.stoop + 1.2 * RAD * br * (1 - s)
        for side, sgn in (('L', 1), ('R', -1)):
            P[f'arm_{side}']['rot'][2] = side_out(side, 6 + 1.5 * br)
            P[f'forearm_{side}']['rot'][0] = -8 * RAD
        if s > 0.01:                                 # walk
            A = a.A * s
            for side, off in (('L', 0.0), ('R', math.pi)):
                sw = math.sin(ph + off)
                lift = math.radians(55) * s * max(0.0, -math.cos(ph + off))
                P[f'leg_{side}']['rot'][0] = A * sw
                P[f'shin_{side}']['rot'][0] = lift
                P[f'foot_{side}']['rot'][0] = -0.5 * (A * sw + lift)
                P[f'arm_{side}']['rot'][0] = -0.7 * A * sw
                P[f'forearm_{side}']['rot'][0] = -18 * RAD * s
            P['hips']['loc'][1] = -0.018 * s * math.cos(2 * ph)
            P['spine']['rot'][1] = 5 * RAD * s * math.sin(ph)
            P['spine']['rot'][0] += 3 * RAD * s
    else:
        body = 'body'
        P[body]['loc'][1] = 0.006 * br
        if a.gait == 'hop':
            p = (ph / (2 * math.pi)) % 1.0
            air = 0.25 <= p < 0.75 and s > 0.01
            P[body]['loc'][1] += a.lift[f]
            if s > 0.01:
                k = math.sin(math.pi * (p - 0.25) / 0.5) if air else 0.0
                for l in ('BL', 'BR'):
                    P[f'leg_{l}']['rot'][0] = (35 * k) * RAD
                    P[f'shin_{l}']['rot'][0] = (25 * k) * RAD
                for l in ('FL', 'FR'):
                    P[f'leg_{l}']['rot'][0] = (-30 * k) * RAD
                squash = 0.0 if air else math.sin(math.pi * ((p + 0.25) % 1.0) / 0.5) * 0.08
                P['root']['scale'] = [1 + squash * 0.5, 1 - squash, 1 + squash * 0.5]
        elif s > 0.01:
            for leg, off in (('FL', 0.0), ('BR', 0.0), ('FR', math.pi), ('BL', math.pi)):
                P[f'leg_{leg}']['rot'][0] = a.A * s * math.sin(ph + off)
                P[f'shin_{leg}']['rot'][0] = math.radians(48) * s * max(0.0, -math.cos(ph + off))
            P[body]['loc'][1] += 0.012 * s * math.cos(2 * ph)
            P[body]['rot'][2] = 1.5 * RAD * s * math.sin(ph)
            P['head']['rot'][0] = -2.5 * RAD * s * math.cos(2 * ph)
        happy = a.expr[f].get('happy', 0.0)
        freq = 1.0 + 1.0 * happy
        amp = (10 + 10 * happy) * RAD
        for i in range(1, 5):
            if f'tail_{i}' in P:
                P[f'tail_{i}']['rot'][2] = amp * math.sin(2 * math.pi * freq * tb - 0.7 * i)
                P[f'tail_{i}']['rot'][0] = -4 * RAD * happy
    return P


MOUTH_OPEN = {'A': 0.0, 'B': 0.2, 'C': 0.6, 'D': 1.0, 'E': 0.7, 'F': 0.4, 'G': 0.2, 'H': 0.5, 'X': 0.0}


def micro_life(a, f, tb, P):
    """Keeps still characters alive (UPGRADE-SOFT P5): a slow, per-character head
    drift when not walking, and while speaking a small chin lift on open vowels
    (smoothed over 5 frames so it never jitters)."""
    if 'head' not in P or P['head'].get('rot') is None:
        return
    sd = (sum(map(ord, a.rig.name)) % 97) * 0.37
    idle = max(0.0, 1.0 - 3.0 * a.s[f])
    P['head']['rot'][2] += idle * 1.8 * RAD * math.sin(2 * math.pi * 0.21 * tb + sd)
    P['head']['rot'][0] += idle * 1.2 * RAD * math.sin(2 * math.pi * 0.29 * tb + 1.3 * sd)
    if a.speaking[f]:
        n = len(a.vis)
        win = [MOUTH_OPEN.get(a.vis[k] or 'X', 0.0) for k in range(max(0, f - 2), min(n, f + 3))]
        opn = sum(win) / max(1, len(win))
        P['head']['rot'][0] += -2.2 * RAD * opn
        P['head']['rot'][2] += 1.0 * RAD * opn * math.sin(2 * math.pi * 0.5 * tb + sd)


def apply_look(a, f, P, props, cam_pos):
    tgt = a.look[f]
    if tgt is None or not a.present[f]:
        return
    if tgt == 'camera':
        tx, ty = cam_pos.x, cam_pos.y
    elif isinstance(tgt, str) and tgt in ACTORS and ACTORS[tgt].present[f]:
        tx, ty = ACTORS[tgt].px[f], ACTORS[tgt].py[f]
    else:
        return
    h = a.hd[f]
    fx, fy = math.sin(h), -math.cos(h)
    dx, dy = tx - a.px[f], ty - a.py[f]
    yaw = math.atan2(fx * dy - fy * dx, fx * dx + fy * dy)
    lim = 55 * RAD if a.kind == 'biped' else 45 * RAD
    head_yaw = max(-lim, min(lim, yaw))
    w = 0.85 if a.s[f] < 0.05 else 0.3
    P['head']['rot'][1] += head_yaw * w
    props['look_x'] = max(-1.0, min(1.0, (yaw - head_yaw * w) / (35 * RAD)))


def blend_pose(P, G, w):
    for b, ch in G.items():
        if b not in P:
            P[b] = {'rot': [0.0, 0.0, 0.0], 'loc': [0.0, 0.0, 0.0], 'scale': [1.0, 1.0, 1.0]}
        for key in ('rot', 'loc', 'scale'):
            if key in ch and P[b].get(key) is not None:
                P[b][key] = [p * (1 - w) + g * w for p, g in zip(P[b][key], ch[key])]


ACTORS = {}


def key_actor(a, chan, n, tl, cam_positions):
    rig = a.rig
    hitstops = tl.get('hitstops', [])
    fps = C.FPS
    for f in range(n):
        t = f / fps
        tb = hit_time(t, hitstops)
        if a.present[f]:
            chan.set(rig, 'location', 0, f, a.px[f])
            chan.set(rig, 'location', 1, f, a.py[f])
            chan.set(rig, 'location', 2, f, 0.0)
        else:
            chan.set(rig, 'location', 0, f, a.px[f])
            chan.set(rig, 'location', 1, f, a.py[f])
            chan.set(rig, 'location', 2, f, -60.0)
        chan.set(rig, 'rotation_euler', 2, f, a.hd[f])
        P = base_pose(a, f, tb)
        props = {p: 0.0 for p in a.props}
        for p, v in a.expr[f].items():
            if p in props:
                props[p] = v
        # blinks
        bl = 0.0
        for bt in a.blinks:
            bl = max(bl, env(t, bt, bt + 0.16, 0.06, 0.08))
        props['blink'] = bl
        # lip-sync
        ch = a.vis[f]
        if ch and ch != 'X' and f'mouth_{ch}' in props:
            props[f'mouth_{ch}'] = 1.0
            if a.kind != 'biped' and ch in 'CDE':
                P['head']['rot'][0] += -2.5 * RAD
        micro_life(a, f, tb, P)
        if a.speaking[f] and a.kind == 'biped' and a.s[f] < 0.05:
            G, _ = gesture_pose(a, 'talk', tb, 0, 1e9, {'side': 'R' if (f // 48) % 2 else 'L'})
            blend_pose(P, G, 0.5)
        # gestures (hit-stop time) — later ones win
        for kind, t0, t1, g in a.gestures:
            if t0 <= tb <= t1:
                w = env(tb, t0, t1, 0.15, 0.2) if kind not in ('jump', 'scared_jump', 'happy_jump') else 1.0
                G, gp = gesture_pose(a, kind, tb, t0, t1, g)
                blend_pose(P, G, w)
                for p, v in gp.items():
                    if p in props:
                        props[p] = max(props[p], v * w)
        apply_look(a, f, P, props, cam_positions[f])
        for b, ch_ in P.items():
            if b not in rig.pose.bones:
                continue
            path = f'pose.bones["{b}"]'
            if ch_.get('rot') is not None:
                for i in range(3):
                    chan.set(rig, path + '.rotation_euler', i, f, ch_['rot'][i])
            if b in LOC_BONES:
                for i in range(3):
                    chan.set(rig, path + '.location', i, f, ch_['loc'][i])
            if b in SCALE_BONES:
                for i in range(3):
                    chan.set(rig, path + '.scale', i, f, ch_['scale'][i])
        for p, v in props.items():
            chan.set(rig, f'["{p}"]', 0, f, v)


# ==========================================================================
# camera
# ==========================================================================
SENSOR_H = 24.0
LENS = 35.0


def camera_track(actors, tl, n, aspect_ratio, vertical):
    fps = C.FPS
    tan_v = (SENSOR_H / 2) / LENS
    tan_h = tan_v * aspect_ratio
    shots = sorted(tl['shots'], key=lambda s: s['start'])
    out = []
    for f in range(n):
        t = f / fps
        si = max([i for i, s in enumerate(shots) if s['start'] <= t + 1e-6] or [0])
        sh = shots[si]
        f0 = int(round(sh['start'] * fps))
        f1 = min(n - 1, int(round((sh['start'] + sh['duration']) * fps)))
        subs = [actors[c] for c in sh.get('subjects', []) if c in actors]
        subs = [a for a in subs if any(a.present[k] for k in range(f0, f1 + 1))] or \
            [a for a in actors.values() if a.present[min(max(f, f0), n - 1)]] or list(actors.values())[:1]
        kind = sh.get('type', 'medium')
        if kind == 'wide':
            frames = range(f0, f1 + 1)
        else:
            frames = range(max(f0, f - 3), min(f1, f + 3) + 1)
        xs, ys, hs = [], [], []
        for a in subs:
            for k in frames:
                if a.present[k]:
                    xs.append(a.px[k])
                    ys.append(a.py[k])
                    hs.append(a.height)
        if not xs:
            a = subs[0]
            xs, ys, hs = [a.px[f]], [a.py[f]], [a.height]
        cx, cy = (min(xs) + max(xs)) / 2, sum(ys) / len(ys)
        hmax = max(hs)
        spread = max(xs) - min(xs)
        if kind == 'wide':
            E, W, tz, pitch = max(hmax * 1.9, 2.4), spread + 2.4, hmax * 0.50, 10
        elif kind == 'closeup':
            a = subs[0]
            ht = float(a.rig['head_top'][2])
            mz = float(a.rig['mouth_rest'][2])
            E = max(0.85, (ht - mz) * 2.8 + 0.25)
            W, tz, pitch = E * 0.6, (ht + mz) / 2, 3
        elif kind == 'two_shot' or len(subs) > 1:
            E, W, tz, pitch = hmax * 1.30, spread + 1.4, hmax * 0.55, 6
        else:
            E, W, tz, pitch = hmax * 1.25, 1.2, hmax * 0.55, 6
        tz -= E * (0.15 if vertical else 0.06)        # keep the subtitle zone clear
        d = max(E / 2 / tan_v, W / 2 / tan_h)
        u = (t - sh['start']) / max(sh['duration'], 1e-3)
        if kind != 'wide':
            d *= 1 - 0.06 * ease(u)
        if sh.get('punch'):
            d *= 1 - 0.22 * ease(min(1.0, (t - sh['start']) / 0.25))
        yaw = {0: 0.0, 1: 12.0, 2: -12.0}[si % 3] * RAD if kind in ('medium', 'two_shot') else 0.0
        yaw += sh.get('yaw', 0.0) * RAD
        p = pitch * RAD
        target = Vector((cx, cy, tz))
        off = Vector((math.sin(yaw) * d * math.cos(p), -math.cos(yaw) * d * math.cos(p),
                      d * math.sin(p)))
        pos = target + off
        shake = sh.get('shake', 0.0)
        if shake:
            pos += Vector((math.sin(t * 61) * shake, 0, math.sin(t * 47) * shake)) * env(t, sh['start'], sh['start'] + 0.5, 0.02, 0.3)
        out.append((pos, target))
    return out


# ==========================================================================
# build
# ==========================================================================
def build_from_timeline(path_or_dict, aspect='vertical', samples=16, percent=100):
    tl = path_or_dict if isinstance(path_or_dict, dict) else json.load(open(path_or_dict, encoding='utf-8'))
    tl = json.loads(json.dumps(tl))           # private copy (we mark moves as started)
    vertical = aspect == 'vertical'
    w, h = C.VERTICAL if vertical else C.LANDSCAPE
    C.reset_scene()
    scene = C.setup_render(w, h, samples=samples, percent=percent)
    fps = C.FPS
    n = int(math.ceil(tl['duration'] * fps))
    scene.frame_start, scene.frame_end = 1, n
    C.add_lights()
    spots = sorted({s['spot'] for s in tl['scenes']})
    SET.build_set(spots)
    mood = SET.apply_mood(tl.get('mood', 'day'))   # sky + light tint; fireflies only in 'evening'
    cast_ids = sorted({c for s in tl['scenes'] for c in s['cast']}
                      | {a['who'] for a in tl.get('actions', [])})
    ACTORS.clear()
    for cid in cast_ids:
        rig = cast.build(cid, location=(0, 0, -60))
        ACTORS[cid] = Actor(cid, rig, n)
    tan_v = (SENSOR_H / 2) / LENS
    half_w = 3.4 * tan_v * (w / h) * 1.6 + 0.4
    simulate(ACTORS, tl, n, half_w)
    fill_tracks(ACTORS, tl, n)

    cam = C.add_camera(lens=LENS)
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.sensor_height = SENSOR_H
    track = camera_track(ACTORS, tl, n, w / h, vertical)
    chan = Channels(n)
    for f, (pos, tgt) in enumerate(track):
        rot = C.look_rotation(tgt - pos)
        for i in range(3):
            chan.set(cam, 'location', i, f, pos[i])
            chan.set(cam, 'rotation_euler', i, f, rot[i])
    for a in ACTORS.values():
        key_actor(a, chan, n, tl, [p for p, _ in track])
    chan.flush()
    scene.frame_set(1)
    return {'scene': scene, 'frames': n, 'actors': ACTORS, 'camera': cam, 'timeline': tl,
            'aspect': aspect, 'mood': mood}


def qc_tracks(info, path):
    """Per frame: speaker, every present actor's mouth in normalised screen space."""
    from bpy_extras.object_utils import world_to_camera_view
    scene, cam = info['scene'], info['camera']
    fps = C.FPS
    lines = info['timeline']['lines']
    out = []
    for f in range(info['frames']):
        scene.frame_set(f + 1)
        t = f / fps
        speaker = next((ln['speaker'] for ln in lines
                        if ln['start'] <= t < ln['start'] + ln['duration']), None)
        row = {'frame': f + 1, 'speaker': speaker, 'actors': {}}
        for cid, a in info['actors'].items():
            if not a.present[f]:
                continue
            rig = a.rig
            pb = rig.pose.bones['head']
            rest = Vector(rig['mouth_rest'])
            m = rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ rest
            v = world_to_camera_view(scene, cam, m)
            row['actors'][cid] = {'mouth': [round(v.x, 4), round(v.y, 4), round(v.z, 3)]}
        out.append(row)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh)
    return path
