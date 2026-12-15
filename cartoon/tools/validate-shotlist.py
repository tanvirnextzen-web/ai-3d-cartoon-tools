#!/usr/bin/env python3
"""Validate a shot-list.json against the engine schema (ROADMAP 4.2).

Schema sources: engine/src/types.ts + episodes/yt02-hater-panch/v3/
SHOT-LIST-SCHEMA.md. Catches missing assets / wrong enums / broken
timing BEFORE render.

  python3 validate-shotlist.py <shot-list.json> [--audio-dir DIR]
                               [--assets DIR] [--strict] [--json]

Exit 0 = pass (warnings allowed unless --strict), 1 = errors, 2 = usage/IO.
Errors: missing/wrong-typed required fields, non-monotonic or overlapping
starts, totalDur inconsistent with shot durations, unknown camera preset,
missing bg/sprite/prop/sfx/dialogue files.
Warnings: unknown anim/emotion/fx, off-stage coordinates, zoom out of
range, dialogue longer than its shot is an error, gaps between shots,
fps != 24, unknown speaker.
"""
import os
# Telemetry opt-out (Tanvir 2026-12-13)
for _k, _v in {
    "ORT_DISABLE_TELEMETRY": "1", "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "POWERSHELL_TELEMETRY_OPTOUT": "1",
    "POWERSHELL_UPDATECHECK": "Off", "AZURE_CORE_COLLECT_TELEMETRY": "0",
    "VSCODE_TELEMETRY_DISABLED": "1", "DO_NOT_TRACK": "1",
    "REMOTION_TELEMETRY_DISABLED": "1", "HYPERFRAMES_TELEMETRY_DISABLED": "1",
}.items():
    os.environ.setdefault(_k, _v)

import argparse
import json
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
DEFAULT_ASSETS = TOOLS_DIR.parent / "assets-library"

CAMERA_PRESETS = {"wide", "medium", "closeup", "pan", "shake"}
ANIMS = {"idle", "talk", "walk", "run", "sneak", "jump", "hop", "shake",
         "kabil", "laugh", "fall", "crouch", "wave", "fist", "facepalm"}
EMOTIONS = {"idle", "happy", "angry", "shocked", "confused", "laughing",
            "excited", "confident", "teasing", "planning", "frustrated",
            "disappointed", "dizzy", "crying", "sad", "scared", "blink"}
FX_BASES = {"dust", "speed", "stars", "sparkle", "steam", "birds",
            "question", "flower", "mud", "mudface", "tears", "paw", "thought"}
SPEAKERS = {"arif", "puchu", "rasel", "karim", "karim-chacha", "ma",
            "mitu", "mini", "bhulu", "rahim-dadu", "both"}
MOUTH_SHAPES = set("ABCDEFGHX")
TOL = 0.06  # seconds; ~1.5 frames at 24fps


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def asset_exists(assets, rel):
    return (assets / rel).exists()


def clip_exists(assets, rel):
    """Synfig/video clips live in engine/public (staticFile root) or
    assets-library; accept either."""
    return asset_exists(assets, rel) or \
        (Path(assets).parent / "engine" / "public" / rel).exists()


def check_synfig(rep, where, sf, assets):
    """Acting-compiler Synfig layer (engine/src/types.ts SynfigLayerSpec)."""
    import sys as _sys
    _sys.path.insert(0, str(TOOLS_DIR))
    from acting import validate_synfig
    validate_synfig(rep, where, sf)
    if not isinstance(sf, dict):
        return
    seq = sf.get("sequence") or {}
    pattern = seq.get("pattern")
    if isinstance(pattern, str) and ("{frame}" in pattern or "%" in pattern):
        import re as _re
        def fmt(n):
            if "{frame}" in pattern:
                return pattern.replace("{frame}", f"{n:04d}")
            return _re.sub(r"%0(\d+)d|%d",
                           lambda m: f"{n:0{int(m.group(1))}d}"
                           if m.group(1) else str(n), pattern)
        first = int(seq.get("startFrame") or 1)
        if not clip_exists(assets, fmt(first)):
            rep.err(f"{where}: synfig sequence first frame {fmt(first)} "
                    f"missing (engine/public or assets-library)")
        frames = seq.get("frames")
        if is_num(frames) and frames > 1 and \
                not clip_exists(assets, fmt(first + int(frames) - 1)):
            rep.err(f"{where}: synfig sequence last frame "
                    f"{fmt(first + int(frames) - 1)} missing")
    clip = sf.get("videoClip") or {}
    if isinstance(clip.get("src"), str) and \
            not clip_exists(assets, clip["src"]):
        rep.err(f"{where}: synfig videoClip {clip['src']} missing "
                f"(engine/public or assets-library)")


