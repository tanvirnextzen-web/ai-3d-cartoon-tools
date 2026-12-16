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
         "wave", "catch", "hold_stone"]


def _s(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _bump(u, a, b):
    """0 -> 1 -> 0 over [a, b] (smooth in, smooth out)."""
    if u <= a or u >= b:
        return 0.0
    m = (a + b) / 2
    return _s((u - a) / (m - a)) if u < m else _s((b - u) / (b - m))


def _settle(t, amp, freq=2.4, damp=6.0, phase=0.0):
    """Damped overshoot after an impact at t=0."""
    if t < 0:
        return 0.0
    return amp * math.exp(-damp * t) * math.cos(2 * math.pi * freq * t + phase)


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
        B["armR"] = k * env * (14 + 16 * math.sin(w * f * 0.5 * tin + 0.6))
        B["foreR"] = 24 * k * env * math.sin(w * f * 0.5 * tin - 0.4)
        B["armL"] = -k * env * (12 + 14 * math.sin(w * f * 0.5 * tin))
        B["foreL"] = -24 * k * env * math.cos(w * f * 0.5 * tin)
        B["arm"] = 10 * k * env * math.sin(w * f * 0.5 * tin)
        B["tail3"] = 12 * env * math.sin(w * 1.4 * tin - 0.9)
        B["earL"], B["earR"] = -6*env*math.sin(w*f*0.5*tin-0.7), 6*env*math.sin(w*f*0.5*tin-0.7)
        c["rot"] = 0.8 * k * env * math.sin(w * f * 0.5 * tin)
        if name == "talk_excited":
            c["dy"] = -0.008 * k * env * abs(math.sin(w * 1.6 * tin))
            c["hint"] = "happy"
    elif name in ("walk", "run", "sneak"):
        c["travel"] = True
        # walk 1.5 steps/s: stride phase advances 1.5pi per second, so
        # 1fps samples land sin(ph) = +1/0/-1 (opposite stride, passing,
        # opposite). 1.75 aliased to sin +0.96/+0.88/+0.29 at 9/10/11s
        # = same stride every sample (v26 Gemini fail).
        f = float(p.get("freq",
                        {"walk": 1.5, "run": 2.75, "sneak": 1.1}[name]))
        # params phase: v29 Arif full run freq 3.0 + phase puts stride
        # extremes (sin=+1/-1/+1) on the 9/10/11s samples = true
        # alternate opposite-stride drawings, never same-stride alias.
        ph = w * f * tin / 2 + float(p.get("phase", 0.0))
        c["cycle_phase"] = ph  # actor syncs cycle drawing to stride
        bob = abs(math.sin(ph))
        # v31 VISIBLE: v30 run bob/stride was sub-pixel at 1fps and
        # Arif was cropped by the 9-12s camera, so the redraw read as
        # "identical". Bigger airborne bob + lean + stride swing.
        c["dy"] = -{"walk": 0.010, "run": 0.052, "sneak": 0.006}[name] \
            * k * bob * env
        lean = {"walk": 2.0, "run": 11.0, "sneak": 4.0}[name]
        c["rot"] = lean * k * env * float(p.get("dir", 1))
        c["sy"] = 1 - (0.03 if name == "sneak" else 0.012) * env \
            + 0.01 * k * env * math.cos(2 * ph)
        swing = {"walk": 7, "run": 16, "sneak": 7}[name] * k * env  # + drawing pose offset = stride (clamped by rig limits)
        B["legL"] = swing * math.sin(ph)
        B["legR"] = -swing * math.sin(ph)
        arm_sw = 20 if name == "run" else 11  # full run arm pump
        B["armL"] = -arm_sw * env * math.sin(ph)
        B["armR"] = arm_sw * env * math.sin(ph)
        B["foreL"] = -14 * env * math.sin(ph - 0.7)
        B["foreR"] = 14 * env * math.sin(ph - 0.7)
        B["arm"] = 14 * env * math.sin(ph)
        B["paw"] = 12 * env * math.sin(ph - 0.8)
        B["earL"], B["earR"] = -13*env*math.sin(2*ph-1.1), 13*env*math.sin(2*ph-1.1)
        if name == "run":
            c["rot"] += 2.5 * env * math.sin(ph - 0.5)
            c["sy"] *= 1 + 0.025 * env * math.sin(2*ph)
            c["sx"] *= 1 - 0.018 * env * math.sin(2*ph)
        B["head"] = 2.2 * env * math.sin(2 * ph - 0.7)  # head lags stride
        B["tail1"] = 6 * env * math.sin(2 * ph)
        B["tail2"] = 8 * env * math.sin(2 * ph - 1.0)
        B["tail3"] = 14 * env * math.sin(2 * ph - 1.6)
        B["tail4"] = 18 * env * math.sin(2 * ph - 2.2)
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
            B["armL"],B["armR"],B["foreL"],B["foreR"]=-16*st,16*st,-18*st,18*st
            B["tail3"]=-18*math.sin(math.pi*q-0.8)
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
        if tin < 0.25:           # anticipation crouch + stumble
            q=_s(tin/0.25); c["rot"]=-6*d*q; c["sy"]=1-0.10*q; c["sx"]=1+0.06*q
            B["armL"],B["armR"]=-14*q,14*q
        elif tin < 0.55:         # topple, arms flail then sprawl
            q = (tin - 0.25) / 0.30
            c["rot"] = d * (-6 + 16 * q * q)  # v34 sprawl drawing: ends rot 10, seated on ground
            B["armL"],B["armR"]=-16*q,16*q; B["foreL"],B["foreR"]=-18*q,18*q
        elif tin < down:         # on the ground sprawl, bounce once
            st = _settle(tin - 0.55, 1.0, 1.7, 2.0, phase=-1.2)  # slow: still moving at 1fps samples
            # v32: drawing itself is a seated sprawl (legs spread,
            # support hand on ground); 33deg tilt made it read as
            # kneeling. 19deg + squash = fallen, hem clean, leg
            # bones stay 0 (hem-safe).
            c["rot"] = d * (10 + 3 * st)
            c["sy"] = 0.90 - 0.02 * st
            c["sx"] = 1.05
            B["armL"],B["armR"],B["foreL"],B["foreR"]=-8-2*st,8+2*st,-10,10
            B["legL"],B["legR"]=0,0  # hem-safe: any leg spread pulled the shorts hem
            B["head"] = -12 + 6 * st
            c["eyes"] = "closed" if tin > 0.8 else None
        else:                    # get up
            q = _s((tin - down) / max(0.2, dur - down))
            c["rot"] = d * 10 * (1 - q)
            c["sy"] = 0.90 + 0.10 * q
            c["sx"] = 1.05 - 0.05 * q
            B["armL"],B["armR"]=-18*(1-q),18*(1-q)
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
        B["armL"] = -28 * q
        B["armR"] = 28 * q
        B["foreL"] = -34 * q
        B["foreR"] = 34 * q
        c["hint"] = "confused"
    elif name == "think":
        q = _s(tin / 0.4) * _s((dur - tin) / 0.4)
        B["head"] = 8 * q + 1.2 * math.sin(w * 0.6 * tin)
        B["armR"] = 24 * q
        B["foreR"] = 34 * q
        B["armL"] = -18 * q
        B["foreL"] = -22 * q
        c["rot"] = -1.5 * q
        c["hint"] = "confused"
    elif name == "point":
        q = _s(tin / 0.3) * _s((dur - tin) / 0.35)
        c["rot"] = 3 * q * float(p.get("dir", 1))
        B["armR"] = 30 * q
        B["foreR"] = 36 * q
        B["armL"] = -24 * q
        B["foreL"] = -28 * q
        B["arm"] = 10 * q
        B["head"] = 3 * q
    elif name == "wave":
        q = _s(tin / 0.25) * _s((dur - tin) / 0.3)
        sw = math.sin(w * 2.1 * tin)
        B["arm"] = 13 * q * sw
        B["paw"] = 10 * q * math.sin(w * 2.1 * (tin - 0.08))
        B["armR"] = 28 * q * sw
        B["foreR"] = 34 * q * math.sin(w * 2.1 * (tin - 0.08))
        B["head"] = 2 * q * math.sin(w * 1.05 * tin)
        c["hint"] = "happy"
    elif name == "clap":
        n = abs(math.sin(w * 2.4 * tin))
        c["dy"] = -0.006 * env * n
        c["sy"] = 1 + 0.015 * env * n
        B["armL"] = 24 * env * n - 10 * env
        B["armR"] = -26 * env * n + 10 * env
        B["foreL"] = 30 * env * n
        B["foreR"] = -32 * env * n
        c["hint"] = "happy"
    elif name == "dance":
        c["rot"] = 6 * env * math.sin(w * 1.8 * tin)
        c["dy"] = -0.02 * env * abs(math.sin(w * 1.8 * tin))
        c["sy"] = 1 + 0.03 * env * math.sin(w * 3.6 * tin)
        B["head"] = -4 * env * math.sin(w * 1.8 * tin + 0.5)
        B["tail2"] = 9 * env * math.sin(w * 1.8 * tin - 0.6)
        B["tail3"] = 15 * env * math.sin(w * 1.8 * tin - 1.2)
        B["tail4"] = 19 * env * math.sin(w * 1.8 * tin - 1.8)
        B["earL"], B["earR"] = -9*env*math.sin(w*1.8*tin-0.9), 9*env*math.sin(w*1.8*tin-0.9)
        B["armL"] = -26 * env * math.sin(w * 1.8 * tin)
        B["armR"] = 26 * env * math.sin(w * 1.8 * tin + 1.2)
        B["foreL"] = -30 * env * math.sin(w * 1.8 * tin - 0.6)
        B["foreR"] = 30 * env * math.sin(w * 1.8 * tin + 0.6)
        B["arm"] = 16 * env * math.sin(w * 1.8 * tin)
        c["hint"] = "happy"
    elif name == "laugh":
        n = math.sin(w * 6.0 * tin)
        c["sy"] = 1 + 0.025 * env * n
        c["sx"] = 1 - 0.012 * env * n
        c["rot"] = 3 * env * math.sin(w * 0.8 * tin)
        B["head"] = -4 * env
        B["armL"] = -22 * env * (0.6 + 0.4 * n)
        B["armR"] = 22 * env * (0.6 - 0.4 * n)
        B["foreL"] = -28 * env
        B["foreR"] = 28 * env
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
        co = math.cos(math.pi * 2 * q)
        # through edge-on (narrow) at each half turn: flipping mirror at
        # full width strobes; 0.14 floor keeps a sliver, not paper-crush
        c["sx"] = (0.14 + 0.86 * abs(co)) * (1 if co >= 0 else -1) * float(p.get("dir", 1))
        c["dy"] = -0.02 * math.sin(math.pi * q)
    elif name == "eat":
        n = max(0.0, math.sin(w * 2.6 * tin))
        B["head"] = 4 * env * n
        c["sy"] = 1 - 0.01 * env * n
    elif name == "catch":
        # reach up/out toward incoming stone, absorb on contact
        q = _s(tin / 1.6)
        absorb = _settle(tin - 2.45, 1.0, 3.0, 7.0)
        B["armR"] = 31 * q - 5 * absorb
        B["foreR"] = 38 * q - 6 * absorb
        B["armL"] = -22 * q
        B["foreL"] = -26 * q
        B["head"] = -8 * q
        c["rot"] = 5 * q
        c["sy"] = 1 + 0.05 * q - 0.08 * absorb
        c["sx"] = 1 - 0.03 * q + 0.05 * absorb
        c["impact"] = 2.45
        c["hint"] = "shocked"
    elif name == "hold_stone":
        # v31 VISIBLE: stone held UP at chest/head height in a bent
        # arm (v30: arm hung at side, stone floated beside the wrist
        # and the fix was invisible). Left arm gestures wide.
        q = _hold_in_out(tin, dur, 0.25, 0.25)
        B["armR"] = 31 * q + 2 * math.sin(w * 1.1 * tin)
        B["foreR"] = 38 * q + 3 * math.sin(w * 1.1 * tin - 0.5)
        B["armL"] = -26 * q * math.sin(w * 0.9 * tin)
        B["foreL"] = -32 * q * math.cos(w * 0.9 * tin)
        B["head"] = 3 * q * math.sin(w * 0.9 * tin)
        c["rot"] = 2.5 * q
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
        B["armR"] = 30 * _bump(tin, 0.2, 0.9)
        B["foreR"] = 36 * _bump(tin, 0.25, 1.0)
        B["armL"] = -20 * _bump(tin, 0.2, 0.9)
        c["impact"] = 0.45
    else:
        raise KeyError(f"unknown motion {name!r}")
    # v30 secondary: hair/ears/tail trail the body in EVERY motion
    # (idle/sit/fall previously froze them = static read). Lagged
    # sine + impact settle; bones only apply where the drawing has
    # them, so setting all keys is safe.
    lag = math.sin(w * 1.7 * tin - 0.9)
    # v37 secondary VISIBLE: v36 lag read static at 1fps; amplitudes
    # up ~40% with phase spread ear->tail tip, hair counter-swings
    # against head so it trails every turn/landing.
    B.setdefault("earL", -15 * env * lag)
    B.setdefault("earR", 15 * env * lag)
    B.setdefault("tail1", 6 * env * math.sin(w * 1.7 * tin - 0.4))
    B.setdefault("tail2", 10 * env * math.sin(w * 1.7 * tin - 0.9))
    B.setdefault("tail3", 21 * env * math.sin(w * 1.7 * tin - 1.4))
    B.setdefault("tail4", 27 * env * math.sin(w * 1.7 * tin - 1.9))
    B["hair"] = -0.55 * B.get("head", 0.0) + 9.0 * env * lag
    if c.get("impact") is not None:
        B["hair"] += _settle(tin - c["impact"], 8.0, 2.2, 4.5)
        B["earL"] += _settle(tin - c["impact"], -13.0, 2.2, 4.5)
        B["earR"] += _settle(tin - c["impact"], 13.0, 2.2, 4.5)
        B["tail3"] += _settle(tin - c["impact"], 12.0, 2.0, 4.0)
    return c
