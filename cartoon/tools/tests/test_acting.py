"""Acting beats: validator, compiler -> shot timeline, schema sync,
Synfig/videoClip shot-list validation, CLI. No rendering."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from conftest import CARTOON_DIR, TOOLS_DIR

sys.path.insert(0, str(TOOLS_DIR))
import acting  # noqa: E402


def beats(**over):
    data = {
        "version": 1, "fps": 24, "width": 1280, "height": 720,
        "bg": "bg-uthan",
        "cast": {
            "arif": {"img": "arif-front", "x": 420, "y": 650, "h": 460,
                     "expressionTemplate":
                         "expressions/{actor}-{emotion}.png"},
            "puchu": {"img": "puchu-front", "x": 800, "y": 650, "h": 280,
                      "bodyRig": True, "pose": "puchu-front"},
        },
        "beats": [{
            "id": "boast", "dur": 2.4, "actor": "puchu", "intent": "boast",
            "emotion": {"primary": "confident", "intensity": 0.8},
            "body": {"action": "kabil", "posture": "puffed",
                     "facing": "left", "energy": 0.8},
            "upper": {"gesture": "hands-on-hips"},
            "head": {"tiltDeg": -8, "lookAt": "arif"},
            "face": {"brow": "raised", "mouth": "grin"},
            "eyes": {"gaze": "listener", "eyelids": "half"},
            "listener": {"actor": "arif", "reaction": "confused",
                         "delaySec": 1.2},
            "dialogue": {"speaker": "puchu", "text": "আমি সব পারি!",
                         "files": ["001_puchu.wav"], "dur": 1.6},
        }],
    }
    data.update(over)
    return data


# ------------------------------------------------------------- validator
def test_valid_beats_pass():
    rep = acting.validate_acting(beats())
    assert rep.errors == [], rep.errors


@pytest.mark.parametrize("mutate,frag", [
    (lambda d: d.update(version=2), "version"),
    (lambda d: d.pop("bg"), "bg"),
    (lambda d: d["beats"][0].update(intent="dance"), "intent"),
    (lambda d: d["beats"][0]["emotion"].update(primary="meh"), "primary"),
    (lambda d: d["beats"][0]["emotion"].update(intensity=2), "intensity"),
    (lambda d: d["beats"][0].update(actor="ghost"), "not in cast"),
    (lambda d: d["beats"][0]["body"].update(action="fly"), "action"),
    (lambda d: d["beats"][0]["body"].update(action="walk"), "toX"),
    (lambda d: d["beats"][0]["upper"].update(gesture="wave-hard"),
     "gesture"),
    (lambda d: d["beats"][0]["head"].update(tiltDeg=90), "tiltDeg"),
    (lambda d: d["beats"][0]["face"].update(brow="up"), "brow"),
    (lambda d: d["beats"][0]["eyes"].update(gaze="soul"), "gaze"),
    (lambda d: d["beats"][0]["listener"].update(actor="puchu"),
     "differ"),
    (lambda d: d["beats"][0]["listener"].update(delaySec=2.4),
     "delaySec"),
    (lambda d: d["beats"][0]["listener"].update(reaction="meh"),
     "reaction"),
    (lambda d: d["beats"][0]["dialogue"].update(dur=9), "exceeds"),
    (lambda d: d["beats"].append(copy.deepcopy(d["beats"][0])),
     "duplicate"),
    (lambda d: d["beats"][0].update(synfig={"mode": "overlay"}),
     "exactly one"),
    (lambda d: d["beats"][0].update(
        synfig={"sequence": {"pattern": "clips/x.png"}}), "placeholder"),
    (lambda d: d["beats"][0].update(
        synfig={"sequence": {"pattern": "clips/f-{frame}.png"}},
        videoClip={"src": "clips/x.mp4"}), "mutually exclusive"),
])
def test_validator_catches(mutate, frag):
    data = beats()
    mutate(data)
    rep = acting.validate_acting(data)
    assert any(frag in e for e in rep.errors), rep.errors


def test_long_beat_and_underread_face_warn_not_error():
    data = beats()
    data["beats"][0]["dur"] = 9
    data["beats"][0]["emotion"]["intensity"] = 0.95
    data["beats"][0]["eyes"]["eyelids"] = "open"
    rep = acting.validate_acting(data)
    assert rep.errors == []
    assert len(rep.warnings) == 2


def test_schema_enums_match_python():
    schema = json.loads((CARTOON_DIR / "acting"
                         / "acting-beats.schema.json")
                        .read_text(encoding="utf-8"))
    beat = schema["properties"]["beats"]["items"]["properties"]
    assert set(beat["intent"]["enum"]) == acting.INTENTS
    assert set(beat["emotion"]["properties"]["primary"]["enum"]) \
        == acting.EMOTIONS
    assert set(beat["body"]["properties"]["action"]["enum"]) \
        == acting.BODY_ACTIONS
    assert set(beat["upper"]["properties"]["gesture"]["enum"]) \
        == acting.GESTURES
    assert set(beat["listener"]["properties"]["reaction"]["enum"]) \
        == acting.REACTIONS
    assert set(beat["synfig"]["properties"]["mode"]["enum"]) \
        == acting.SYNFIG_MODES


def test_example_file_valid_and_compiles():
    data = json.loads((CARTOON_DIR / "acting" / "example.acting.json")
                      .read_text(encoding="utf-8"))
    assert acting.validate_acting(data).errors == []
    shot_data = acting.compile_acting(data)
    assert shot_data["totalDur"] == pytest.approx(
        sum(b["dur"] for b in data["beats"]))
    assert any(s.get("synfig") for s in shot_data["shots"])


# -------------------------------------------------------------- compiler
def test_listener_delay_splits_and_dialogue_continues():
    shots = acting.compile_acting(beats())["shots"]
    assert [(s["start"], s["dur"]) for s in shots] == [(0.0, 1.2),
                                                       (1.2, 1.2)]
    arif = [next(a for a in s["actors"] if a["img"] == "arif-front")
            for s in shots]
    assert arif[0]["anim"] == "idle"          # not yet reacted
    assert arif[1]["anim"] == "shake"         # confused reaction
    assert arif[1]["emotion"] == "confused"
    assert shots[0]["dialogue"]["continues"] is True
    assert shots[1]["dialogue"]["startOffset"] == 1.2
    assert shots[1]["dialogue"]["dur"] == 1.6  # full line, not remainder


def test_primary_acting_lowered():
    shot = acting.compile_acting(beats())["shots"][0]
    puchu = next(a for a in shot["actors"] if a["img"] == "puchu-front")
    assert puchu["anim"] == "kabil" and puchu["speaking"] is True
    assert puchu["emotion"] == "confident" and puchu["flip"] == 1
    # bodyRig cast member gets gesture+posture+head as joint angles
    assert puchu["bodyRig"] is True
    assert puchu["bodyPose"]["head"] == -8
    assert puchu["bodyPose"]["body"] == -4    # puffed lean
    assert puchu["acting"]["intent"] == "boast"
    assert puchu["acting"]["eyes"]["gaze"] == "listener"
    assert shot["beatId"] == "boast"
    assert shot["camera"]["preset"] == "medium"
    assert shot["camera"]["cx"] == 800        # centred on primary


def test_intent_camera_and_emotion_fx_defaults():
    data = beats()
    data["beats"][0].update(intent="punchline", listener=None)
    data["beats"][0]["emotion"] = {"primary": "laughing"}
    shot = acting.compile_acting(data)["shots"][0]
    assert shot["camera"]["preset"] == "closeup"
    assert shot["fx"] == ["sparkle"]
    data["beats"][0]["fx"] = []               # explicit none wins
    assert acting.compile_acting(data)["shots"][0]["fx"] == []


def test_position_continuity_and_walk_split_no_teleport():
    data = beats()
    data["beats"][0].update(
        body={"action": "run", "toX": 1000}, listener={
            "actor": "arif", "reaction": "gasp", "delaySec": 1.2})
    data["beats"].append({
        "id": "next", "dur": 1.0, "actor": "puchu", "intent": "react",
        "emotion": {"primary": "happy"}, "listener": None})
    shots = acting.compile_acting(data)["shots"]
    puchu = [next(a for a in s["actors"] if a["img"] == "puchu-front")
             for s in shots]
    assert puchu[0]["x"] == 800 and puchu[0]["anim"] == "run:1000"
    assert puchu[1]["x"] == 900               # mid-travel at split
    assert puchu[2]["x"] == 1000              # continuity into next beat
    assert shots[2]["start"] == 2.4


def test_synfig_and_videoclip_passthrough_with_split_offset():
    data = beats()
    data["beats"][0]["synfig"] = {
        "mode": "overlay",
        "sequence": {"pattern": "clips/x/frame-{frame}.png",
                     "fps": 24, "frames": 58, "startFrame": 1},
        "x": 640, "y": 360, "w": 1280, "h": 720}
    shots = acting.compile_acting(data)["shots"]
    assert shots[0]["synfig"]["mode"] == "overlay"
    assert "startFrom" not in shots[0]["synfig"]
    assert shots[1]["synfig"]["startFrom"] == 1.2  # clock continues

    data = beats()
    data["beats"][0]["videoClip"] = {"src": "clips/x.mp4"}
    shot = acting.compile_acting(data)["shots"][0]
    assert shot["videoClip"]["applyCamera"] is True


def test_compile_rejects_invalid():
    data = beats()
    data["beats"][0]["intent"] = "dance"
    with pytest.raises(ValueError, match="intent"):
        acting.compile_acting(data)


def test_compiled_timeline_is_contiguous():
    data = json.loads((CARTOON_DIR / "acting" / "example.acting.json")
                      .read_text(encoding="utf-8"))
    sd = acting.compile_acting(data)
    t = 0.0
    for s in sd["shots"]:
        assert s["start"] == pytest.approx(t)
        t += s["dur"]
    assert sd["totalDur"] == pytest.approx(t)


# ------------------------------------------- shot-list validator (synfig)
def _validate_mod():
    spec = importlib.util.spec_from_file_location(
        "validate_shotlist_acting", TOOLS_DIR / "validate-shotlist.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_shotlist_validator_synfig_frames(assets, shotlist):
    mod = _validate_mod()
    shotlist["shots"][0]["synfig"] = {
        "mode": "overlay",
        "sequence": {"pattern": "clips/x/frame-{frame}.png",
                     "frames": 3, "startFrame": 1}}
    rep = mod.validate(shotlist, assets, None)
    assert any("first frame" in e for e in rep.errors)
    for n in (1, 3):
        f = assets / "clips" / "x" / f"frame-{n:04d}.png"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.touch()
    rep = mod.validate(shotlist, assets, None)
    assert not any("synfig" in e for e in rep.errors), rep.errors


def test_shotlist_validator_videoclip_and_bad_synfig(assets, shotlist):
    mod = _validate_mod()
    shotlist["shots"][0]["videoClip"] = {"src": "clips/missing.mp4",
                                         "applyCamera": "yes"}
    shotlist["shots"][1]["synfig"] = {"mode": "sideways",
                                      "sequence": {"pattern": "x.png"}}
    rep = mod.validate(shotlist, assets, None)
    assert any("videoClip clips/missing.mp4 missing" in e
               for e in rep.errors)
    assert any("applyCamera" in e for e in rep.errors)
    assert any("mode" in e for e in rep.errors)


def test_shotlist_validator_dialogue_continues(assets, shotlist):
    mod = _validate_mod()
    shotlist["shots"][0]["dialogue"].update(dur=5.0, continues=True)
    rep = mod.validate(shotlist, assets, None)
    assert not any("exceeds" in e for e in rep.errors), rep.errors
    shotlist["shots"][0]["dialogue"].pop("continues")
    rep = mod.validate(shotlist, assets, None)
    assert any("exceeds" in e for e in rep.errors)


# ------------------------------------------------------------------- CLI
def test_cli_validate_and_compile(cli, tmp_path):
    src = tmp_path / "ep.acting.json"
    src.write_text(json.dumps(beats(), ensure_ascii=False),
                   encoding="utf-8")
    r = cli("validate-acting.py", src)
    assert r.returncode == 0 and "PASS" in r.stdout
    out = tmp_path / "shot-list.json"
    r = cli("compile-acting.py", src, "-o", out)
    assert r.returncode == 0, r.stderr
    sd = json.loads(out.read_text(encoding="utf-8"))
    assert sd["totalDur"] == 2.4 and len(sd["shots"]) == 2
    # invalid input fails both, writes nothing new
    bad = beats()
    bad["beats"][0]["intent"] = "dance"
    src.write_text(json.dumps(bad), encoding="utf-8")
    assert cli("validate-acting.py", src).returncode == 1
    assert cli("compile-acting.py", src, "-o", out).returncode == 1
