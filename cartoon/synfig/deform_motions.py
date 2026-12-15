"""Motion library for deform-rig actors (same 30 names as motions.json).

A deform actor is one locked drawing bent by a few bones, so a motion is
not a joint-angle pose set: it is a handful of channels evaluated per
frame, plus a hint for which locked drawing reads best.

channels(name, u, tin, dur, params) -> dict
  u    0..1 through the segment, tin = seconds into it, dur = length
  dy   lift, fraction of actor height (negative = up, off the ground)
  rot  whole-body lean around the feet, degrees, + = clockwise on screen
  sx, sy   body scale multipliers (squash/stretch, volume kept roughly)
  shake    horizontal tremble, fraction of height
  bones    {bone: degrees}; applied to whichever drawing has that bone
           (bone names: head, body, legL/legR, arm/paw, armL/armR,
           foreL/foreR, upper/fore, tail1..4, earL/earR)
  hint     expression drawing that suits the motion (used only if the
           character has it and the scene does not override it)
  cycle    locomotion cycle name (walk/run/hop) when the rig has one
  travel   True: the segment moves dx_from -> dx_to at steady speed
  eyes     "closed" to hold the lids shut (sleep)
  impact   seconds into the segment of a landing/hit (weight settle)

Timing follows TV cut-out practice: anticipation before big moves,
overshoot on landing, holds on the key pose, secondary motion (ears,
tail, head) trailing the body.
"""
import math

NAMES = ["angry", "bow", "clap", "crouch", "dance", "eat", "fall", "hop",
         "idle", "jump", "kick", "laugh", "nod", "point", "run", "sad",
         "scared", "shake_head", "shrug", "sit", "sleep", "sneak", "spin",
         "startle", "talk", "talk_excited", "think", "throw", "walk",
         "wave"]


