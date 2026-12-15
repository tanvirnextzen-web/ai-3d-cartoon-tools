#!/usr/bin/env python3
"""Acting beats: validate + compile intent-level beats -> shot-list.json.

A beat describes *acting*, not renderer mechanics:

  intent / emotion / body / upper / head / face / eyes / listener

compile_acting() lowers that to the engine shot timeline
(engine/src/types.ts ShotData): sequential shots, cast continuity
(positions persist, body.toX moves the actor), auto camera/FX from
intent+emotion, listener reaction split at listener.delaySec, and
Synfig / videoClip passthrough. The full beat is preserved on each
shot as `acting` (and per-actor as `acting`) so downstream tools
(Synfig .sif generation, QA) can read the original direction; the
Remotion renderer ignores unknown fields.

Schema: acting/acting-beats.schema.json (mirrors the enums below —
keep both in sync; test_acting.py asserts they match).
CLI: tools/compile-acting.py, tools/validate-acting.py.
"""
import copy

VERSION = 1
INTENTS = {"establish", "explain", "ask", "tease", "boast", "warn",
           "plead", "realize", "react", "punchline", "chase",
           "celebrate", "apologize", "scheme", "comfort", "refuse"}
# Same emotion vocabulary as tools/validate-shotlist.py EMOTIONS.
EMOTIONS = {"idle", "happy", "angry", "shocked", "confused", "laughing",
            "excited", "confident", "teasing", "planning", "frustrated",
            "disappointed", "dizzy", "crying", "sad", "scared", "blink"}
# Body actions map 1:1 onto engine anims (validate-shotlist ANIMS).
BODY_ACTIONS = {"idle", "talk", "walk", "run", "sneak", "jump", "hop",
                "shake", "kabil", "laugh", "fall", "crouch", "wave",
                "fist", "facepalm"}
POSTURES = {"upright", "lean-in", "lean-back", "slump", "puffed", "crouch"}
FACING = {"front", "left", "right", "away"}
GESTURES = {"none", "point", "open-palms", "arms-crossed", "hands-on-hips",
            "scratch-head", "cover-mouth", "raise-hand", "both-hands-up",
            "shrug", "clap", "hold-prop", "reach", "fist-pump"}
HEAD_MOTION = {"none", "nod", "shake", "tilt", "dip", "toss"}
BROWS = {"neutral", "raised", "lowered", "one-raised", "worried"}
MOUTHS = {"auto", "open", "smile", "grin", "frown", "o-shape", "flat",
          "smirk"}
GAZES = {"listener", "camera", "prop", "away", "down", "up", "left",
         "right"}
EYELIDS = {"open", "half", "wide", "squint"}
BLINKS = {"normal", "fast", "none"}
REACTIONS = {"none", "laugh", "gasp", "shake", "hop", "facepalm",
             "confused", "angry", "delighted", "eye-roll", "freeze",
             "nod", "back-away"}
CAMERA_PRESETS = {"wide", "medium", "closeup", "pan", "shake"}
SYNFIG_MODES = {"overlay", "replace-actors", "full-frame"}

# intent -> camera preset (explicit beat.camera wins)
INTENT_CAMERA = {"establish": "wide", "chase": "pan", "punchline": "closeup",
                 "realize": "closeup", "react": "medium", "celebrate": "wide"}
# emotion -> auto FX when beat.fx is absent (explicit [] means none)
EMOTION_FX = {"shocked": ["stars"], "scared": ["steam"],
              "angry": ["steam"], "laughing": ["sparkle"],
              "excited": ["sparkle"], "confused": ["question"],
              "dizzy": ["stars"], "crying": ["tears"], "happy": []}
REACTION_ANIM = {"laugh": "laugh", "gasp": "shake", "shake": "shake",
                 "hop": "hop", "facepalm": "facepalm", "confused": "shake",
                 "angry": "fist", "delighted": "hop", "eye-roll": "idle",
                 "freeze": "idle", "nod": "idle", "back-away": "sneak",
                 "none": "idle"}
REACTION_EMOTION = {"laugh": "laughing", "gasp": "shocked",
                    "confused": "confused", "angry": "angry",
                    "delighted": "happy", "eye-roll": "frustrated",
                    "freeze": "shocked", "shake": "confused",
                    "hop": "excited", "facepalm": "frustrated",
                    "nod": "happy", "back-away": "scared", "none": "idle"}
