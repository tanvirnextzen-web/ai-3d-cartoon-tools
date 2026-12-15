"""Parameterized motion library: motions.json + evaluator.

Each motion defines, per character, joint tracks (degrees, screen
clockwise positive) and root tracks (dx/dy as fractions of actor
height, dy negative = up; sx/sy squash factors).

Track forms in JSON:
  {"sine": [amp, cycles, phase_deg, offset]}
  {"keys": [[phase, value], ...], "scale": <value-ref>}   (smoothstep)
  {"const": value}
A value may be a number, "$param", or "-$param"; params come from the
motion's "params" defaults merged with caller overrides. The generic
"intensity" param scales every joint track and root dy; "duration"
overrides the motion length in seconds. Looping motions wrap phase;
one-shots clamp at the final key.
"""
import json
import math
from pathlib import Path

MOTIONS_PATH = Path(__file__).resolve().parent / "motions.json"
_cache = None


def load_motions():
    global _cache
    if _cache is None:
        _cache = json.loads(MOTIONS_PATH.read_text())["motions"]
    return _cache


def motion_names():
    return list(load_motions())


def get_motion(name):
    motions = load_motions()
    if name not in motions:
        raise KeyError(f"unknown motion {name!r}; have {sorted(motions)}")
    return motions[name]


def _resolve(value, params):
    if isinstance(value, str):
        sign = 1.0
        name = value
        if name.startswith("-"):
            sign, name = -1.0, name[1:]
        if not name.startswith("$"):
            raise ValueError(f"bad value ref {value!r}")
        return sign * float(params[name[1:]])
    return float(value)


def _smoothstep(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def eval_track(track, phase, params, loop):
    if "const" in track:
        return _resolve(track["const"], params)
    if "sine" in track:
        amp, cycles, phase_deg, offset = track["sine"]
        return (_resolve(offset, params)
                + _resolve(amp, params)
                * math.sin(2 * math.pi * _resolve(cycles, params) * phase
                           + math.radians(_resolve(phase_deg, params))))
    if "keys" in track:
        keys = sorted((float(p), _resolve(v, params)) for p, v in track["keys"])
        scale = _resolve(track["scale"], params) if "scale" in track else 1.0
        if phase <= keys[0][0]:
            return keys[0][1] * scale
        for (p0, v0), (p1, v1) in zip(keys, keys[1:]):
            if phase <= p1:
                u = 0.0 if p1 == p0 else (phase - p0) / (p1 - p0)
                return (v0 + (v1 - v0) * _smoothstep(u)) * scale
        if loop and keys[-1][0] < 1.0:
            # wrap segment back to the first key
            p0, v0 = keys[-1]
            p1, v1 = keys[0][0] + 1.0, keys[0][1]
            u = (phase - p0) / (p1 - p0)
            return (v0 + (v1 - v0) * _smoothstep(u)) * scale
        return keys[-1][1] * scale
    raise ValueError(f"bad track {track!r}")


def sample_motion(name, char, t, params=None):
    """Pose at time t (seconds from motion start).

    Returns {"angles": {part: deg}, "dx": float, "dy": float,
    "sx": float, "sy": float, "phase": float, "duration": float}.
    dx/dy are fractions of actor height.
    """
    motion = get_motion(name)
    if char not in motion["tracks"]:
        raise KeyError(f"motion {name!r} has no tracks for {char!r}")
    merged = dict(motion.get("params", {}))
    merged.setdefault("intensity", 1.0)
    if params:
        merged.update(params)
    duration = float(merged.get("duration", motion["duration"]))
    loop = bool(merged.get("loop", motion.get("loop", False)))
    phase = (t / duration) % 1.0 if loop else min(1.0, max(0.0, t / duration))
    intensity = float(merged["intensity"])
    tracks = motion["tracks"][char]
    angles = {joint: eval_track(track, phase, merged, loop) * intensity
              for joint, track in tracks.get("joints", {}).items()}
    root = tracks.get("root", {})
    pose = {"angles": angles, "phase": phase, "duration": duration,
            "dx": 0.0, "dy": 0.0, "sx": 1.0, "sy": 1.0}
    for key in ("dx", "dy", "sx", "sy"):
        if key in root:
            value = eval_track(root[key], phase, merged, loop)
            pose[key] = value * intensity if key == "dy" else value
    if loop and "dx" in root and t > 0:
        # looping dx track = per-cycle displacement (walk/run travel):
        # accumulate whole cycles so the actor keeps moving forward
        cycles = int(t // duration)
        if cycles:
            pose["dx"] += cycles * eval_track(root["dx"], 1.0, merged, loop)
    return pose


def blend_poses(a, b, u):
    """Crossfade two sampled poses (u=0 -> a, u=1 -> b)."""
    u = _smoothstep(u)
    joints = set(a["angles"]) | set(b["angles"])
    return {
        "angles": {j: a["angles"].get(j, 0.0) * (1 - u)
                   + b["angles"].get(j, 0.0) * u for j in joints},
        "dx": a["dx"] * (1 - u) + b["dx"] * u,
        "dy": a["dy"] * (1 - u) + b["dy"] * u,
        "sx": a["sx"] * (1 - u) + b["sx"] * u,
        "sy": a["sy"] * (1 - u) + b["sy"] * u,
        "phase": b["phase"], "duration": b["duration"],
    }
