"""Deform-rig actors (synfig/deform_actor.py) through synfig.generate.

Library/structure tests need the locked art (assets-library PNGs are
not in git); render test also needs SYNFIG_BIN.
"""
import copy
import json
import os
import shutil
import subprocess
import xml.dom.minidom
from pathlib import Path

import pytest
from PIL import Image

from synfig import deform_actor as da
from synfig.generate import Scene

CARTOON = Path(__file__).resolve().parents[2]
SCENE = CARTOON / "episodes" / "deform-test" / "scene.json"
SYNFIG = os.environ.get("SYNFIG_BIN") or shutil.which("synfig")

RIGS = da.load_rigs()
SOURCES = [da.ASSETS / d["source"] for c, r in RIGS.items()
           if not c.startswith("_") for d in r["drawings"].values()]
needs_art = pytest.mark.skipif(not all(p.exists() for p in SOURCES),
                               reason="locked art not on this machine")


def _spec():
    return json.loads(SCENE.read_text(encoding="utf-8"))


def test_keyed_hold_and_ease():
    keys = [[1, 0], [2, 10], [3, 10], [4, 0, "back"]]
    assert da.keyed(keys, 0) == 0 and da.keyed(keys, 2.5) == 10
    assert da.keyed(keys, 1.5) == pytest.approx(5)
    # ease_back overshoots past the target before settling
    assert min(da.keyed(keys, 3 + u / 20) for u in range(21)) < -0.1
    assert da.keyed(keys, 9) == 0


@needs_art
def test_rig_library_consistent():
    for char, rig in RIGS.items():
        if char.startswith("_"):
            continue
        assert rig["default"] in rig["drawings"]
        for key, d in rig["drawings"].items():
            w, h = Image.open(da.ASSETS / d["source"]).size
            assert 0 <= d["feet"][0] <= w and 0 <= d["feet"][1] <= h + 5
            for name, (parent, a, b, rad, tip) in d["bones"].items():
                assert parent is None or parent in d["bones"], (key, name)
                assert rad > 0 and tip > 0
            for bone in d.get("limits", {}):
                assert bone in d["bones"]
            for x0, y0, x1, y1 in d.get("blink_eyes", []):
                assert 0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h


@needs_art
def test_bone_capsules_cover_all_art():
    """Pixels outside every bone capsule are dropped by Synfig."""
    for char, rig in RIGS.items():
        if char.startswith("_"):
            continue
        for key, d in rig["drawings"].items():
            art, _sil = da.ensure_drawing(char, key)
            im = Image.open(art)
            a = im.getchannel("A").resize((im.width // 4, im.height // 4))
            caps = list(d["bones"].values())
            missed = 0
            for y in range(a.height):
                for x in range(a.width):
                    if a.getpixel((x, y)) < 128:
                        continue
                    px, py = x * 4 + 2, y * 4 + 2
                    if not any(_in_capsule(px, py, c) for c in caps):
                        missed += 1
            assert missed == 0, (char, key, missed)


def _in_capsule(px, py, cap):
    _p, (ax, ay), (bx, by), r0, r1 = cap
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy)
                     / (vx * vx + vy * vy or 1)))
    r = r0 + (r1 - r0) * t
    return (px - ax - vx * t) ** 2 + (py - ay - vy * t) ** 2 <= r * r


@needs_art
def test_scene_sif_structure():
    sif = Scene(_spec()).to_sif(step=0.25)
    xml.dom.minidom.parseString(sif)
    # per actor: drawing switch + ground cast-shadow switch
    assert sif.count('type="switch"') == 4
    # every used drawing contributes rest+pose bones
    want = 0
    for a in _spec()["actors"]:
        used = {k for _t, k in a["poses"]}
        want += sum(2 * len(RIGS[a["char"]]["drawings"][k]["bones"])
                    for k in used)
    import re
    assert len(re.findall(r'<bone type="bone_object" guid="[0-9A-F]+"><name>', sif)) == want
    assert "happy" in sif and "confused" in sif and "angry" in sif


@needs_art
def test_limits_clamp_arm():
    spec = _spec()
    arif = spec["actors"][0]
    arif["bone_keys"]["armR"] = [[0, 40], [8, 40]]
    actor = da.DeformActor(Scene(spec), arif, 0)
    lo, hi = RIGS["arif"]["drawings"]["front"]["limits"]["armR"]
    assert actor.bone_delta("front", "armR", 3.0) <= hi