# posture -> torso/body lean deg (bodyPose union keys: arif torso, puchu body)
POSTURE_LEAN = {"upright": 0, "lean-in": 7, "lean-back": -6, "slump": 10,
                "puffed": -4, "crouch": 14}
# gesture -> bodyPose joint angles (union of arif + puchu part names;
# unknown keys are ignored by BodyPartRig, bends kept <= ~50deg per
# parts/README joint-tear limit, except raised arms which are proven
# in bodyPoseForAnim wave/jump poses)
GESTURE_POSE = {
    "none": {},
    "point": {"upperArmR": -72, "lowerArmR": -6, "handR": 0,
              "frontUpperR": -48, "frontLowerR": -4},
    "open-palms": {"upperArmL": -38, "upperArmR": -38,
                   "lowerArmL": -34, "lowerArmR": -34,
                   "frontUpperL": -30, "frontUpperR": -30},
    "arms-crossed": {"upperArmL": -24, "upperArmR": -24,
                     "lowerArmL": -78, "lowerArmR": -78},
    "hands-on-hips": {"upperArmL": 34, "upperArmR": -34,
                      "lowerArmL": -64, "lowerArmR": 64},
    "scratch-head": {"upperArmR": -118, "lowerArmR": -104, "head": 6},
    "cover-mouth": {"upperArmR": -52, "lowerArmR": -112,
                    "frontUpperR": -40, "frontLowerR": -70},
    "raise-hand": {"upperArmR": -132, "lowerArmR": -10,
                   "frontUpperR": -52, "frontLowerR": -8},
    "both-hands-up": {"upperArmL": 122, "upperArmR": -122,
                      "lowerArmL": 14, "lowerArmR": -14,
                      "frontUpperL": 52, "frontUpperR": -52},
    "shrug": {"upperArmL": 46, "upperArmR": -46,
              "lowerArmL": 38, "lowerArmR": -38, "head": 5},
    "clap": {"upperArmL": -44, "upperArmR": -44,
             "lowerArmL": -52, "lowerArmR": -52},
    "hold-prop": {"upperArmR": -36, "lowerArmR": -28,
                  "frontUpperR": -30, "frontLowerR": -20},
    "reach": {"upperArmR": -84, "lowerArmR": -12,
              "frontUpperR": -52, "frontLowerR": -10},
    "fist-pump": {"upperArmR": -108, "lowerArmR": -72,
                  "frontUpperR": -52, "frontLowerR": -44},
}
CAST_PASSTHROUGH = ("img", "x", "y", "h", "flip", "groundY", "mouthless",
                    "pose", "mouthAnchor", "eyeAnchor", "noMouthOverlay",
                    "bodyRig", "svg", "walkFrames", "expressionImg",
                    "expressionImgs", "mouthImgs")


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, m):
        self.errors.append(m)

    def warn(self, m):
        self.warnings.append(m)

    @property
    def ok(self):
        return not self.errors


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _enum(rep, where, obj, field, allowed, required=False):
    v = obj.get(field)
    if v is None:
        if required:
            rep.err(f"{where}: missing required field '{field}'")
        return None
    if v not in allowed:
        rep.err(f"{where}: {field} '{v}' not in {sorted(allowed)}")
        return None
    return v


def _range(rep, where, obj, field, lo, hi):
    v = obj.get(field)
    if v is not None and (not _num(v) or not lo <= v <= hi):
        rep.err(f"{where}: {field} must be a number in [{lo}, {hi}], got {v!r}")


