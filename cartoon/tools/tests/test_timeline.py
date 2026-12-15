"""v11 big upgrade: baked timeline, springs, lifecycle, lookTarget."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from synfig.timeline import (BakedSceneTimeline, DampedSpring,
                             grounding_shadow, look_target_turn,
                             prop_lifecycle, validate_lifecycle)
from synfig.generate import Scene

CARTOON = os.path.join(os.path.dirname(__file__), "..", "..")


def test_spring_converges_with_overshoot():
    sp = DampedSpring(90, 0.55, 0.0)
    vals = [sp.step(100.0, 1 / 24) for _ in range(72)]
    assert max(vals) > 100.0          # underdamped overshoot = follow-through
    assert abs(vals[-1] - 100.0) < 1.0


def test_spring_stable_large_dt():
    sp = DampedSpring(200, 0.4, 0.0)
    assert abs(sp.step(50.0, 0.5)) < 200


def test_grounding_shadow():
    gx, gy, ga = grounding_shadow(0)
    ax, ay, aa = grounding_shadow(180)
    lx, ly, la = grounding_shadow(0, lying=1.0)
    assert ax < gx and aa < ga        # airborne smaller/paler
    assert lx > gx and la > 0.9       # lying stretched


def test_lifecycle_states_and_flicker():
    prop = {"desc": "ball", "lifecycle": [[0, "hidden"],
            [10, "trajectory"], [12, "attached"], [14, "trajectory"],
            [16, "resting"]]}
    assert prop_lifecycle(prop, 5, 60) == "hidden"
    assert prop_lifecycle(prop, 13, 60) == "attached"
    assert validate_lifecycle(prop, 60) == []
    flicker = {"desc": "x", "visible": [1, 2]}
    # legacy single window = 2 toggles, ok; declared toggling fails
    bad = {"desc": "y", "lifecycle": [[0, "hidden"], [1, "resting"],
           [2, "hidden"], [3, "resting"], [4, "hidden"]]}
    assert validate_lifecycle(bad, 60)


def test_look_target():
    assert look_target_turn(400, 900) > 0.4
    assert look_target_turn(900, 400) < -0.4
    assert abs(look_target_turn(640, 640)) < 0.01


def test_pilot_bake_single_source():
    spec = json.load(open(os.path.join(
        CARTOON, "episodes/pilot-synfig/pilot.scene.json")))
    assert spec["timeline"] in ("baked-v11", "baked-v12", "baked-v13", "baked-v14", "baked-v16")
    baked = BakedSceneTimeline(Scene(spec)).bake()
    assert baked.errors == []
    assert len(baked.frames) == 1441
    # ball hidden before entry, trajectory after, resting at end
    ball = [i for i, p in enumerate(spec["props"])
            if p.get("desc") == "red-ball"][0]
    assert baked.frames[24 * 30]["props"][ball][5] == "hidden"
    assert baked.frames[24 * 30]["props"][ball][3] == 0.0
    assert baked.frames[24 * 40]["props"][ball][5] == "trajectory"
    assert baked.frames[-1]["props"][ball][5] == "resting"
    # lookTarget: Arif head turns toward Puchu (right) early
    assert baked.frames[24]["actors"][0][0]["head_turn"] > 0.2
    js = baked.to_json()
    assert js["version"] in ("baked-v11", "baked-v12", "baked-v13", "baked-v14", "baked-v16") and len(js["frames"]) == 1441


def test_phase3_spawn_mouth_hitstop_secondary():
    from synfig.timeline import (validate_mouth_gating,
                                 validate_prop_spawn)
    # strict spawn: on-screen pop fails, offscreen entry passes
    bad = [(640, 640, 1, 0, 0, "hidden"), (640, 640, 1, 1, 0, "trajectory")]
    good = [(1360, 640, 1, 0, 0, "hidden"), (1360, 640, 1, 1, 0, "trajectory"),
            (900, 640, 1, 1, 0, "trajectory")]
    assert validate_prop_spawn({"desc": "ball", "w": 64}, bad, 1280, 720)
    assert validate_prop_spawn({"desc": "ball", "w": 64}, good, 1280, 720) == []
    # mouth gating: talk outside speaking window fails
    actor = {"char": "arif", "speaking": [[0, 2.4]]}
    assert validate_mouth_gating(actor, ["talk", "neutral"], [1.0, 3.0]) == []
    assert validate_mouth_gating(actor, ["talk"], [3.0])
    # pilot bake: hit-stop freezes fall impact, hair/hem lag present,
    # profile head turn reached, no validator errors
    spec = json.load(open(os.path.join(
        CARTOON, "episodes/pilot-synfig/pilot.scene.json")))
    assert spec["timeline"] == "baked-v16"
    baked = BakedSceneTimeline(Scene(spec)).bake()
    assert baked.errors == []
    fall_imp = int(round((39 + 1.05) * 24))
    a = baked.frames[fall_imp]["actors"][0][0]
    b = baked.frames[fall_imp + 1]["actors"][0][0]
    assert a["angles"] == b["angles"] and a["dy"] == b["dy"]  # hit-stop
    assert any(abs(f["actors"][0][0].get("hair_lag", 0)) > 0.5
               for f in baked.frames[::24])
    # v13 REVERT: head_turn capped, profile swap never reached
    assert max(abs(f["actors"][0][0]["head_turn"])
               for f in baked.frames) > 0.62  # v14 strong 3/4, no profile swap
    assert baked.to_json()["version"] == "baked-v16"


def test_v16_deform_volume_skew_fall_prop_mouth():
    from synfig.timeline import volume_scale, deform_pose, validate_prop_entry_speed
    sx,sy=volume_scale(1.21); assert abs(sx*sy-1)<1e-9 and sy>1>sx
    pose={"angles":{"upperArmL":40,"lowerArmL":80,"torso":10,"head":0},"dy":0.02,"part_scale":{}}
    deform_pose(pose,{"upperArmL":0,"lowerArmL":0,"torso":0,"head":0},0.0,1/24,"arif")
    assert pose["part_skew"]["upperArmL"]!=0
    assert pose["part_scale"]["torso"][0]>1 and pose["part_scale"]["torso"][1]<1  # volume squash
    bad=[(0,640,1,1,0,"trajectory"),(200,640,1,1,0,"trajectory")]
    assert validate_prop_entry_speed({"desc":"stone"},bad)
    spec=json.load(open(os.path.join(CARTOON,"episodes/pilot-synfig/pilot.scene.json")))
    baked=BakedSceneTimeline(Scene(spec)).bake(); assert baked.errors==[]
    # secondary lag + skew actually present in baked frames
    assert max(abs(f["actors"][1][0].get("part_skew",{}).get("tail",0)) for f in baked.frames)>2
    assert max(abs(f["actors"][0][0].get("hair_lag",0)) for f in baked.frames)>0.5
    # fall planted hands
    f=baked.frames[int(41*24)]; w=f["actors"][0][1]
    assert 590<=w["handL"][0][1]<=700 and 590<=w["handR"][0][1]<=700
