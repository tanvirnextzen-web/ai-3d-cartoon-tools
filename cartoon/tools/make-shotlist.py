#!/usr/bin/env python3
"""Auto-director: script.json + per-line WAVs -> engine shot-list.json (ROADMAP 4.1).

Input script.json:
  {"title"?, "fps"?, "width"?, "height"?, "bg"?, "lines": [
     {"speaker", "text", "emotion"?, "bg"?, "actors"?, "camera"?, "props"?,
      "fx"?, "sfx"?, "hook"?, "actionDur"?, "punchline"?, "sceneStart"?,
      "files"? / "file"?}]}
A bare JSON list of lines is also accepted (lines.json style).

Audio resolution per line (first hit wins):
  1. line.files / line.file (explicit)
  2. <audio-dir>/manifest.json  (gen-audio output; list, {"lines":[...]},
     {"files":[...]} or {"001": "file.wav"} shapes)
  3. numbered: 001_<speaker>.wav, 001-<speaker>.wav, 001.wav, line-01.wav
  4. per-speaker counter: <speaker>-1.wav, <speaker>-2.wav, ... (yt02 v3 style)
Durations come from ffprobe; shot dur = dialogue dur + --pad (0.25s).
With no --audio-dir (or --allow-missing-audio) durations are estimated
from text length and a warning is printed.

Auto-director rules (explicit actors/camera/props/fx/sfx always win):
  - scene start (first line, sceneStart, or bg change): 1.5s wide
    establishing shot before the dialogue shot
  - dialogue: medium preset centred near the speaker
  - punchline / angry / shocked: closeup; angry/shocked add shakeAmp
  - emotion SFX/FX injection, only files verified in assets-library/sfx:
      shocked/scared -> gasp.wav + question:<x> fx
      angry          -> record-scratch.wav + steam:<x> fx
      confused       -> pop.wav + question:<x> fx
      laughing       -> boing.wav + sparkle fx
      happy/excited  -> sparkle.wav + sparkle fx
      sad/crying     -> sad-trombone.wav + tears:<x> fx
      dizzy          -> slide-whistle-updown.wav + birds:<x> fx
      punchline      -> boing.wav + stars fx (if no emotion SFX already)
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
import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
DEFAULT_ASSETS = TOOLS_DIR.parent / "assets-library"

# speaker -> (sprite img, height px at 720p, default stage x at 1280 wide)
CAST = {
    "arif":         ("arif-front", 460, 420),
    "puchu":        ("puchu-front", 330, 760),
    "rasel":        ("rasel-front", 480, 900),
    "karim-chacha": ("karim-chacha-front", 480, 900),
    "ma":           ("ma-front", 460, 900),
    "mitu":         ("mitu-front", 440, 900),
    "rahim-dadu":   ("rahim-dadu-front", 470, 900),
    "mini":         ("mini-front", 220, 980),
    "bhulu":        ("bhulu-front", 260, 980),
}
ALIASES = {"karim": "karim-chacha", "dadu": "rahim-dadu", "chacha": "karim-chacha"}

# emotion -> (sfx file, vol, fx template or None); fx {x} = speaker stage x
EMOTION_CUES = {
    "shocked":    ("gasp.wav", 0.8, "question:{x}"),
    "scared":     ("gasp.wav", 0.8, "question:{x}"),
    "angry":      ("record-scratch.wav", 0.7, "steam:{x}"),
    "frustrated": ("record-scratch.wav", 0.6, "steam:{x}"),
    "confused":   ("pop.wav", 0.5, "question:{x}"),
    "laughing":   ("boing.wav", 0.6, "sparkle"),
    "happy":      ("sparkle.wav", 0.5, "sparkle"),
    "excited":    ("sparkle.wav", 0.5, "sparkle"),
    "sad":        ("sad-trombone.wav", 0.6, "tears:{x}"),
    "crying":     ("sad-trombone.wav", 0.6, "tears:{x}"),
    "disappointed": ("sad-trombone.wav", 0.5, None),
    "dizzy":      ("slide-whistle-updown.wav", 0.6, "birds:{x}"),
}
# emotion -> speaker anim (dialogue default is "talk")
EMOTION_ANIM = {
    "angry": "fist", "frustrated": "facepalm", "shocked": "shake",
    "scared": "shake", "laughing": "laugh", "confused": "shake",
    "dizzy": "shake", "crying": "shake", "excited": "hop",
}
CLOSEUP_EMOTIONS = {"angry", "shocked", "scared", "frustrated"}

warnings = []


def warn(msg):
    warnings.append(msg)
    print(f"WARN: {msg}", file=sys.stderr)


def ffprobe_dur(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {path}: {out.stderr.strip()}")
    return float(out.stdout.strip())


def load_manifest(audio_dir):
    """Return {line_index_0based: [files]} from manifest.json, or {}."""
    if not audio_dir:
        return {}
    p = Path(audio_dir) / "manifest.json"
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        warn(f"manifest.json unreadable ({e}); ignoring")
        return {}
    entries = None
    if isinstance(data, list):
        entries = data
    elif isinstance(data, dict):
        for key in ("lines", "entries", "items", "files"):
            if isinstance(data.get(key), list):
                entries = data[key]
                break
        if entries is None:  # {"001": "x.wav"} / {"0": {...}}
            entries = [data[k] for k in sorted(data.keys())]
    result = {}
    for i, e in enumerate(entries or []):
        if isinstance(e, str):
            result[i] = [e]
        elif isinstance(e, dict):
            files = e.get("files") or ([e["file"]] if e.get("file") else None)
            if files:
                idx = e.get("index", i)
                result[int(idx)] = list(files)
    return result


def resolve_files(line, idx, speaker, counts, audio_dir, manifest):
    explicit = line.get("files") or ([line["file"]] if line.get("file") else None)
    if explicit:
        # gen-audio renames sources to 001_<speaker>.wav: if the explicit
        # (source) names are absent here but a manifest maps this line,
        # use the generated names instead.
        if audio_dir and idx in manifest and not all(
                (Path(audio_dir) / f).exists() for f in explicit):
            return manifest[idx]
        return list(explicit)
    if idx in manifest:
        return manifest[idx]
    if not audio_dir:
        return []
    ad = Path(audio_dir)
    per_speaker_count = counts.get(speaker, 0)
    if speaker == "both":  # duet line: next puchu + arif WAVs (yt02 outro)
        pair = [f"puchu-{counts.get('puchu', 0) + 1}.wav",
                f"arif-{counts.get('arif', 0) + 1}.wav"]
        return pair if all((ad / f).exists() for f in pair) else []
    n = idx + 1
    candidates = [
        f"{n:03d}_{speaker}.wav", f"{n:03d}-{speaker}.wav", f"{n:03d}.wav",
        f"{n:02d}_{speaker}.wav", f"line-{n:02d}.wav", f"line{n:02d}.wav",
        f"{speaker}-{per_speaker_count}.wav",
    ]
    # alias speaker file naming (karim-1.wav for karim-chacha)
    for alias, canon in ALIASES.items():
        if canon == speaker:
            candidates.append(f"{alias}-{per_speaker_count}.wav")
    for c in candidates:
        if (ad / c).exists():
            return [c]
    return []


def estimate_dur(text):
    # ~14 Bangla chars/sec spoken; clamp to a sane dialogue beat
    return round(max(1.2, min(12.0, len(text or "") / 14.0)), 3)


def stage_actors(speaker, emotion, punchline, sx, sy, assets):
    """Default staging: speaker + arif/puchu core cast, sprites verified."""
    if speaker == "both":
        names = ["arif", "puchu"]
    elif speaker in CAST:
        names = [speaker] + [c for c in ("arif", "puchu") if c != speaker]
        # keep arif left, puchu middle, guest right for a stable stage picture
        order = {"arif": 0, "puchu": 1}
        names.sort(key=lambda c: order.get(c, 2))
    else:
        warn(f"unknown speaker '{speaker}'; staging arif+puchu only")
        names = ["arif", "puchu"]
    actors = []
    for name in names:
        img, h, x = CAST[name]
        if speaker == "both":
            x = 470 if name == "arif" else 800
        elif name == speaker and speaker in ("arif", "puchu"):
            x = 420 if name == "arif" else 760
        if not (assets / "characters" / f"{img}.png").exists():
            warn(f"sprite characters/{img}.png missing; skipping actor {name}")
            continue
        speaking = speaker == "both" or name == speaker
        if speaking:
            anim = EMOTION_ANIM.get(emotion, "talk")
            if punchline and emotion not in EMOTION_ANIM:
                anim = "kabil" if name == "puchu" else "fist"
            emo = emotion or "idle"
        else:
            anim = "shake" if emotion in CLOSEUP_EMOTIONS else "idle"
            emo = "shocked" if emotion in ("angry", "shocked") else "idle"
        actors.append({
            "img": img, "x": round(x * sx), "y": round(650 * sy),
            "h": round(h * sy), "anim": anim, "flip": 0,
            "emotion": emo, "speaking": speaking,
        })
    return actors


def speaker_x(actors, speaker, width):
    for a in actors:
        if a.get("speaking"):
            return a["x"]
    return width // 2


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("script", nargs="?", help="script.json path")
    ap.add_argument("--script", dest="script_opt")
    ap.add_argument("--audio-dir", help="per-line WAV directory")
    ap.add_argument("--out", required=True, help="output shot-list.json")
    ap.add_argument("--assets", default=str(DEFAULT_ASSETS),
                    help="assets-library dir (default: ../assets-library)")
    ap.add_argument("--pad", type=float, default=0.25,
                    help="seconds after dialogue (default 0.25)")
    ap.add_argument("--establishing", type=float, default=1.5,
                    help="wide establishing shot seconds (default 1.5, 0=off)")
    ap.add_argument("--allow-missing-audio", action="store_true",
                    help="estimate duration when a line WAV is missing")
    args = ap.parse_args()

    script_path = args.script_opt or args.script
    if not script_path:
        ap.error("script.json path required (positional or --script)")
    assets = Path(args.assets)
    raw = json.loads(Path(script_path).read_text(encoding="utf-8"))
    if isinstance(raw, list):
        script = {"lines": raw}
    else:
        script = raw
    lines = script.get("lines")
    if not isinstance(lines, list) or not lines:
        print("ERROR: script has no non-empty lines[]", file=sys.stderr)
        return 2

    fps = script.get("fps", 24)
    width = script.get("width", 1280)
    height = script.get("height", 720)
    sx, sy = width / 1280.0, height / 720.0
    default_bg = script.get("bg", "bg-uthan")
    manifest = load_manifest(args.audio_dir)

    shots = []
    cursor = 0.0
    prev_bg = None
    current_bg = default_bg  # line bg is sticky until changed
    per_speaker = {}
    missing = []

    for idx, line in enumerate(lines):
        speaker_raw = str(line.get("speaker", "arif")).lower()
        speaker = ALIASES.get(speaker_raw, speaker_raw)
        text = line.get("text", "")
        emotion = (line.get("emotion") or "idle").lower()
        if line.get("bg"):
            current_bg = line["bg"]
        bg = current_bg
        punchline = bool(line.get("punchline"))
        # counts BEFORE this line; resolve_files adds 1 for 'both' duets
        counts_before = dict(per_speaker)
        if speaker == "both":
            per_speaker["arif"] = per_speaker.get("arif", 0) + 1
            per_speaker["puchu"] = per_speaker.get("puchu", 0) + 1
        else:
            per_speaker[speaker_raw] = per_speaker.get(speaker_raw, 0) + 1
            if speaker != speaker_raw:
                per_speaker[speaker] = per_speaker.get(speaker, 0) + 1
        counts_before[speaker_raw] = per_speaker.get(speaker_raw, 0)

        if not (assets / "backgrounds" / f"{bg}.png").exists():
            warn(f"line {idx}: background backgrounds/{bg}.png not in assets-library")

        # ---- dialogue audio / duration
        files = resolve_files(line, idx, speaker_raw, counts_before,
                              args.audio_dir, manifest)
        dlg_dur = None
        if files:
            if args.audio_dir:
                total = 0.0
                for f in files:
                    p = Path(args.audio_dir) / f
                    if not p.exists():
                        missing.append(f"line {idx} ({speaker_raw}): {f}")
                    else:
                        total += ffprobe_dur(p)
                dlg_dur = round(total, 3)
            else:
                warn(f"line {idx}: files given but no --audio-dir; estimating duration")
        if dlg_dur is None:
            if args.audio_dir and text and not args.allow_missing_audio:
                missing.append(f"line {idx} ({speaker_raw}): no WAV found")
                dlg_dur = estimate_dur(text)
            else:
                if text:
                    warn(f"line {idx} ({speaker_raw}): no audio; "
                         f"duration estimated from text")
                dlg_dur = estimate_dur(text) if text else 0.0

        action_dur = line.get("actionDur")
        if text:
            dur = round(max(dlg_dur + args.pad, action_dur or 0), 3)
        else:
            dur = round(action_dur or 1.5, 3)

        # ---- actors (explicit wins verbatim)
        if line.get("actors"):
            actors = [dict(a) for a in line["actors"]]
            for a in actors:
                a.setdefault("y", round(650 * sy))
                a.setdefault("h", round(460 * sy))
                a.setdefault("anim", "idle")
                a.setdefault("emotion", "idle")
                a.setdefault("speaking", False)
        else:
            actors = stage_actors(speaker, emotion, punchline, sx, sy, assets)
        spk_x = speaker_x(actors, speaker, width)

        # ---- establishing shot on scene start / bg change
        scene_start = idx == 0 or bool(line.get("sceneStart")) or bg != prev_bg
        if scene_start and args.establishing > 0:
            est_actors = []
            for a in actors:
                e = dict(a)
                e["anim"] = "idle"
                e["speaking"] = False
                e["emotion"] = "idle"
                est_actors.append(e)
            est = {
                "start": round(cursor, 3), "dur": args.establishing, "bg": bg,
                "camera": {"preset": "wide", "cx": width // 2, "cy": height // 2},
                "actors": est_actors,
                "props": [dict(p) for p in line.get("props", [])],
                "fx": [], "dialogue": None,
                "sfx": [{"file": "whoosh.wav", "at": 0.1, "vol": 0.4}]
                       if (assets / "sfx" / "whoosh.wav").exists() else [],
            }
            if idx == 0 and (line.get("hook") or script.get("title")):
                est["hook"] = line.get("hook") or script.get("title")
            shots.append(est)
            cursor += args.establishing
        prev_bg = bg

        # ---- camera (explicit wins verbatim)
        if line.get("camera"):
            camera = dict(line["camera"])
        elif punchline or emotion in CLOSEUP_EMOTIONS:
            camera = {"preset": "closeup", "cx": int(spk_x),
                      "cy": round(360 * sy)}
            if emotion in CLOSEUP_EMOTIONS:
                camera["shakeAmp"] = 6
        else:
            camera = {"preset": "medium", "cx": int(spk_x),
                      "cy": round(380 * sy)}

        # ---- sfx / fx injection (explicit preserved, cues appended)
        sfx = [dict(s) for s in line.get("sfx", [])]
        fx = list(line.get("fx", []))
        cue = EMOTION_CUES.get(emotion)
        if cue:
            sfx_file, vol, fx_tmpl = cue
            if (assets / "sfx" / sfx_file).exists():
                if not any(s.get("file") == sfx_file for s in sfx):
                    sfx.append({"file": sfx_file, "at": 0.05, "vol": vol})
            else:
                warn(f"sfx {sfx_file} not in assets-library/sfx; cue skipped")
            if fx_tmpl:
                fx_val = fx_tmpl.format(x=int(spk_x))
                if fx_val not in fx:
                    fx.append(fx_val)
        elif punchline:
            if (assets / "sfx" / "boing.wav").exists() and \
                    not any(s.get("file") == "boing.wav" for s in sfx):
                sfx.append({"file": "boing.wav", "at": 0.05, "vol": 0.6})
            if "stars" not in fx:
                fx.append("stars")

        shot = {
            "start": round(cursor, 3), "dur": dur, "bg": bg,
            "camera": camera,
            "actors": actors,
            "props": [dict(p) for p in line.get("props", [])],
            "fx": fx,
            "dialogue": ({"speaker": speaker_raw, "text": text,
                          "files": files, "dur": dlg_dur, "index": idx}
                         if text else None),
            "sfx": sfx,
        }
        if line.get("hook"):
            shot["hook"] = line["hook"]
        shots.append(shot)
        cursor += dur

    if missing:
        for m in missing:
            print(f"ERROR: missing audio {m}", file=sys.stderr)
        print("ERROR: re-run with --allow-missing-audio to estimate instead",
              file=sys.stderr)
        return 1

    out_data = {"fps": fps, "width": width, "height": height,
                "totalDur": round(cursor, 3), "shots": shots}
    if script.get("title"):
        out_data = {"title": script["title"], **out_data}
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_data, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print(f"SHOTLIST_DONE {out_path} shots={len(shots)} "
          f"totalDur={out_data['totalDur']}s fps={fps} {width}x{height} "
          f"warnings={len(warnings)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