def validate_synfig(rep, where, sf):
    """Shared by acting beats and (via import) shot-list validation."""
    if not isinstance(sf, dict):
        rep.err(f"{where}: synfig must be an object")
        return
    _enum(rep, where, sf, "mode", SYNFIG_MODES)
    seq, clip = sf.get("sequence"), sf.get("videoClip")
    if bool(seq) == bool(clip):
        rep.err(f"{where}: synfig needs exactly one of sequence / videoClip")
    if seq is not None:
        if not isinstance(seq, dict) or not isinstance(seq.get("pattern"), str):
            rep.err(f"{where}: synfig.sequence.pattern (string) required")
        else:
            p = seq["pattern"]
            if "{frame}" not in p and "%" not in p:
                rep.err(f"{where}: sequence.pattern needs {{frame}} or %04d "
                        f"placeholder, got {p!r}")
            if not p.endswith(".png"):
                rep.warn(f"{where}: sequence.pattern should end .png "
                         f"(transparent PNG sequence), got {p!r}")
        if isinstance(seq, dict):
            for f in ("fps", "frames", "startFrame"):
                if f in seq and (not _num(seq[f]) or seq[f] <= 0):
                    rep.err(f"{where}: sequence.{f} must be > 0")
            if "loop" in seq and not isinstance(seq["loop"], bool):
                rep.err(f"{where}: sequence.loop must be bool")
    if clip is not None:
        if not isinstance(clip, dict) or not isinstance(clip.get("src"), str):
            rep.err(f"{where}: synfig.videoClip.src (string) required")
    for f in ("x", "y", "w", "h", "opacity", "startFrom"):
        if f in sf and not _num(sf[f]):
            rep.err(f"{where}: synfig.{f} must be a number")
    _range(rep, where, sf, "opacity", 0, 1)
    if sf.get("mode") == "full-frame" and any(f in sf for f in ("x", "y")):
        rep.warn(f"{where}: synfig full-frame ignores x/y")