@needs_art
def test_mirror_flips_cast_shadow():
    spec = _spec()
    plain = Scene(copy.deepcopy(spec)).to_sif(step=1.0)
    spec["actors"][1]["mirror"] = True
    mirrored = Scene(spec).to_sif(step=1.0)
    assert 'desc="front-silrot"' in plain
    assert plain.count('<angle value="-68"/>') != \
        mirrored.count('<angle value="-68"/>')


@needs_art
@pytest.mark.skipif(not SYNFIG, reason="no synfig CLI")
def test_render_actors_visible_no_holes(tmp_path):
    spec = _spec()
    spec.pop("background")
    spec["duration"] = 1
    sif = tmp_path / "s.sif"
    sif.write_text(Scene(spec).to_sif(), encoding="utf-8")
    subprocess.run([SYNFIG, str(sif), "-t", "png", "--time", "0.5s",
                    "-o", str(tmp_path / "o.png")], check=True,
                   capture_output=True)
    a = Image.open(tmp_path / "o.png").convert("RGBA").getchannel("A")
    assert a.getpixel((20, 20)) == 0            # transparent outside
    # Arif chest and Puchu chest are solid (no deform holes)
    assert a.getpixel((500, 420)) > 240
    assert a.getpixel((790, 560)) > 240


# ---------------- episode format (full engine) ----------------
from synfig import deform_motions as dm  # noqa: E402


def _episode_spec(**over):
    spec = {
        "name": "deform-episode-test", "width": 1280, "height": 720,
        "fps": 24, "duration": 6, "timeline": "baked-v16",
        "actors": [
            {"char": "arif", "rig": "deform", "x": 420, "y": 650,
             "height": 460, "z": 1, "look_target": {"actor": 1},
             "segments": [
                 {"motion": "talk", "start": 0, "end": 2},
                 {"motion": "walk", "start": 2, "end": 4,
                  "dx_from": 0, "dx_to": 0.3},
                 {"motion": "angry", "start": 4, "end": 6,
                  "dx_from": 0.3, "dx_to": 0.3}],
             "face": [{"expr": "talk", "start": 0.2, "end": 1.8},
                      {"expr": "angry", "start": 4.2, "end": 5.8},
                      {"expr": "blink", "start": 3.0, "end": 3.16}],
             "speaking": [[0.2, 1.8]]},
            {"char": "puchu", "rig": "deform", "x": 900, "y": 655,
             "height": 280, "z": 0, "look_target": {"actor": 0},
             "segments": [
                 {"motion": "idle", "start": 0, "end": 1},
                 {"motion": "run", "start": 1, "end": 3,
                  "dx_from": 0, "dx_to": -0.6},
                 {"motion": "jump", "start": 3, "end": 4.5,
                  "dx_from": -0.6, "dx_to": -0.6},
                 {"motion": "sleep", "start": 4.5, "end": 6,
                  "dx_from": -0.6, "dx_to": -0.6}]}],
        "props": [{"file": "assets-library/props/prop-red-ball.png",
                   "desc": "ball", "x": 600, "y": 640, "w": 40, "h": 40,
                   "z": 5, "attach": {"actor": 0, "joint": "handR",
                                      "dx": 0, "dy": 0}}],
    }
    spec.update(over)
    return spec


def test_motion_library_complete():
    import math
    motions = json.loads((CARTOON / "synfig" / "motions.json")
                         .read_text(encoding="utf-8"))["motions"]
    # every cut-part motion exists here; deform-only extras allowed
    # (catch, hold_stone)
    assert set(motions) <= set(dm.NAMES) and len(dm.NAMES) >= 30
    for name in dm.NAMES:
        for i in range(11):
            c = dm.channels(name, i / 10, i * 0.3, 3.0, {"intensity": 0.9})
            for k in ("dy", "rot", "sx", "sy", "shake"):
                assert math.isfinite(c[k]), (name, k)
            assert all(math.isfinite(v) for v in c["bones"].values())
            assert abs(c["rot"]) <= 90 and -0.4 <= c["dy"] <= 0.05


@needs_art
def test_every_cast_drawing_rigged():
    cast = RIGS["_cast"]
    for char, ce in cast.items():
        if char.startswith("_"):
            continue
        dr = RIGS[char]["drawings"]
        for key in list(ce.get("views", {})) + ce.get("expressions", []):
            assert key in dr, (char, key)
            d = dr[key]
            assert {"body", "head"} <= set(d["bones"]), (char, key)
            assert d["art_h"] > 50 and "joints" in d
        for cyc, frames in ce.get("cycles", {}).items():
            assert all(f in dr and dr[f].get("faces") for f in frames)
        assert dr["front"].get("blink_eyes"), char   # every front blinks


