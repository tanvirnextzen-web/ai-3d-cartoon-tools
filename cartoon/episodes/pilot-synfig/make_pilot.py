#!/usr/bin/env python3
"""Pilot 1-min episode builder: ONE beat table -> acting beats + Synfig scene.

Story "বলটা কই?!" — Arif hunts his red ball, Puchu helps; the ball sits in
plain sight centre-stage the whole minute (audience gag), Arif finally
throws it, Puchu kicks it. 20 beats x 3.0s = 60.0s, Arif+Puchu motion
pairs cover all 30 library motions (asserted below).

Outputs (relative to cartoon/):
  episodes/pilot-synfig/pilot.acting.json   -> tools/compile-acting.py
  episodes/pilot-synfig/pilot.scene.json    -> python3 -m synfig.generate
  engine/episodes/pilot-synfig/envelopes.json (empty: no voice track yet)
Synfig layer: transparent PNG sequence clips/pilot-synfig/frame-{frame}.png
(rendered on InstaBox), mode replace-actors, startFrom = beat start so the
sequence clock is continuous across beats and listener splits.
"""
import json
import os

os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
CARTOON = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

# id, speaker, intent, emotion, arifMotion, puchuMotion, line, opts
# opts: bg, fx, cam, hook, reaction, gesture, arifDx, puchuDx,
#       arifParams, puchuParams, props
B = [
 ("hook-wave", "arif", "establish", "excited", "wave", "idle",
  "পুচু! আমার বলটা কই?", dict(hook="বলটা কই?!", fx=["sparkle"],
  gesture="raise-hand", reaction="confused")),
 ("puchu-think", "puchu", "ask", "confused", "talk", "think",
  "উমম... বল? কোন বল?", dict(fx=["question"], gesture="scratch-head",
  reaction="confused")),
 ("point-sneak", "arif", "explain", "confident", "point", "sneak",
  "ওইদিকে দেখো তো!", dict(gesture="point", reaction="freeze")),
 ("chase", "arif", "chase", "excited", "walk", "run",
  "দাঁড়াও পুচু, দাঁড়াও!", dict(fx=["dust"],  # v6: no speed streaks (Gemini v5 artifact)
  gesture="reach", reaction="delighted",
  arifParams={"travel": 0.087, "stride": 46}, puchuParams={"travel": 0.067, "stride": 58},
  arifDx=0.326, puchuDx=0.367)),  # v10 walk travel 150px, chase same direction, persists
 ("crouch-hop", "puchu", "ask", "happy", "crouch", "hop",
  "ঝোপের নিচে নাকি?", dict(fx=[], gesture="open-palms",
  reaction="hop", arifDx=0.326, puchuDx=0.367)),
 ("jump-startle", "arif", "realize", "shocked", "jump", "startle",
  "আরে! এটা কী?!", dict(fx=["stars"], gesture="both-hands-up", reaction="gasp", arifDx=0.326, puchuDx=0.367)),
 ("found-clap", "puchu", "celebrate", "excited", "talk_excited", "clap",
  "পাইছি! পাইছি!", dict(fx=["sparkle"], gesture="fist-pump",
  reaction="delighted", arifDx=0.326, puchuDx=0.367)),
 ("stone-shrug", "arif", "react", "disappointed", "shrug", "nod",
  "এটা তো পাথর! বল না।", dict(gesture="shrug", reaction="nod",
  arifDx=0.326, puchuDx=0.367)),
 ("sorry-bow", "puchu", "apologize", "sad", "shake_head", "bow",
  "সরি আরিফ...", dict(fx=[], gesture="arms-crossed",
  reaction="facepalm", arifDx=0.326, puchuDx=0.367)),
 ("biscuit-break", "arif", "comfort", "happy", "eat", "laugh",
  "আগে বিস্কুট খাই।", dict(fx=["sparkle"], gesture="hold-prop",
  reaction="laugh", arifDx=0.326, puchuDx=0.367)),
 ("sad-angry", "arif", "plead", "sad", "sad", "angry",
  "বল ছাড়া খেলা হবে না!", dict(fx=["tears"], gesture="open-palms",
  reaction="angry", arifDx=0.326, puchuDx=0.367)),
 ("scared-sleep", "arif", "warn", "scared", "scared", "sleep",
  "পুচু! ঘুমাইও না!", dict(fx=["steam"], gesture="both-hands-up",
  reaction="freeze", arifDx=0.326, puchuDx=0.367)),
 ("dance-spin", "puchu", "tease", "excited", "dance", "spin",
  "নাচলে বল আসবে!", dict(fx=["sparkle"], gesture="both-hands-up",
  reaction="delighted", arifDx=0.326, puchuDx=0.367,
  puchuParams={"dir": -1})),
 ("fall-sit", "arif", "react", "dizzy", "fall", "sit",
  "উফ! পইড়া গেলাম!", dict(fx=["stars"], gesture="open-palms", reaction="gasp", arifDx=0.326, puchuDx=0.367,
  arifParams={"dir": -1, "duration": 2.6},
  puchuParams={"duration": 4.5})),
 ("throw-kick", "arif", "punchline", "excited", "throw", "kick",
  "এই তো বল! ধরো!", dict(fx=["sparkle"], gesture="reach",  # v6: no speed streaks
  reaction="delighted", arifDx=0.326, puchuDx=0.367)),
 ("pocket-laugh", "puchu", "punchline", "laughing", "laugh", "dance",
  "বল তো সামনেই ছিল!", dict(fx=["sparkle"], gesture="cover-mouth", reaction="laugh", arifDx=0.326, puchuDx=0.367)),
 ("celebrate", "arif", "celebrate", "happy", "wave", "clap",
  "খেলা শুরু!", dict(fx=["sparkle"], gesture="raise-hand",
  reaction="delighted", arifDx=0.326, puchuDx=0.367)),
 ("thanks-bow", "arif", "comfort", "happy", "bow", "hop",
  "ধন্যবাদ পুচু!", dict(fx=[], gesture="open-palms",
  reaction="hop", arifDx=0.326, puchuDx=0.367)),
 ("promise-talk", "arif", "explain", "confident", "talk", "laugh",
  "আর হারাবো না, প্রমিস!", dict(gesture="point", reaction="laugh",
  arifDx=0.326, puchuDx=0.367)),
 ("outro-sleep", "puchu", "react", "happy", "idle", "sleep",
  "এবার একটু ঘুমাই...", dict(hook="পুচুর উল্টা বুঝ", fx=[],
  gesture="none", reaction="nod", arifDx=0.326, puchuDx=0.367)),
]
DUR = 3.0
# beat: hook wide, think CU puchu, point medium arif, chase pan,
# crouch medium, jump CU arif, found medium, stone CU arif,
# sorry CU puchu, biscuit medium, sad CU arif, scared medium,
# dance wide, fall shake, throw medium, laugh CU puchu,
# celebrate wide, thanks medium, promise CU arif, outro wide
CAMERA_PLAN = [
    {"preset": "wide", "cx": 640, "cy": 370},
    {"preset": "closeup", "cx": 830, "cy": 430},
    {"preset": "medium", "cx": 500, "cy": 400},
    {"preset": "pan", "cx": 640, "cy": 400, "panFromX": 500, "panToX": 820},
    {"preset": "medium", "cx": 760, "cy": 400},
    {"preset": "closeup", "cx": 580, "cy": 400},
    {"preset": "closeup", "cx": 940, "cy": 430},
    {"preset": "closeup", "cx": 580, "cy": 400},
    {"preset": "closeup", "cx": 940, "cy": 430},
    {"preset": "medium", "cx": 760, "cy": 400},
    {"preset": "closeup", "cx": 580, "cy": 400},
    {"preset": "medium", "cx": 760, "cy": 400},
    {"preset": "wide", "cx": 700, "cy": 380},
    {"preset": "shake", "cx": 700, "cy": 420},
    {"preset": "medium", "cx": 760, "cy": 400},
    {"preset": "closeup", "cx": 940, "cy": 430},
    {"preset": "wide", "cx": 700, "cy": 380},
    {"preset": "medium", "cx": 730, "cy": 400},
    {"preset": "closeup", "cx": 580, "cy": 400},
    {"preset": "wide", "cx": 700, "cy": 380},
]
# Phase 3 FG parallax plate on every beat (tree/fence left edge,
# in front of actors; Stage drifts it most against camera)
FG_PROPS = []  # v13 REVERT: FG plate removed (v12 clutter/crop)
ANIM = {"wave": "wave", "idle": "idle", "talk": "talk", "think": "idle",
        "point": "talk", "sneak": "sneak", "walk": "idle", "run": "idle",
        "crouch": "crouch", "hop": "hop", "jump": "hop",
        "startle": "shake", "talk_excited": "talk", "clap": "kabil",
        "shrug": "idle", "nod": "idle", "shake_head": "shake",
        "bow": "crouch", "eat": "talk", "laugh": "laugh", "sad": "idle",
        "angry": "fist", "scared": "shake", "sleep": "idle",
        "dance": "kabil", "spin": "hop", "fall": "fall", "sit": "crouch",
        "throw": "talk", "kick": "hop"}