def validate_acting(data):
    rep = Report()
    if not isinstance(data, dict):
        rep.err("top level is not a JSON object")
        return rep
    if data.get("version") != VERSION:
        rep.err(f"version must be {VERSION}, got {data.get('version')!r}")
    for f in ("fps", "width", "height"):
        if f in data and (not _num(data[f]) or data[f] <= 0):
            rep.err(f"{f} must be a positive number")
    if not isinstance(data.get("bg"), str) or not data.get("bg"):
        rep.err("bg (default background name) required")
    cast = data.get("cast")
    if not isinstance(cast, dict) or not cast:
        rep.err("cast must be a non-empty object {actorId: {img,x,y,h}}")
        cast = {}
    for cid, c in cast.items():
        w = f"cast.{cid}"
        if not isinstance(c, dict):
            rep.err(f"{w}: not an object")
            continue
        for f in ("img", "x", "y", "h"):
            if f not in c:
                rep.err(f"{w}: missing required field '{f}'")
        for f in ("x", "y", "h"):
            if f in c and not _num(c[f]):
                rep.err(f"{w}: {f} must be a number")
        if _num(c.get("h")) and c["h"] <= 0:
            rep.err(f"{w}: h must be > 0")
    beats = data.get("beats")
    if not isinstance(beats, list) or not beats:
        rep.err("beats must be a non-empty array")
        return rep
    seen_ids = set()
    for i, b in enumerate(beats):
        w = f"beat[{i}]" + (f" '{b['id']}'" if isinstance(b, dict)
                            and b.get("id") else "")
        if not isinstance(b, dict):
            rep.err(f"{w}: not an object")
            continue
        bid = b.get("id")
        if not isinstance(bid, str) or not bid:
            rep.err(f"{w}: id (non-empty string) required")
        elif bid in seen_ids:
            rep.err(f"{w}: duplicate beat id '{bid}'")
        seen_ids.add(bid)
        if not _num(b.get("dur")) or b["dur"] <= 0:
            rep.err(f"{w}: dur must be a number > 0")
        actor = b.get("actor")
        if actor not in cast:
            rep.err(f"{w}: actor {actor!r} not in cast {sorted(cast)}")
        _enum(rep, w, b, "intent", INTENTS, required=True)
        emo = b.get("emotion")
        if not isinstance(emo, dict):
            rep.err(f"{w}: emotion object {{primary, intensity}} required")
        else:
            _enum(rep, w + ".emotion", emo, "primary", EMOTIONS, required=True)
            if "secondary" in emo:
                _enum(rep, w + ".emotion", emo, "secondary", EMOTIONS)
            _range(rep, w + ".emotion", emo, "intensity", 0, 1)
        body = b.get("body") or {}
        if not isinstance(body, dict):
            rep.err(f"{w}: body must be an object")
            body = {}
        _enum(rep, w + ".body", body, "action", BODY_ACTIONS)
        _enum(rep, w + ".body", body, "posture", POSTURES)
        _enum(rep, w + ".body", body, "facing", FACING)
        _range(rep, w + ".body", body, "energy", 0, 1)
        if body.get("action") in ("walk", "run", "sneak", "jump") \
                and not _num(body.get("toX")):
            rep.err(f"{w}: body.action '{body['action']}' needs numeric toX")
        if "toX" in body and not _num(body["toX"]):
            rep.err(f"{w}: body.toX must be a number")
        upper = b.get("upper") or {}
        if isinstance(upper, dict):
            _enum(rep, w + ".upper", upper, "gesture", GESTURES)
            _range(rep, w + ".upper", upper, "intensity", 0, 1)
        else:
            rep.err(f"{w}: upper must be an object")
        head = b.get("head") or {}
        if isinstance(head, dict):
            _range(rep, w + ".head", head, "tiltDeg", -45, 45)
            _range(rep, w + ".head", head, "pitchDeg", -30, 30)
            _range(rep, w + ".head", head, "turnDeg", -60, 60)
            _enum(rep, w + ".head", head, "motion", HEAD_MOTION)
            if head.get("lookAt") is not None and head["lookAt"] not in cast \
                    and head["lookAt"] not in ("camera", "prop"):
                rep.warn(f"{w}: head.lookAt {head['lookAt']!r} not a cast id")
        else:
            rep.err(f"{w}: head must be an object")
        face = b.get("face") or {}
        if isinstance(face, dict):
            _enum(rep, w + ".face", face, "brow", BROWS)
            _enum(rep, w + ".face", face, "mouth", MOUTHS)
        else:
            rep.err(f"{w}: face must be an object")
        eyes = b.get("eyes") or {}
        if isinstance(eyes, dict):
            _enum(rep, w + ".eyes", eyes, "gaze", GAZES)
            _enum(rep, w + ".eyes", eyes, "eyelids", EYELIDS)
            _enum(rep, w + ".eyes", eyes, "blink", BLINKS)
        else:
            rep.err(f"{w}: eyes must be an object")
        lis = b.get("listener")
        if lis is not None:
            if not isinstance(lis, dict):
                rep.err(f"{w}: listener must be an object or null")
            else:
                if lis.get("actor") not in cast:
                    rep.err(f"{w}: listener.actor {lis.get('actor')!r} "
                            f"not in cast")
                if lis.get("actor") == actor:
                    rep.err(f"{w}: listener.actor must differ from actor")
                _enum(rep, w + ".listener", lis, "reaction", REACTIONS,
                      required=True)
                if "emotion" in lis:
                    _enum(rep, w + ".listener", lis, "emotion", EMOTIONS)
                _range(rep, w + ".listener", lis, "intensity", 0, 1)
                d = lis.get("delaySec", 0)
                if not _num(d) or d < 0:
                    rep.err(f"{w}: listener.delaySec must be >= 0")
                elif _num(b.get("dur")) and d >= b["dur"]:
                    rep.err(f"{w}: listener.delaySec {d} >= dur {b['dur']} "
                            f"(reaction would never show)")
        for aid in b.get("actors") or []:
            if aid not in cast:
                rep.err(f"{w}: actors entry {aid!r} not in cast")
        dlg = b.get("dialogue")
        if dlg is not None:
            if not isinstance(dlg, dict) or not dlg.get("text") \
                    or not dlg.get("files"):
                rep.err(f"{w}: dialogue needs text + non-empty files")
            elif not _num(dlg.get("dur")) or dlg["dur"] <= 0:
                rep.err(f"{w}: dialogue.dur must be > 0")
            elif _num(b.get("dur")) and dlg["dur"] > b["dur"] + 0.06:
                rep.err(f"{w}: dialogue dur {dlg['dur']} exceeds beat "
                        f"dur {b['dur']}")
            if isinstance(dlg, dict) and dlg.get("speaker") is not None \
                    and dlg["speaker"] not in cast:
                rep.warn(f"{w}: dialogue.speaker {dlg['speaker']!r} "
                         f"not in cast")
        cam = b.get("camera")
        if cam is not None:
            if not isinstance(cam, dict):
                rep.err(f"{w}: camera must be an object")
            else:
                _enum(rep, w + ".camera", cam, "preset", CAMERA_PRESETS)
        if b.get("synfig") is not None:
            validate_synfig(rep, w, b["synfig"])
        vc = b.get("videoClip")
        if vc is not None and (not isinstance(vc, dict)
                               or not isinstance(vc.get("src"), str)):
            rep.err(f"{w}: videoClip.src (string) required")
        if b.get("synfig") and b.get("videoClip"):
            rep.err(f"{w}: synfig and videoClip are mutually exclusive "
                    f"(use synfig.videoClip for a transparent clip)")
        # Comedy/acting quality warnings (never block compile)
        if _num(b.get("dur")) and b["dur"] > 6:
            rep.warn(f"{w}: dur {b['dur']}s > 6s — long beat, consider "
                     f"splitting (gag every 5-7s)")
        if isinstance(emo, dict) and emo.get("intensity", 0.5) >= 0.9 \
                and (b.get("eyes") or {}).get("eyelids") in (None, "open"):
            rep.warn(f"{w}: intensity >=0.9 but eyes not wide/squint — "
                     f"face may under-read")
    return rep


