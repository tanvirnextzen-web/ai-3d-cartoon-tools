"""Synfig rig generator + 30-motion library (synfig/ package)."""
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

CARTOON = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CARTOON))

from synfig import rig as rig_mod  # noqa: E402
from synfig.generate import Scene  # noqa: E402
from synfig.motions import get_motion, motion_names, sample_motion  # noqa: E402

EXPECTED = {
    "idle", "walk", "run", "sneak", "jump", "hop", "crouch", "wave",
    "talk", "talk_excited", "point", "shrug", "clap", "think", "nod",
    "shake_head", "bow", "eat", "laugh", "sad", "angry", "scared",
    "startle", "sleep", "dance", "spin", "fall", "sit", "throw", "kick",
}


def test_thirty_motions_both_characters_valid_joints():
    assert set(motion_names()) == EXPECTED
    assert len(motion_names()) == 30
    for name in motion_names():
        motion = get_motion(name)
        assert motion["category"] in {
            "locomotion", "gesture", "reaction", "action"}, name
        assert motion["duration"] > 0
        for char in ("arif", "puchu"):
            joints = motion["tracks"][char]["joints"]
            assert joints, (name, char)
            assert set(joints) <= set(rig_mod.rig(char)["parts"]), (name, char)


def test_all_motions_sample_finite_bounded():
    for name in motion_names():
        for char in ("arif", "puchu"):
            for t in (0, 0.13, 0.37, 0.71, 1.0, 2.3, 5.0):
                pose = sample_motion(name, char, t)
                assert all(math.isfinite(v) and abs(v) < 220
                           for v in pose["angles"].values()), (name, char, t)
                assert -1.2 < pose["dy"] < 0.6, (name, char, t, pose["dy"])
                assert abs(pose["sx"]) <= 1.15  # fall impact squash sx 1.14 and 0.7 < pose["sy"] < 1.2


def test_looping_motions_wrap_continuously():
    for name in motion_names():
        motion = get_motion(name)
        if not motion["loop"]:
            continue
        for char in ("arif", "puchu"):
            a = sample_motion(name, char, 0.0)["angles"]
            b = sample_motion(name, char,
                              motion["duration"] - 1e-4)["angles"]
            for joint in a:
                assert abs(a[joint] - b[joint]) < 2.0, (name, char, joint)


def test_one_shot_motions_return_near_neutral():
    for name in ("jump", "bow", "point", "throw", "kick", "startle"):
        for char in ("arif", "puchu"):
            pose = sample_motion(name, char, 99)
            assert all(abs(v) < 12 for v in pose["angles"].values()), name
            assert abs(pose["dy"]) < 0.02, name


def test_parameters_intensity_duration_stride_height():
    base = sample_motion("wave", "arif", 0.3)
    half = sample_motion("wave", "arif", 0.3, {"intensity": 0.5})
    assert abs(half["angles"]["upperArmR"]
               - base["angles"]["upperArmR"] / 2) < 1e-9
    slow = sample_motion("wave", "arif", 0.6, {"duration": 2.4})
    assert abs(slow["phase"] - 0.25) < 1e-9
    wide = sample_motion("walk", "arif", 0.2, {"stride": 40})
    assert wide["angles"]["upperLegR"] == 37  # stride 40 + lean offset -3
    high = sample_motion("jump", "puchu", 0.45, {"height": 0.5})
    assert high["dy"] < -0.4
    spin = sample_motion("spin", "arif", 0.5)
    assert spin["sx"] < -0.9
    fall_l = sample_motion("fall", "arif", 1.2, {"dir": -1})
    assert fall_l["angles"]["torso"] < -45  # v8 seated sprawl


def test_walk_travel_accumulates_across_cycles():
    p1 = sample_motion("walk", "arif", 0.8, {"travel": 0.1})
    p2 = sample_motion("walk", "arif", 2.4, {"travel": 0.1})
    assert abs(p1["dx"] - 0.1) < 0.01
    assert abs(p2["dx"] - 0.3) < 0.01