@needs_art
def test_episode_scene_engine():
    from synfig.deform_actor import DeformTimeline
    sc = Scene(_episode_spec())
    sif = sc.to_sif()
    xml.dom.minidom.parseString(sif)
    tl = sc.baked
    assert isinstance(tl, DeformTimeline) and not tl.errors
    j = tl.to_json()
    assert len(j["frames"]) == 6 * 24 + 1
    arif = [f["actors"][0] for f in j["frames"]]
    puchu = [f["actors"][1] for f in j["frames"]]
    # lip-sync: visemes while speaking, none after, mouthless art used
    talk = [a["mouth"] for a in arif[6:42]]
    assert all(talk) and len(set(talk)) >= 3
    # listener: closed mouth "A" on the mouthless art, never a flap
    assert all(a["mouth"] == "A" for a in arif[48:])
    assert "front-mouthless" in sif and "front-mouth-" in sif
    # angry face track swaps to the angry drawing (held >= MIN_HOLD)
    assert {a["drawing"] for a in arif[105:135]} == {"angry"}
    # walking right: travels on Arif's walk-cycle drawings (right-facing)
    walk = set(da.load_rigs()["arif"]["cycles"]["walk"])
    assert {a["drawing"] for a in arif[50:95]} <= walk
    assert not any(a["mirror"] for a in arif[50:95])
    assert arif[95]["dx"] > 0.2
    # running left: Puchu's run cycle frames, mirrored to face left
    run = {a["drawing"] for a in puchu[30:70]}
    assert len(run) >= 2
    assert run <= set(da.load_rigs()["puchu"]["cycles"]["run"])
    pdr = da.load_rigs()["puchu"]["drawings"]
    flip = {"left": "right", "right": "left"}
    seen = {pdr[a["drawing"]]["faces"] if not a["mirror"]
            else flip[pdr[a["drawing"]]["faces"]] for a in puchu[30:70]}
    assert seen == {"left"}        # every run frame faces the travel way
    # jump lifts off the ground; contact shadow stays on the ground
    assert min(a["dy"] for a in puchu[72:108]) < -0.1
    # sleep holds the eyes shut
    assert all(a["blink"] == 2 for a in puchu[115:])
    # blink from the face track: half, shut, shut, half
    assert [a["blink"] for a in arif[72:76]] == [1, 2, 2, 1]
    # attached ball follows Arif's hand through talk, walk and angry
    balls = [f["props"][0] for f in j["frames"]]
    hand = [a["joints"]["handR"] for a in arif]
    for ti in (10, 50, 70, 90, 120):
        assert abs(balls[ti]["x"] - hand[ti][0]) < 0.6
        assert abs(balls[ti]["y"] - hand[ti][1]) < 0.6
    assert balls[90]["x"] - balls[50]["x"] > 80
    assert all(b["state"] == "attached" for b in balls)


@needs_art
def test_mixed_cut_part_and_deform():
    spec = _episode_spec(timeline=None, props=[])
    spec["actors"][0] = {"char": "arif", "x": 420, "y": 650,
                         "height": 460, "z": 1, "parts": "v2",
                         "segments": [{"motion": "wave", "start": 0,
                                       "end": 6}]}
    spec["props"] = [{"file": "assets-library/props/prop-red-ball.png",
                      "x": 0, "y": 0, "w": 30, "attach": {
                          "actor": 1, "joint": "pawR"}},
                     {"file": "assets-library/props/prop-red-ball.png",
                      "x": 0, "y": 0, "w": 30, "attach": {
                          "actor": 0, "joint": "handR"}}]
    sc = Scene(spec)
    sif = sc.to_sif(step=0.5)
    xml.dom.minidom.parseString(sif)
    assert "arif-torso" in sif and "puchu-pose" in sif
    p = sc.baked.frames[3]["props"]
    assert p[0][3] == 1.0 and p[1][3] == 1.0


@needs_art
def test_vertical_and_every_character():
    chars = [c for c in RIGS if not c.startswith("_")]
    actors = [{"char": c, "rig": "deform", "x": 100 + 100 * i, "y": 1700,
               "height": 420, "segments": [{"motion": "talk", "start": 0,
                                            "end": 2}],
               "speaking": [[0.2, 1.8]]} for i, c in enumerate(chars)]
    sc = Scene({"width": 1080, "height": 1920, "fps": 24, "duration": 2,
                "actors": actors})
    sif = sc.to_sif(step=0.5)
    xml.dom.minidom.parseString(sif)
    assert 'width="1080" height="1920"' in sif
    assert len(chars) >= 9