# (arif, puchu) expression per beat; speaker mouth cycles talk/talk2
FACES = [
    ("happy", "neutral"), ("confused", "neutral"),  # v7 Puchu no tense grin
    ("happy", "neutral"), ("happy", "happy"),
    ("confused", "happy"), ("shocked", "shocked"),
    ("laugh", "laugh"), ("sad", "neutral"),
    ("sad", "sad"), ("laugh", "laugh"),
    ("sad", "sad"), ("shocked", "sleep"),  # v7 Puchu angry teeth removed
    ("happy", "laugh"), ("wince", "shocked"),
    ("happy", "happy"), ("laugh", "laugh"),
    ("happy", "happy"), ("happy", "happy"),
    ("happy", "laugh"), ("happy", "sleep"),
]
KEEP = {"shocked", "wince", "sleep", "sad", "angry"}


def face_segments(char_idx, speaker_idx):
    """Blink first (wins), then neutral lead-in -> reaction/talk ->
    neutral lead-out. v3 expression timing: Puchu (and Arif) never
    snap straight into a big face or hold it statue-like to the cut;
    listener rests neutral ~0.8s before reacting."""
    segs = []
    t = 1.3 + char_idx * 1.45
    while t < 59.5:
        beat = int(t // DUR)
        if FACES[beat][char_idx] not in ("sleep", "shocked", "wince"):
            segs.append({"expr": "blink", "start": round(t, 2),
                         "end": round(t + 0.16, 2)})
        t += 2.3  # v4: blink breaks holds more often
    for i, (bid, spk, *_rest) in enumerate(B):
        start = i * DUR
        expr = FACES[i][char_idx]
        is_speaker = (spk == "arif") == (char_idx == 0)
        if expr in ("sleep", "shocked", "wince"):
            lead = 0.15
        elif is_speaker:
            lead = 0.35
        else:
            lead = 0.8  # listener neutral, then reaction lands
        # v5: Puchu soft omega mouth from the very start — longer
        # neutral (soft mouth) lead-in on early beats, no toothy grin
        if char_idx == 1 and i < 3 and expr not in ("sleep",):
            lead = max(lead, 1.1)
        tail = 0.35 if expr not in ("sleep",) else 0.0
        if lead:
            segs.append({"expr": "neutral", "start": start,
                         "end": start + lead})
        body_start = start + lead
        body_end = min(start + DUR - tail, start + 2.4) if is_speaker else start + DUR - tail  # Phase3 mouth gating
        if is_speaker and expr not in KEEP:
            segs.append({"expr": expr, "start": body_start,
                         "end": body_start + 0.4})
            tt, k = body_start + 0.4, 0
            while tt < body_end - 0.3:
                # v6: mid-beat neutral breath breaks talk-face hold
                e = "neutral" if abs(tt - (start + 1.6)) < 0.15 else (
                    "talk" if k % 2 == 0 else "talk2")
                segs.append({"expr": e,
                             "start": round(tt, 2),
                             "end": round(min(tt + 0.3, body_end - 0.3), 2)})
                tt += 0.3
                k += 1
            segs.append({"expr": expr, "start": round(body_end - 0.3, 2),
                         "end": body_end})
        else:
            # v5: expression holds capped 1.0-1.25s, then neutral
            # transition, then shorter echo — no statue face 3s
            cap = 1.6 if expr in ("wince", "shocked") else (0.45 if expr in ("sad", "angry") else (1.0 if char_idx == 1 else 1.25))  # v9 frown cap 0.45s
            hold_end = min(body_end, body_start + cap)
            segs.append({"expr": expr, "start": body_start,
                         "end": hold_end})
            if body_end - hold_end > 0.45:
                # v6 mid-beat change: expr -> neutral -> ALT expr
                # (Puchu alt is soft/neutral-led, never toothy hold)
                alt = {"happy": "laugh", "laugh": "happy",
                       "confused": "happy", "sad": "neutral",
                       "angry": "confused", "neutral": "happy"}.get(
                           expr, "neutral")
                if expr in ("sad", "angry"):
                    alt = "neutral"  # v9 frown -> neutral both, no confused echo
                elif expr in KEEP:
                    alt = expr  # neutral breath, then same emotion echo
                elif char_idx == 1:
                    alt = "neutral"  # v6 Puchu soft omega mid-beat
                segs.append({"expr": "neutral", "start": hold_end,
                             "end": hold_end + 0.30})
                segs.append({"expr": alt, "start": hold_end + 0.30,
                             "end": min(body_end, hold_end + 0.85)})
                if body_end > hold_end + 0.85:
                    # v8: frown never echoes back after the split
                    segs.append({"expr": "neutral" if expr in ("sad", "angry") else expr,
                                 "start": hold_end + 0.85,
                                 "end": body_end})
        if tail:
            segs.append({"expr": "neutral", "start": body_end,
                         "end": start + DUR})
    return segs

def main():
    motions = json.load(open(os.path.join(
        CARTOON, "synfig", "motions.json")))["motions"]
    used = {m for b in B for m in (b[4], b[5])}
    assert used == set(motions), (
        f"motion coverage gap: missing={set(motions)-used} "
        f"extra={used-set(motions)}")
    assert len(B) * DUR == 60.0

    beats, arif_segs, puchu_segs = [], [], []
    for i, (bid, spk, intent, emo, am, pm, line, o) in enumerate(B):
        start = i * DUR
        other = "puchu" if spk == "arif" else "arif"
        beat = {
            "id": bid, "dur": DUR, "actor": spk, "intent": intent,
            "emotion": {"primary": emo, "intensity": 0.85},
            "body": {"action": ANIM[am if spk == "arif" else pm],
                     "energy": 0.85,
                     "facing": "right" if spk == "arif" else "left"},
            "upper": {"gesture": o.get("gesture", "none"),
                      "intensity": 0.85},
            "head": {"tiltDeg": 4 if i % 2 else -4, "lookAt": other,
                      "lookTarget": {"actor": other, "kind": "actor"}},
            "face": {"brow": "raised" if emo in
                     ("excited", "shocked", "scared") else "neutral",
                     "mouth": "grin" if emo in ("happy", "laughing")
                     else "auto"},
            "eyes": {"gaze": "listener",
                     "eyelids": "wide" if emo in ("shocked", "scared")
                     else "open", "blink": "normal"},
            "listener": {"actor": other,
                         "reaction": o.get("reaction", "nod"),
                         "delaySec": 1.0, "intensity": 0.8},
            "dialogue": {"speaker": spk, "text": line,
                         "files": [f"pilot-{i+1:02d}.wav"],
                         "dur": 2.4, "index": i},
            # Phase 3 camera staging: real cuts wide/medium/closeup/
            # pan/shake, centred on the acting focus (Arif x~580,
            # Puchu x~940 after chase; 430/830 before)
            "camera": CAMERA_PLAN[i],
            "synfig": {"mode": "replace-actors", "startFrom": start,
                       "sequence": {
                           "pattern":
                           "clips/pilot-synfig/frame-{frame}.png",
                           "fps": 24, "frames": 1440, "startFrame": 1,
                           "loop": False},
                       "x": 640, "y": 360, "w": 1280, "h": 720},
        }
        if "bg" in o:
            beat["bg"] = o["bg"]
        if "fx" in o:
            beat["fx"] = o["fx"]
        if "hook" in o:
            beat["hook"] = o["hook"]
        beat["props"] = FG_PROPS + o.get("props", [])
        beats.append(beat)
        for segs, motion, dxk, pk in (
                (arif_segs, am, "arifDx", "arifParams"),
                (puchu_segs, pm, "puchuDx", "puchuParams")):
            seg = {"motion": motion, "start": start, "end": start + DUR,
                   "params": {"intensity": 0.92, **o.get(pk, {})}}
            prev_dx = segs[-1]["dx_to"] if segs else 0.0
            seg["dx_from"] = prev_dx
            seg["dx_to"] = float(o.get(dxk, prev_dx))
            segs.append(seg)

    acting = {"version": 1, "fps": 24, "width": 1280, "height": 720,
              "bg": "bg-uthan-new",
              "cast": {
                  "arif": {"img": "arif-front", "x": 430, "y": 650,
                           "h": 460},
                  "puchu": {"img": "puchu-front", "x": 830, "y": 655,
                            "h": 280}},
              "beats": beats}
    scene = {"name": "pilot-synfig-v16", "timeline": "baked-v16", "width": 1280, "height": 720,
             "fps": 24, "duration": 60, "blend": 0.22,
             "actors": [
                 {"char": "arif", "x": 430, "y": 650, "height": 460,
                  "z": 1, "parts": "v2", "face": face_segments(0, 0), "look_target": {"actor": 1}, "speaking": [[i * DUR, i * DUR + 2.4] for i, b in enumerate(B) if b[1] == "arif"],
                  # v8 3/4 head turn toward Puchu (right), chase
                  # forward, fall turns away, outro back to camera
                  "head_turn": [[0, 0.68], [9, 0.78], [12, 0.68],
                                [39, -0.3], [42, 0.68], [57, 0.2],
                                [60, 0.0]],
                  "segments": arif_segs},
                 {"char": "puchu", "x": 830, "y": 655, "height": 300,
                  "z": 0, "mirror": True, "parts": "v2", "look_target": {"actor": 0}, "speaking": [[i * DUR, i * DUR + 2.4] for i, b in enumerate(B) if b[1] == "puchu"],
                  "face": face_segments(1, 1),
                  "head_turn": [[0, -0.68], [9, -0.78], [12, -0.68],
                                [36, 0.3], [39, -0.68], [57, -0.2],
                                [60, 0.0]],
                  "segments": puchu_segs}],
             "props": [
                 {"file": "assets-library/props/prop-contact-shadow.png",
                  "desc": "shadow-arif", "x": 430, "y": 656,
                  "w": 300, "h": 54, "z": -1, "follow_actor": 0},
                 {"file": "assets-library/props/prop-contact-shadow.png",
                  "desc": "shadow-puchu", "x": 830, "y": 660,
                  "w": 240, "h": 44, "z": -1, "follow_actor": 1},
                 # stone v3: arc from ground into hand (handoff),
                 # held, then tossed in an arc to Puchu, bounce+roll
                 # to rest — never pops in/out or drops stiffly
                 {"file": "assets-library/props/prop-contact-shadow.png",
                  "desc": "shadow-stone", "x": 640, "y": 656,
                  "w": 96, "h": 22, "z": -1, "follow_prop": 3,
                  "ground": 656},
                 {"file": "assets-library/props/prop-stone.png",
                  "desc": "stone", "x": 640, "y": 640, "w": 74, "h": 56,
                  "z": 5, "visible": [15.55, 60.0], "parabolic": True,
                  "lifecycle": [[0, "hidden"], [15.55, "trajectory"], [17.55, "attached"], [21.55, "trajectory"], [24.4, "resting"]],
                  # v10 staging: Arif x~580, Puchu x~940 after chase
                  "path": [[15.55, -70, 644], [16.05, 180, 644], [16.45, 410, 643], [16.8, 600, 642], [17.15, 742, 566],
                           [17.55, 772, 522], [21.55, 775, 517],
                           [21.85, 830, 452], [22.15, 882, 522],
                           [22.45, 916, 592], [22.7, 934, 638],
                           [22.95, 962, 596], [23.25, 984, 644],
                           [23.7, 1004, 648], [24.4, 1012, 648]],
                  "spin": [[15.55, 0], [17.55, -70], [21.55, -70],
                           [22.7, 160], [23.7, 300], [24.4, 330]],
                  "attach": {"actor": 0, "joint": "handR", "dx": 12,
                             "dy": 38, "from": 17.55, "to": 21.55}},
                 # biscuit jar v3: fully offscreen slide with tilt
                 # and settle, no edge pop
                 {"file": "assets-library/props/prop-contact-shadow.png",
                  "desc": "shadow-jar", "x": 1080, "y": 660,
                  "w": 150, "h": 28, "z": -1, "follow_prop": 5,
                  "ground": 660},
                 # v4: slide fully VISIBLE on-screen over 12 frames
                 # (26.50->27.00s, x 1252->1082), settle wobble, then
                 # STAYS in scene to the end (no pop-out/vanish)
                 {"file": "assets-library/props/prop-biscuit-jar.png",
                  "desc": "biscuit-jar", "x": 1082, "y": 637,
                  "w": 104, "h": 150, "z": 5, "visible": [26.3, 60.0],
                  "lifecycle": [[0, "hidden"], [26.3, "trajectory"], [27.5, "resting"]],
                  "path": [[26.3, 1370, 640], [26.55, 1265, 640], [26.7, 1206, 636],
                           [26.82, 1158, 638], [26.92, 1112, 641],
                           [27.0, 1082, 643], [27.17, 1074, 640],
                           [27.33, 1084, 637], [27.5, 1082, 637],
                           [39.0, 1082, 637], [39.4, 1086, 638],
                           [39.8, 1082, 637], [60.0, 1082, 637]],
                  "spin": [[26.3, -6], [26.5, -6], [26.75, -4], [27.0, 3],
                           [27.17, -2], [27.33, 1], [27.5, 0],
                           [39.0, 0], [39.4, 2], [39.8, 0], [60.0, 0]]},
                 # ball v3: hidden whole search, rolls/bounces in
                 # after fall, arcs to Puchu on throw, bounce+roll
                 # to rest and stays (continuity to the end)
                 {"file": "assets-library/props/prop-contact-shadow.png",
                  "desc": "shadow-ball", "x": 770, "y": 660,
                  "w": 92, "h": 22, "z": -1, "follow_prop": 7,
                  "ground": 660},
                 {"file": "assets-library/props/prop-red-ball.png",
                  "desc": "red-ball", "x": 985, "y": 648, "w": 64,
                  "h": 64, "z": 5, "visible": [38.6, 60.0],
                  "lifecycle": [[0, "hidden"], [38.6, "trajectory"], [45.8, "resting"]],
                  "parabolic": True,
                  # v10 NO FLICKER: ball fully INVISIBLE (amount 0,
                  # x1360 offscreen) until entry at 38.6s, then one
                  # continuous monotonic bounce-in, amount stays 1,
                  # x never reverses until it lands 42.55s.
                  "path": [[38.6, 1360, 600], [39.1, 1295, 648],
                           [39.6, 1230, 505], [40.1, 1165, 648],
                           [40.55, 1100, 545], [41.0, 1040, 648],
                           [41.45, 985, 580], [41.85, 935, 648],
                           [42.2, 890, 610], [42.55, 850, 648],
                           [43.0, 895, 552], [43.5, 940, 590],
                           [43.9, 970, 646],
                           [44.4, 990, 606], [44.95, 998, 648],
                           [45.8, 1005, 648], [48.0, 1005, 648],
                           [48.5, 1005, 622], [49.0, 1005, 648],
                           [51.0, 1005, 648], [51.5, 1005, 626],
                           [52.0, 1005, 648], [60.0, 1005, 648]],
                  "spin": [[38.6, 0], [42.55, -360], [43.5, -80],
                           [44.95, 60], [45.8, 110], [60.0, 110]]},
                 # v10 elbow/hand contact shadows under planted
                 # fall hands (ground plane, follow hand joints)
                 {"file": "assets-library/props/prop-contact-shadow.png",
                  "desc": "shadow-handL", "x": 340, "y": 662,
                  "w": 150, "h": 34, "z": -1, "visible": [40.1, 42.1],
                  "follow_joint": {"actor": 0, "joint": "handL",
                                   "ground": 662}},
                 {"file": "assets-library/props/prop-contact-shadow.png",
                  "desc": "shadow-handR", "x": 560, "y": 662,
                  "w": 150, "h": 34, "z": -1, "visible": [40.1, 42.1],
                  "follow_joint": {"actor": 0, "joint": "handR",
                                   "ground": 662}}]}
    out = os.path.join(CARTOON, "episodes", "pilot-synfig")
    json.dump(acting, open(os.path.join(out, "pilot.acting.json"), "w"),
              ensure_ascii=False, indent=1)
    json.dump(scene, open(os.path.join(out, "pilot.scene.json"), "w"),
              ensure_ascii=False, indent=1)
    eng = os.path.join(CARTOON, "engine", "episodes", "pilot-synfig")
    os.makedirs(eng, exist_ok=True)
    json.dump({"fps": 30, "envelopes": {}},
              open(os.path.join(eng, "envelopes.json"), "w"))
    import sys; sys.path.insert(0, CARTOON)
    from synfig.generate import Scene as _Scene
    _sc = _Scene(scene); _sc.to_sif()  # validates lifecycle/springs bake
    json.dump(_sc.baked.to_json(),
              open(os.path.join(out, "pilot.timeline.json"), "w"))
    print(f"beats={len(beats)} dur={len(beats)*DUR}s "
          f"motions_used={len(used)}/30")


if __name__ == "__main__":
    main()