def _s(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _bump(u, a, b):
    """0 -> 1 -> 0 over [a, b] (smooth in, smooth out)."""
    if u <= a or u >= b:
        return 0.0
    m = (a + b) / 2
    return _s((u - a) / (m - a)) if u < m else _s((b - u) / (b - m))


def _settle(t, amp, freq=2.4, damp=6.0):
    """Damped overshoot after an impact at t=0."""
    if t < 0:
        return 0.0
    return amp * math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def _hold_in_out(tin, dur, a=0.25, b=0.25):
    """Envelope that eases in over a s and out over the last b s."""
    return _s(tin / a) * _s((dur - tin) / b)


def channels(name, u, tin, dur, params=None):
    p = params or {}
    k = float(p.get("intensity", 1.0))
    c = {"dy": 0.0, "rot": 0.0, "sx": 1.0, "sy": 1.0, "shake": 0.0,
         "bones": {}, "hint": None, "cycle": None, "travel": False,
         "eyes": None}
    env = _hold_in_out(tin, dur)
    B = c["bones"]
    w = 2 * math.pi

    if name == "idle":
        pass
    elif name in ("talk", "talk_excited"):
        f = 2.2 if name == "talk" else 3.2
        a = 2.5 if name == "talk" else 5.0
        B["head"] = a * k * env * math.sin(w * f * tin)
        c["rot"] = 0.8 * k * env * math.sin(w * f * 0.5 * tin)
        if name == "talk_excited":
            c["dy"] = -0.008 * k * env * abs(math.sin(w * 1.6 * tin))
            c["hint"] = "happy"
    elif name in ("walk", "run", "sneak"):
        c["travel"] = True
        f = {"walk": 1.8, "run": 3.0, "sneak": 1.1}[name]   # steps/s
        ph = w * f * tin / 2
        bob = abs(math.sin(ph))
        c["dy"] = -{"walk": 0.012, "run": 0.035, "sneak": 0.006}[name] \
            * k * bob * env
        lean = {"walk": 2.0, "run": 6.0, "sneak": 4.0}[name]
        c["rot"] = lean * k * env * float(p.get("dir", 1))
        c["sy"] = 1 - (0.03 if name == "sneak" else 0.012) * env \
            + 0.01 * k * env * math.cos(2 * ph)
        swing = {"walk": 10, "run": 16, "sneak": 6}[name] * k * env
        B["legL"] = swing * math.sin(ph)
        B["legR"] = -swing * math.sin(ph)
        B["armL"] = -3 * env * math.sin(ph)
        B["armR"] = 3 * env * math.sin(ph)
        B["head"] = 1.5 * env * math.sin(2 * ph + 0.6)
        B["tail1"] = 6 * env * math.sin(2 * ph)
        B["tail3"] = 10 * env * math.sin(2 * ph - 1.2)
        c["cycle"] = "run" if name == "run" else "walk"
        if name == "sneak":
            c["sx"] = 1.02
    elif name in ("jump", "hop"):
        # anticipation crouch -> launch stretch -> air -> land squash
        big = name == "jump"
        n = 1 if big else max(1, int(dur / 0.9))
        seg = dur / n
        t = tin % seg
        ant, air = (0.22, 0.50) if big else (0.12, 0.34)
        h = (0.22 if big else 0.08) * k
        if t < ant:
            q = _s(t / ant)
            c["sy"], c["sx"] = 1 - 0.12 * q, 1 + 0.08 * q
        elif t < ant + air:
            q = (t - ant) / air
            c["dy"] = -h * 4 * q * (1 - q)
            st = max(0.0, 1 - q * 2.2)
            c["sy"], c["sx"] = 1 + 0.10 * st, 1 - 0.06 * st
            B["earL"], B["earR"] = -12 * st, 12 * st
            B["tail3"] = -15 * math.sin(math.pi * q)
        else:
            s = _settle(t - ant - air, 1.0)
            c["sy"], c["sx"] = 1 - 0.10 * s, 1 + 0.07 * s
        c["impact"] = ant + air
        if big:
            c["hint"] = "happy"
    elif name == "crouch":
        q = _s(tin / 0.35) * _s((dur - tin) / 0.4)
        c["sy"], c["sx"] = 1 - 0.13 * q * k, 1 + 0.06 * q * k
        c["dy"] = 0.0
        B["head"] = 3 * q
    elif name == "sit":
        q = _s(tin / 0.45) * _s((dur - tin) / 0.45)
        c["sy"], c["sx"] = 1 - 0.10 * q, 1 + 0.05 * q
    elif name == "fall":
        d = float(p.get("dir", 1))
        down = float(p.get("duration", min(dur, 2.6)))
        if tin < 0.12:           # stumble
            c["rot"] = -6 * d * _s(tin / 0.12)
        elif tin < 0.45:         # topple
            q = (tin - 0.12) / 0.33
            c["rot"] = d * (-6 + 84 * q * q)
        elif tin < down:         # on the ground, bounce once
            c["rot"] = d * (78 + _settle(tin - 0.45, 6, 2.0, 5.0))
            c["sy"] = 1 - 0.06 * _settle(tin - 0.45, 1.0, 2.0, 5.0)
            c["eyes"] = "closed" if tin > 0.8 else None
        else:                    # get up
            q = _s((tin - down) / max(0.2, dur - down))
            c["rot"] = d * 78 * (1 - q)
        c["impact"] = 0.45
        c["hint"] = "shocked"
    elif name == "sleep":
        c["eyes"] = "closed"
        breath = math.sin(w * tin / 2.8)
        c["sy"] = 1 + 0.018 * breath
        c["sx"] = 1 - 0.008 * breath
        B["head"] = 7 * env
        c["rot"] = 2.5 * env
    elif name == "bow":
        q = _bump(u, 0.1, 0.9)
        c["sy"] = 1 - 0.08 * q
        B["head"] = 9 * q
        c["rot"] = 3 * q
    elif name == "nod":
        n = math.sin(w * 2.2 * tin)
        c["sy"] = 1 - 0.015 * env * max(0.0, n)
        B["head"] = 4 * env * n
    elif name == "shake_head":
        B["head"] = 7 * env * math.sin(w * 2.8 * tin)
        c["shake"] = 0.004 * env * math.sin(w * 2.8 * tin)
    elif name == "shrug":
        q = _bump(u, 0.1, 0.8)
        c["sy"], c["sx"] = 1 + 0.04 * q, 1 - 0.02 * q
        B["head"] = -6 * q
        c["hint"] = "confused"
    elif name == "think":
        q = _s(tin / 0.4) * _s((dur - tin) / 0.4)
        B["head"] = 8 * q + 1.2 * math.sin(w * 0.6 * tin)
        c["rot"] = -1.5 * q
        c["hint"] = "confused"
    elif name == "point":
        q = _s(tin / 0.3) * _s((dur - tin) / 0.35)
        c["rot"] = 3 * q * float(p.get("dir", 1))
        B["armR"] = 5 * q
        B["foreR"] = 6 * q
        B["arm"] = 10 * q
        B["head"] = 3 * q
    elif name == "wave":
        q = _s(tin / 0.25) * _s((dur - tin) / 0.3)
        sw = math.sin(w * 2.1 * tin)
        B["arm"] = 13 * q * sw
        B["paw"] = 10 * q * math.sin(w * 2.1 * (tin - 0.08))
        B["armR"] = 4 * q * sw
        B["foreR"] = 6 * q * math.sin(w * 2.1 * (tin - 0.08))
        B["head"] = 2 * q * math.sin(w * 1.05 * tin)
        c["hint"] = "happy"
    elif name == "clap":
        n = abs(math.sin(w * 2.4 * tin))
        c["dy"] = -0.006 * env * n
        c["sy"] = 1 + 0.015 * env * n
        B["armL"] = 4 * env * n
        B["armR"] = -4 * env * n
        c["hint"] = "happy"
    elif name == "dance":
        c["rot"] = 6 * env * math.sin(w * 1.8 * tin)
        c["dy"] = -0.02 * env * abs(math.sin(w * 1.8 * tin))
        c["sy"] = 1 + 0.03 * env * math.sin(w * 3.6 * tin)
        B["head"] = -4 * env * math.sin(w * 1.8 * tin + 0.5)
        B["tail3"] = 14 * env * math.sin(w * 1.8 * tin)
        c["hint"] = "happy"
    elif name == "laugh":
        n = math.sin(w * 6.0 * tin)
        c["sy"] = 1 + 0.025 * env * n
        c["sx"] = 1 - 0.012 * env * n
        c["rot"] = 3 * env * math.sin(w * 0.8 * tin)
        B["head"] = -4 * env
        c["hint"] = "laughing"
    elif name == "sad":
        q = _s(tin / 0.6)
        c["sy"] = 1 - 0.04 * q
        B["head"] = 7 * q
        c["rot"] = 1.5 * q
        B["earL"], B["earR"] = 10 * q, -10 * q
    elif name == "angry":
        c["shake"] = 0.006 * env * math.sin(w * 9 * tin)
        c["sy"] = 1 + 0.02 * env
        B["fore"] = 10 * env * math.sin(w * 3 * tin)
        c["hint"] = "angry"
    elif name in ("scared", "startle"):
        if name == "startle":
            q = _bump(tin, 0.0, 0.45)
            c["dy"] = -0.05 * q
            c["sy"], c["sx"] = 1 + 0.08 * q, 1 - 0.05 * q
            B["earL"], B["earR"] = -15 * q, 15 * q
            c["impact"] = 0.45
        c["shake"] = 0.005 * env * math.sin(w * 11 * tin)
        c["sy"] *= 1 - 0.03 * env
        c["hint"] = "shocked"
    elif name == "spin":
        # 2D spin: horizontal squash through zero, mirror at half turn
        q = _s(tin / max(0.3, min(dur, 1.2)))
        c["sx"] = math.cos(math.pi * 2 * q) * float(p.get("dir", 1))
        c["dy"] = -0.02 * math.sin(math.pi * q)
    elif name == "eat":
        n = max(0.0, math.sin(w * 2.6 * tin))
        B["head"] = 4 * env * n
        c["sy"] = 1 - 0.01 * env * n
    elif name in ("kick", "throw"):
        # wind-up back, release forward, follow through
        d = float(p.get("dir", 1))
        if tin < 0.30:
            q = _s(tin / 0.30)
            c["rot"] = -6 * d * q
            c["sy"] = 1 - 0.05 * q
        elif tin < 0.55:
            q = _s((tin - 0.30) / 0.25)
            c["rot"] = d * (-6 + 14 * q)
            c["sy"] = 1 - 0.05 + 0.09 * q
        else:
            c["rot"] = d * (8 - 8 * _s((tin - 0.55) / 0.6)) \
                + _settle(tin - 0.55, 2 * d)
        B["upper"] = 12 * _bump(tin, 0.2, 0.9)
        B["armR"] = 4 * _bump(tin, 0.2, 0.9)
        c["impact"] = 0.45
    else:
        raise KeyError(f"unknown motion {name!r}")
    return c