@needs_art
@pytest.mark.skipif(not SYNFIG, reason="no synfig CLI")
def test_render_episode_frame(tmp_path):
    """One real frame mid-line: lip-sync art + bones accepted by Synfig."""
    spec = _episode_spec(duration=2)
    spec["actors"][0]["segments"] = [{"motion": "talk", "start": 0,
                                      "end": 2}]
    spec["actors"][1]["segments"] = [{"motion": "idle", "start": 0,
                                      "end": 2}]
    spec["props"] = []
    sif = tmp_path / "e.sif"
    sif.write_text(Scene(spec).to_sif(), encoding="utf-8")
    r = subprocess.run([SYNFIG, str(sif), "-t", "png", "--time", "1s",
                        "-o", str(tmp_path / "o.png")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    a = Image.open(tmp_path / "o.png").convert("RGBA").getchannel("A")
    assert a.getpixel((20, 20)) == 0
    assert a.getpixel((420, 450)) > 240        # Arif's shirt
    assert a.getpixel((900, 560)) > 240        # Puchu's chest


@needs_art
def test_scene_level_rig_default():
    spec = _episode_spec(rig="deform", props=[])
    for a in spec["actors"]:
        a.pop("rig")
    spec["actors"].append({"char": "arif", "rig": "cut", "x": 200,
                           "y": 650, "height": 400, "parts": "v2",
                           "segments": [{"motion": "idle", "start": 0,
                                         "end": 6}]})
    sc = Scene(spec)
    assert [a["rig"] for a in sc.spec["actors"]] == ["deform", "deform",
                                                     "cut"]
    assert all("rig" not in a for a in spec["actors"][:2])  # input intact
    sif = sc.to_sif(step=0.5)
    assert "puchu-pose" in sif and "arif-pose" in sif
    assert "arif-torso" in sif                   # the cut-part Arif


# ---------------- v38 regressions ----------------
from synfig import deform_autorig as dar  # noqa: E402


@needs_art
def test_pose_swaps_are_hard_cuts_not_crossfades():
    """v38 crossfade showed two drawings at once (ghost) and the old
    drawing with the new one's stretch + no mouth overlay (flash)."""
    sif = Scene(_spec()).to_sif(step=0.25)
    for a in _spec()["actors"]:
        assert f'desc="{a["char"]}-pose"' in sif     # one switch per actor


def test_missing_art_drops_only_that_drawing(tmp_path):
    hand = json.loads((CARTOON / "assets-library" / "rigs"
                       / "deform-rigs.json").read_text(encoding="utf-8"))
    hand = {"_cast": {}, "puchu": hand["puchu"]}
    hand["puchu"]["drawings"]["ghost"] = dict(
        hand["puchu"]["drawings"]["front"], source="nowhere/missing.png")
    hand["puchu"]["cycles"] = {"run": ["front", "ghost"]}
    with pytest.warns(UserWarning, match="missing art"):
        lib = dar.library(hand, CARTOON / "assets-library",
                          tmp_path / "cache.json")
    assert "ghost" not in lib["puchu"]["drawings"]
    assert "front" in lib["puchu"]["drawings"]
    assert "run" not in lib["puchu"]["cycles"]   # <2 frames left


def test_cover_art_grows_thin_capsule():
    im = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    for y in range(10, 110):
        for x in range(30, 90):
            im.putpixel((x, y), (200, 80, 40, 255))
    thin = {"body": [None, [60, 110], [60, 10], 8, 8]}
    fixed, missed = dar.cover_art(im, thin)
    assert missed > 0 and fixed["body"][3] >= 30 and fixed["body"][4] >= 30
    again, missed2 = dar.cover_art(im, fixed)
    assert missed2 == 0 and again == fixed


@needs_art
def test_mouth_slots_only_on_front_drawings():
    for char, rig in RIGS.items():
        if char.startswith("_"):
            continue
        for key, d in rig["drawings"].items():
            if d.get("mouth"):
                assert d.get("faces", "front") == "front", (char, key)
                assert d.get("view", "front") not in (
                    "left", "right", "back"), (char, key)


@needs_art
def test_arif_front_arms_stay_on_shirt():
    """Front arms lie on the shirt: >6 deg stretches it (v38 hem pull)."""
    lim = RIGS["arif"]["drawings"]["front"]["limits"]
    for bone in ("armL", "armR", "foreL", "foreR"):
        assert max(abs(v) for v in lim[bone]) <= 6, bone