_ANCHORS = None
def load_anchors(assets):
    global _ANCHORS
    if _ANCHORS is None:
        f = Path(assets) / "characters" / "anchors.json"
        try:
            _ANCHORS = json.loads(f.read_text(encoding="utf-8")).get("poses", {})
        except Exception:
            _ANCHORS = {}
    return _ANCHORS

def char_of(img):
    import re
    return re.sub(r"-(front|left|right|back|move(-\d)?)$", "", img or "")

def check_actor(rep, a, where, width, height, assets):
    if not isinstance(a, dict):
        rep.err(f"{where}: actor is not an object")
        return
    for f in ("img", "x", "y", "h"):
        if f not in a:
            rep.err(f"{where}: actor missing required field '{f}'")
    img = a.get("img")
    if isinstance(img, str):
        rel = img if "/" in img else f"characters/{img}"
        if not rel.endswith(".png"):
            rel += ".png"
        if not asset_exists(assets, rel):
            rep.err(f"{where}: sprite {rel} not in assets-library")
    elif img is not None:
        rep.err(f"{where}: actor img must be a string")
    for f in ("x", "y", "h"):
        if f in a and not is_num(a[f]):
            rep.err(f"{where}: actor {f} must be a number")
    if is_num(a.get("h")) and a["h"] <= 0:
        rep.err(f"{where}: actor h must be > 0")
    if is_num(a.get("x")) and not (-250 <= a["x"] <= width + 250):
        rep.warn(f"{where}: actor x={a['x']} far off-stage (width {width})")
    if is_num(a.get("y")) and not (0 <= a["y"] <= height + 100):
        rep.warn(f"{where}: actor y={a['y']} off-stage (height {height})")
    anim = a.get("anim", "idle")
    if not isinstance(anim, str):
        rep.err(f"{where}: actor anim must be a string")
    else:
        base, _, param = anim.partition(":")
        if base not in ANIMS:
            rep.warn(f"{where}: unknown anim '{anim}'")
        if base in ("walk", "run", "sneak", "jump"):
            try:
                float(param)
            except ValueError:
                rep.warn(f"{where}: anim '{anim}' needs numeric target x")
    emo = a.get("emotion")
    if emo is not None and emo not in EMOTIONS:
        rep.warn(f"{where}: unknown emotion '{emo}'")
    if "flip" in a and a["flip"] not in (0, 1, True, False):
        rep.warn(f"{where}: flip should be 0/1/bool, got {a['flip']!r}")
    if "speaking" in a and not isinstance(a["speaking"], bool):
        rep.warn(f"{where}: speaking should be bool")
    if a.get("expressionImg") and not asset_exists(assets, a["expressionImg"]):
        rep.err(f"{where}: expressionImg {a['expressionImg']} missing")
    for emo_key, path in (a.get("expressionImgs") or {}).items():
        if not asset_exists(assets, path):
            rep.err(f"{where}: expressionImgs[{emo_key}] {path} missing")
    for shape, path in (a.get("mouthImgs") or {}).items():
        if shape not in MOUTH_SHAPES:
            rep.warn(f"{where}: mouthImgs key '{shape}' not a mouth shape")
        if not asset_exists(assets, path):
            rep.err(f"{where}: mouthImgs[{shape}] {path} missing")
    if a.get("phoneme") and a["phoneme"] not in MOUTH_SHAPES:
        rep.warn(f"{where}: phoneme '{a['phoneme']}' not in A-H/X")
    # Blueprint: safe margin 10%-90% + per-pose anchors + mouthless/walkFrames
    if is_num(a.get("x")) and is_num(width) and not (width*0.1 <= a["x"] <= width*0.9):
        rep.warn(f"{where}: actor x={a['x']} outside safe margin 10%-90% of {width}")
    anchors = load_anchors(assets)
    pose = a.get("pose") or (f"{char_of(img)}-{a['emotion']}" if a.get("emotion") and isinstance(img,str) else img)
    if a.get("speaking") and pose and anchors and pose not in anchors and not a.get("mouthAnchor"):
        rep.warn(f"{where}: speaking pose '{pose}' has no anchors.json entry (mouth may drift)")
    if a.get("mouthless"):
        rel = f"mouthless/{pose}.png"
        if not asset_exists(assets, rel):
            rep.err(f"{where}: mouthless base {rel} missing (run tools/make-mouthless.py)")
    for wf in a.get("walkFrames") or []:
        if not asset_exists(assets, wf):
            rep.err(f"{where}: walkFrame {wf} missing")
    if a.get("mouthAnchor") is not None:
        ma = a["mouthAnchor"]
        if not isinstance(ma, dict) or not all(is_num(ma.get(k)) for k in ("mouthX","mouthY")):
            rep.err(f"{where}: mouthAnchor needs numeric mouthX/mouthY")