def _body_pose(beat):
    body, upper, head = beat.get("body") or {}, beat.get("upper") or {}, \
        beat.get("head") or {}
    pose = dict(GESTURE_POSE.get(upper.get("gesture", "none"), {}))
    lean = POSTURE_LEAN.get(body.get("posture", "upright"), 0)
    if lean:
        pose["torso"] = pose.get("torso", 0) + lean
        pose["body"] = pose.get("body", 0) + lean
    tilt = head.get("tiltDeg", 0) or 0
    if tilt:
        pose["head"] = pose.get("head", 0) + tilt
    return pose


def compile_acting(data):
    """Acting beats -> engine ShotData dict. Raises ValueError on
    validation errors (call validate_acting first for a full report)."""
    rep = validate_acting(data)
    if rep.errors:
        raise ValueError("invalid acting beats:\n" + "\n".join(rep.errors))
    width, height = data.get("width", 1280), data.get("height", 720)
    cast = data["cast"]
    pos = {cid: {"x": c["x"], "y": c["y"]} for cid, c in cast.items()}
    shots, t = [], 0.0
    for beat in data["beats"]:
        dur = float(beat["dur"])
        lis = beat.get("listener") or {}
        delay = float(lis.get("delaySec", 0) or 0)
        # Split at listener delay so the reaction actually starts late;
        # dialogue carries across the split via startOffset (pure.ts).
        spans = [(0.0, dur, True)] if not (0 < delay < dur) else \
            [(0.0, delay, False), (delay, dur - delay, True)]
        for offset, span_dur, reacted in spans:
            shots.append(_compile_span(data, beat, pos, t + offset,
                                       span_dur, offset, reacted))
        # Continuity: primary (and listener) end where the beat moved them.
        body = beat.get("body") or {}
        if _num(body.get("toX")):
            pos[beat["actor"]]["x"] = body["toX"]
        if lis.get("actor") and _num(lis.get("toX")):
            pos[lis["actor"]]["x"] = lis["toX"]
        t += dur
    return {"fps": data.get("fps", 24), "width": width, "height": height,
            "totalDur": round(t, 3), "shots": shots}