def test_fk_neutral_pivots_and_distance_preserved():
    for char in ("arif", "puchu"):
        info = rig_mod.rig(char)
        W, H = info["size"]
        world = rig_mod.fk(char, {}, (400, 600), 0.5)
        for part, d in info["parts"].items():
            expect = (400 + (d["pivot"][0] - 0.5) * W * 0.5,
                      600 + (d["pivot"][1] - 1.0) * H * 0.5)
            assert abs(world[part][0][0] - expect[0]) < 1e-9
            assert abs(world[part][0][1] - expect[1]) < 1e-9, (char, part)
        bent = rig_mod.fk(char, {p: 37 for p in info["parts"]},
                          (400, 600), 0.5)
        for part, d in info["parts"].items():
            if d["parent"] is None:
                continue
            def dist(w):
                (x0, y0), (x1, y1) = w[part][0], w[d["parent"]][0]
                return math.hypot(x0 - x1, y0 - y1)
            assert abs(dist(world) - dist(bent)) < 1e-6, (char, part)


def test_fk_mirror_flips_x_and_angle():
    world = rig_mod.fk("arif", {"upperArmR": -90}, (400, 600), 0.5)
    mirrored = rig_mod.fk("arif", {"upperArmR": -90}, (400, 600), 0.5,
                          mirror=True)
    x, _ = world["handR"][0]
    mx, _ = mirrored["handR"][0]
    assert abs((x - 400) + (mx - 400)) < 1e-9
    assert mirrored["upperArmR"][1] == -world["upperArmR"][1]


def _scene():
    return Scene({
        "name": "test", "width": 1280, "height": 720, "fps": 24,
        "duration": 4,
        "background": "assets-library/backgrounds/bg-uthan-new.png",
        "actors": [
            {"char": "arif", "x": 400, "y": 640, "height": 460, "z": 1,
             "segments": [
                 {"motion": "walk", "start": 0, "end": 2,
                  "params": {"travel": 0.1}},
                 {"motion": "wave", "start": 2, "end": 4, "dx": 0.25}]},
            {"char": "puchu", "x": 800, "y": 650, "height": 260, "z": 0,
             "motion": "idle"},
        ],
        "props": [{"file": "assets-library/props/prop-red-ball.png",
                   "desc": "ball", "x": 640, "y": 655, "w": 56, "h": 56,
                   "attach": {"actor": 0, "joint": "handR",
                              "dx": 25, "dy": 35, "from": 2.0}}],
    })


def test_scene_sif_structure_and_origin_fix():
    sif = _scene().to_sif(step=0.25)
    root = ET.fromstring(sif)
    layers = root.findall("layer")
    # bg + arif 14 + puchu 15 + ball
    assert len(layers) == 31
    assert root.get("width") == "1280" and root.get("end-time") == "4.0s"
    groups = [l for l in layers if l.get("type") == "group"]
    assert len(groups) == 30
    for group in groups:
        origin = group.find("param[@name='origin']/vector")
        # benchmark bug was origin=-pivot; origin must stay (0,0) and
        # the animated transformation offset carries the pivot position
        assert float(origin.find("x").text) == 0
        assert float(origin.find("y").text) == 0
    descs = [l.get("desc") for l in layers]
    assert descs[0] == "bg" and "ball" in descs
    # head (z6) after legs (z1) in file order = drawn on top
    assert descs.index("arif-head") > descs.index("arif-upperLegL")


def test_scene_actor_pose_segments_and_offset():
    scene = _scene()
    actor = scene.spec["actors"][0]
    walking = scene.actor_pose(actor, 1.0)
    waving = scene.actor_pose(actor, 3.0)
    assert walking["dx"] > 0.05          # travel accumulated
    assert abs(waving["dx"] - 0.25) < 0.02   # segment dx offset kept
    assert waving["angles"]["upperArmR"] < -90


def test_motions_json_matches_builder():
    data = json.loads((CARTOON / "synfig" / "motions.json").read_text())
    assert len(data["motions"]) == 30
    assert data["version"] == 1