def validate(data, assets, audio_dir):
    rep = Report()
    if not isinstance(data, dict):
        rep.err("top level is not a JSON object")
        return rep
    fps = data.get("fps", 24)
    width = data.get("width", 1280)
    height = data.get("height", 720)
    for name, val in (("fps", fps), ("width", width), ("height", height)):
        if not is_num(val) or val <= 0:
            rep.err(f"{name} must be a positive number, got {val!r}")
    if is_num(fps) and fps != 24:
        rep.warn(f"fps={fps}; engine standard is 24")
    total = data.get("totalDur")
    if not is_num(total) or total <= 0:
        rep.err(f"totalDur must be a positive number, got {total!r}")
        total = None
    shots = data.get("shots")
    if not isinstance(shots, list) or not shots:
        rep.err("shots must be a non-empty array")
        return rep

    prev_end = None
    dur_sum = 0.0
    for i, s in enumerate(shots):
        where = f"shot[{i}]"
        if not isinstance(s, dict):
            rep.err(f"{where}: not an object")
            continue
        for f in ("start", "dur", "bg", "camera", "actors", "props",
                  "fx", "dialogue"):
            if f not in s:
                rep.err(f"{where}: missing required field '{f}'")
        start, dur = s.get("start"), s.get("dur")
        if not is_num(start) or start < 0:
            rep.err(f"{where}: start must be a number >= 0, got {start!r}")
            start = None
        if not is_num(dur) or dur <= 0:
            rep.err(f"{where}: dur must be a number > 0, got {dur!r}")
            dur = None
        if start is not None and dur is not None:
            dur_sum += dur
            if prev_end is not None:
                if start < prev_end - TOL:
                    rep.err(f"{where}: start {start} overlaps previous shot "
                            f"ending {prev_end:.3f} (non-monotonic timeline)")
                elif start > prev_end + TOL:
                    rep.warn(f"{where}: gap {start - prev_end:.3f}s after "
                             f"previous shot")
            elif start > TOL:
                rep.warn(f"{where}: first shot starts at {start}, not 0")
            prev_end = start + dur

        bg = s.get("bg")
        if isinstance(bg, str):
            rel = bg if "/" in bg else f"backgrounds/{bg}"
            if not rel.endswith(".png"):
                rel += ".png"
            if not asset_exists(assets, rel):
                rep.err(f"{where}: background {rel} not in assets-library")
        elif bg is not None:
            rep.err(f"{where}: bg must be a string")

        cam = s.get("camera")
        if cam is not None:
            if not isinstance(cam, dict):
                rep.err(f"{where}: camera must be an object")
            else:
                preset = cam.get("preset")
                if preset is not None and preset not in CAMERA_PRESETS:
                    rep.err(f"{where}: unknown camera preset '{preset}' "
                            f"(wide|medium|closeup|pan|shake)")
                for f in ("zoomFrom", "zoomTo", "cx", "cy", "panFromX",
                          "panToX", "panFromY", "panToY", "shakeAmp"):
                    if f in cam and not is_num(cam[f]):
                        rep.err(f"{where}: camera.{f} must be a number")
                for f in ("zoomFrom", "zoomTo"):
                    if is_num(cam.get(f)) and not (0.4 <= cam[f] <= 3.0):
                        rep.warn(f"{where}: camera.{f}={cam[f]} outside 0.4-3.0")
                if is_num(cam.get("cx")) and not (-100 <= cam["cx"] <= width + 100):
                    rep.warn(f"{where}: camera cx={cam['cx']} off-stage")
                if is_num(cam.get("cy")) and not (-100 <= cam["cy"] <= height + 100):
                    rep.warn(f"{where}: camera cy={cam['cy']} off-stage")

        actors = s.get("actors")
        if actors is not None:
            if not isinstance(actors, list):
                rep.err(f"{where}: actors must be an array")
            else:
                if not actors:
                    rep.warn(f"{where}: no actors on stage")
                for j, a in enumerate(actors):
                    check_actor(rep, a, f"{where}.actors[{j}]",
                                width, height, assets)

        props = s.get("props")
        if props is not None:
            if not isinstance(props, list):
                rep.err(f"{where}: props must be an array")
            else:
                for j, p in enumerate(props):
                    pw = f"{where}.props[{j}]"
                    if not isinstance(p, dict):
                        rep.err(f"{pw}: not an object")
                        continue
                    for f in ("img", "x", "y", "h"):
                        if f not in p:
                            rep.err(f"{pw}: missing required field '{f}'")
                    img = p.get("img")
                    if isinstance(img, str):
                        rel = img if "/" in img else f"props/{img}"
                        if not rel.endswith(".png"):
                            rel += ".png"
                        if not asset_exists(assets, rel):
                            rep.err(f"{pw}: prop {rel} not in assets-library")
                    if p.get("layer") not in (None, "mid", "fg"):
                        rep.warn(f"{pw}: layer should be mid|fg, "
                                 f"got {p.get('layer')!r}")
                    ha = p.get("handAnchor")
                    if ha is not None:
                        n = len(s.get("actors") or [])
                        if not isinstance(ha, dict) or not isinstance(ha.get("actorIndex"), int) or not (0 <= ha["actorIndex"] < n):
                            rep.err(f"{pw}: handAnchor.actorIndex must index an actor (0..{n-1})")
                        elif not all(is_num(ha.get(k)) for k in ("handX", "handY")):
                            rep.err(f"{pw}: handAnchor needs numeric handX/handY")
                    if p.get("anim") not in (None, "idle", "float"):
                        rep.warn(f"{pw}: unknown prop anim {p.get('anim')!r}")

        fx = s.get("fx")
        if fx is not None:
            if not isinstance(fx, list):
                rep.err(f"{where}: fx must be an array")
            else:
                for f in fx:
                    if not isinstance(f, str):
                        rep.err(f"{where}: fx entries must be strings")
                    elif f.split(":")[0] not in FX_BASES:
                        rep.warn(f"{where}: unknown fx '{f}'")

        dlg = s.get("dialogue")
        if dlg is not None:
            if not isinstance(dlg, dict):
                rep.err(f"{where}: dialogue must be an object or null")
            else:
                if not isinstance(dlg.get("text"), str) or not dlg["text"].strip():
                    rep.warn(f"{where}: dialogue text empty/missing")
                files = dlg.get("files")
                if not isinstance(files, list) or not files:
                    rep.err(f"{where}: dialogue.files must be a non-empty array")
                elif audio_dir:
                    for f in files:
                        if not (Path(audio_dir) / f).exists():
                            rep.err(f"{where}: dialogue file {f} not in "
                                    f"--audio-dir {audio_dir}")
                ddur = dlg.get("dur")
                offset = dlg.get("startOffset") or 0
                if not is_num(offset) or offset < 0:
                    rep.err(f"{where}: dialogue.startOffset must be >= 0")
                    offset = 0
                if not is_num(ddur) or ddur <= 0:
                    rep.err(f"{where}: dialogue.dur must be > 0, got {ddur!r}")
                elif dur is not None and not dlg.get("continues") and ddur - offset > dur + TOL:
                    rep.err(f"{where}: dialogue dur {ddur} exceeds shot "
                            f"dur {dur}" + (f" (startOffset {offset})"
                                             if offset else ""))
                spk = dlg.get("speaker")
                if spk is not None and spk not in SPEAKERS:
                    rep.warn(f"{where}: unknown speaker '{spk}'")

        if s.get("synfig") is not None:
            check_synfig(rep, where, s["synfig"], assets)
        vc = s.get("videoClip")
        if vc is not None:
            if not isinstance(vc, dict) or not isinstance(vc.get("src"), str):
                rep.err(f"{where}: videoClip.src (string) required")
            elif not clip_exists(assets, vc["src"]):
                rep.err(f"{where}: videoClip {vc['src']} missing "
                        f"(engine/public or assets-library)")
            if isinstance(vc, dict) and "applyCamera" in vc and \
                    not isinstance(vc["applyCamera"], bool):
                rep.err(f"{where}: videoClip.applyCamera must be bool")
        if s.get("beatId") is not None and not isinstance(s["beatId"], str):
            rep.err(f"{where}: beatId must be a string")

        for j, e in enumerate(s.get("sfx") or []):
            ew = f"{where}.sfx[{j}]"
            if not isinstance(e, dict) or not isinstance(e.get("file"), str):
                rep.err(f"{ew}: sfx entry needs a file string")
                continue
            if not asset_exists(assets, f"sfx/{e['file']}"):
                rep.err(f"{ew}: sfx/{e['file']} not in assets-library")
            at = e.get("at", 0)
            if not is_num(at) or at < 0:
                rep.err(f"{ew}: at must be a number >= 0")
            elif dur is not None and at > dur:
                rep.warn(f"{ew}: at={at} is after shot ends (dur {dur})")
            vol = e.get("vol")
            if vol is not None and (not is_num(vol) or not (0 <= vol <= 2)):
                rep.warn(f"{ew}: vol {vol!r} outside 0-2")

    if total is not None:
        if abs(dur_sum - total) > max(TOL, 0.1):
            rep.err(f"totalDur {total} != sum of shot durations "
                    f"{dur_sum:.3f}")
        if prev_end is not None and abs(prev_end - total) > max(TOL, 0.1):
            rep.err(f"last shot ends {prev_end:.3f} but totalDur is {total}")
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("shotlist")
    ap.add_argument("--audio-dir", help="check dialogue files exist here")
    ap.add_argument("--assets", default=str(DEFAULT_ASSETS))
    ap.add_argument("--strict", action="store_true",
                    help="warnings also fail")
    ap.add_argument("--json", action="store_true", help="machine-readable report")
    args = ap.parse_args()

    try:
        data = json.loads(Path(args.shotlist).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: cannot read {args.shotlist}: {e}", file=sys.stderr)
        return 2
    rep = validate(data, Path(args.assets), args.audio_dir)
    ok = not rep.errors and not (args.strict and rep.warnings)
    shots = data.get("shots") if isinstance(data, dict) else None
    if args.json:
        print(json.dumps({
            "file": args.shotlist, "ok": ok,
            "shots": len(shots) if isinstance(shots, list) else 0,
            "totalDur": data.get("totalDur") if isinstance(data, dict) else None,
            "errors": rep.errors, "warnings": rep.warnings,
        }, ensure_ascii=False, indent=1))
    else:
        for e in rep.errors:
            print(f"ERROR: {e}")
        for w in rep.warnings:
            print(f"WARN: {w}")
        n = len(shots) if isinstance(shots, list) else 0
        print(f"{'PASS' if ok else 'FAIL'} {args.shotlist} shots={n} "
              f"errors={len(rep.errors)} warnings={len(rep.warnings)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