def _compile_span(data, beat, pos, start, span_dur, offset, reacted):
    width = data.get("width", 1280)
    cast, actor_id = data["cast"], beat["actor"]
    body, emo = beat.get("body") or {}, beat["emotion"]
    lis = beat.get("listener") or {}
    dlg = beat.get("dialogue")
    on_stage = beat.get("actors") or list(cast)
    actors = []
    for cid in on_stage:
        c = cast[cid]
        a = {k: copy.deepcopy(c[k]) for k in CAST_PASSTHROUGH if k in c}
        a["x"], a["y"] = pos[cid]["x"], pos[cid]["y"]
        a.setdefault("flip", 0)
        a["speaking"] = False
        a["emotion"] = "idle"
        a["anim"] = "idle"
        if cid == actor_id:
            action = body.get("action") or ("talk" if dlg else "idle")
            if action in ("walk", "run", "sneak", "jump") \
                    and _num(body.get("toX")):
                # Second span starts mid-travel: interpolate start x so
                # the split does not teleport the actor back.
                frac = offset / beat["dur"] if beat["dur"] else 0
                a["x"] = round(pos[cid]["x"]
                               + (body["toX"] - pos[cid]["x"]) * frac, 1)
                a["anim"] = f"{action}:{body['toX']}"
            else:
                a["anim"] = action
            a["emotion"] = emo["primary"]
            a["speaking"] = bool(dlg) and \
                (dlg.get("speaker") or actor_id) == cid
            if body.get("facing") == "left":
                a["flip"] = 1
            elif body.get("facing") == "right":
                a["flip"] = 0
            pose = _body_pose(beat)
            if pose and (c.get("bodyRig") or body.get("bodyRig")):
                a["bodyRig"] = True
                a["bodyPose"] = pose
            tmpl = c.get("expressionTemplate")
            if tmpl and not a.get("expressionImg"):
                a["expressionImg"] = tmpl.format(actor=cid,
                                                 emotion=emo["primary"])
                a.setdefault("pose", f"{cid}-{emo['primary']}")
            a["acting"] = {k: copy.deepcopy(beat[k]) for k in
                           ("intent", "emotion", "body", "upper", "head",
                            "face", "eyes") if k in beat}
        elif cid == lis.get("actor") and reacted \
                and lis.get("reaction", "none") != "none":
            reaction = lis["reaction"]
            a["anim"] = REACTION_ANIM[reaction]
            if reaction == "back-away" and _num(lis.get("toX")):
                a["anim"] = f"sneak:{lis['toX']}"
            a["emotion"] = lis.get("emotion") or REACTION_EMOTION[reaction]
            a["acting"] = {"listenerReaction": reaction,
                           "intensity": lis.get("intensity", 0.7)}
        actors.append(a)
    # Camera: explicit > intent preset, centred on primary (or listener
    # for react beats once the reaction lands).
    cam = dict(beat.get("camera") or {})
    cam.setdefault("preset", INTENT_CAMERA.get(beat["intent"], "medium"))
    focus = lis.get("actor") if (beat["intent"] == "react" and reacted
                                 and lis.get("actor")) else actor_id
    cam.setdefault("cx", int(min(width * 0.9,
                                 max(width * 0.1, pos[focus]["x"]))))
    cam.setdefault("cy", int(data.get("height", 720) * 0.5))
    fx = beat["fx"] if "fx" in beat else \
        list(EMOTION_FX.get(emo["primary"], []))
    if offset > 0:
        fx = []  # auto/explicit FX fire on beat start, not reaction split
    shot = {
        "start": round(start, 3), "dur": round(span_dur, 3),
        "bg": beat.get("bg") or data["bg"], "camera": cam,
        "actors": actors, "props": copy.deepcopy(beat.get("props") or []),
        "fx": list(fx), "dialogue": None,
        "beatId": beat["id"],
        "acting": {k: copy.deepcopy(beat[k]) for k in
                   ("intent", "emotion", "listener") if k in beat},
    }
    if beat.get("hook") and offset == 0:
        shot["hook"] = beat["hook"]
    if beat.get("sfx") and offset == 0:
        shot["sfx"] = copy.deepcopy(beat["sfx"])
    if beat.get("synfig"):
        sf = copy.deepcopy(beat["synfig"])
        sf.setdefault("mode", "overlay")
        if offset:
            # Sequence/clip clock must not restart on the reaction split.
            sf["startFrom"] = round((sf.get("startFrom") or 0) + offset, 3)
        shot["synfig"] = sf
    if beat.get("videoClip"):
        vc = copy.deepcopy(beat["videoClip"])
        vc.setdefault("applyCamera", True)  # camera/FX/subtitles over clip
        if offset:
            vc["startFrom"] = round((vc.get("startFrom") or 0) + offset, 3)
        shot["videoClip"] = vc
    if dlg and offset < dlg["dur"]:
        d = {"speaker": dlg.get("speaker") or actor_id,
             "text": dlg["text"], "files": list(dlg["files"]),
             "dur": dlg["dur"]}  # full line dur; startOffset marks split point
        if offset:
            d["startOffset"] = round(offset, 3)
        if offset + span_dur < dlg["dur"] - 0.001:
            d["continues"] = True  # line finishes in the next shot
        if "index" in dlg:
            d["index"] = dlg["index"]
        shot["dialogue"] = d
    return shot
