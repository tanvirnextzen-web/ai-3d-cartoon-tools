#!/usr/bin/env python3
"""Blueprint 5.3 pilot: re-render yt03 story through the completed engine.

Same audio/timing (no new TTS available in this run) but with every new
blueprint asset wired in, so yt03 vs yt04-pilot stills prove the fixes:
- Rasel TRUE expression poses (candidates/poses, not FX-overlay fake)
- mouthless base + per-pose mouthAnchor for speaking actors (no double mouth)
- 3-frame walkFrames for arif/rasel/karim-chacha (karim cameo in outro)
- prop handAnchor binding (bat in Arif's hand, ball at Rasel/Puchu paw)
- groundY contact shadow baseline + safe-margin x clamp 10%-90%
Output: engine/episodes/yt04/shot-list.json (+ envelopes copied from yt03)
"""
import copy, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
anchors = json.loads((ROOT / "assets-library/characters/anchors.json").read_text())["poses"]
data = json.loads((ROOT / "engine/episodes/yt03/shot-list.json").read_text())
data = copy.deepcopy(data)

WALK = {c: [f"candidates/poses/{c}-walk-{i}.png" for i in (1, 2, 3)]
        for c in ("arif", "rasel", "karim-chacha")}
EMOTIONS = {"angry", "confused", "happy", "laughing", "shocked", "teasing", "worried"}

def char(img):
    return "karim-chacha" if img.startswith("karim") else img.split("-")[0]

for shot in data["shots"]:
    for a in shot["actors"]:
        a["groundY"] = a.get("groundY", 650)
        a["x"] = max(128, min(1152, a["x"]))  # safe margin 10%-90% of 1280
        c, emo = char(a["img"]), a.get("emotion")
        pose = f"{c}-{emo}" if emo in EMOTIONS else None
        if c == "rasel" and pose and pose in anchors:
            a["expressionImg"] = f"candidates/poses/{pose}.png"
        if a.get("speaking") and pose and pose in anchors:  # P1 inpaint: puchu white blob fixed
            # mouthless base + anchored phoneme sprite = single mouth
            a.pop("expressionImg", None)
            a["mouthless"] = True
            a["pose"] = pose
            an = anchors[pose]
            a["mouthAnchor"] = {"mouthX": an["mouthX"], "mouthY": an["mouthY"],
                                "scale": an["scale"], "rot": an["rot"]}
            a["eyeAnchor"] = {"eyeX": an["eyeX"], "eyeY": an["eyeY"]}
            # CSS phoneme mouth on mouthless base (sprite pack reads as
            # a teeth rectangle at this scale; verified on stills)
        if pose and pose in anchors and "eyeAnchor" not in a:
            a["eyeAnchor"] = {"eyeX": anchors[pose]["eyeX"], "eyeY": anchors[pose]["eyeY"]}
        if a.get("emotion") == "idle" and c in ("arif", "rasel"):
            a.pop("expressionImg", None)  # front pose -> eyes_closed blink sprite
    # hand-anchor floating props to their owner actor
    for pr in shot["props"]:
        img = pr["img"]
        owner = None
        if "cricket-bat" in img:
            owner = next((i for i, a in enumerate(shot["actors"])
                          if char(a["img"]) == "arif"), None)
            hand = {"handX": 0.85, "handY": 0.55, "offsetX": 12, "offsetY": -35, "rot": -25}
        elif "red-ball" in img or "white-ball" in img:
            owner = next((i for i, a in enumerate(shot["actors"])
                          if char(a["img"]) in ("rasel", "puchu")), None)
            hand = {"handX": 0.88, "handY": 0.52, "offsetX": 4, "offsetY": 4, "rot": 0}
        if owner is not None and pr.get("layer") != "fg":
            pr["h"] = min(pr["h"], 150) if "cricket-bat" in img else pr["h"]
            pr["handAnchor"] = {"actorIndex": owner, **hand}
            pr.pop("anim", None)

# Walk-cycle proof: Arif walks in on the intro, Rasel walks across shot 5.
s0 = data["shots"][0]["actors"][0]
s0.update(anim="walk:560", x=220, walkFrames=WALK["arif"])
s0.pop("expressionImg", None)
rasel5 = next(a for a in data["shots"][5]["actors"] if char(a["img"]) == "rasel")
rasel5.update(anim=f"walk:{rasel5['x'] - 260}", walkFrames=WALK["rasel"])
rasel5.pop("expressionImg", None)
# Karim Chacha cameo walk in outro (proves his walk frames + expression).
data["shots"][26]["actors"].append({
    "img": "karim-chacha-front", "x": 180, "y": 650, "h": 470,
    "anim": "walk:420", "emotion": "happy", "speaking": False, "flip": 0,
    "groundY": 650, "walkFrames": WALK["karim-chacha"],
})

for shot in data["shots"]:
    if any(str(a.get("anim", "")).startswith("jump:") for a in shot["actors"]):
        shot["camera"] = {"preset": "wide", "cx": shot["camera"].get("cx", 640), "cy": 360}
out = ROOT / "engine/episodes/yt04"
out.mkdir(parents=True, exist_ok=True)
(out / "shot-list.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
shutil.copy(ROOT / "engine/episodes/yt03/envelopes.json", out / "envelopes.json")
print(f"yt04 pilot shot-list: {len(data['shots'])} shots, {data['totalDur']}s -> {out}")
