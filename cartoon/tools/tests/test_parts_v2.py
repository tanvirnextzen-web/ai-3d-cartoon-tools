"""Parts v2 / face switches / prop visibility (Gemini pilot fix)."""
import json
import sys
from pathlib import Path

from PIL import Image

CARTOON = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CARTOON))

from synfig import rig as rig_mod  # noqa: E402
from synfig.generate import JOINT_CLAMPS, Scene  # noqa: E402

ASSETS = CARTOON / "assets-library"


def _alpha(char, part):
    return Image.open(ASSETS / "parts-v2" / char / f"{part}.png"
                      ).convert("RGBA").getchannel("A")


def test_puchu_body_has_no_baked_front_legs():
    body = _alpha("puchu", "body")
    # paw zone (y>520) and front-leg columns below belly are empty
    assert body.crop((70, 535, 300, 590)).getextrema()[1] == 0
    # belly itself is present
    assert body.crop((130, 380, 240, 470)).getextrema()[1] > 200


def test_arif_torso_has_no_sleeves_or_shorts_legs():
    torso = _alpha("arif", "torso")
    assert torso.crop((0, 320, 40, 470)).getextrema()[1] == 0   # no arm L
    assert torso.crop((262, 320, 297, 470)).getextrema()[1] == 0  # no arm R
    assert torso.crop((60, 580, 240, 697)).getextrema()[1] == 0  # no legs


def test_v2_rig_parts_exist_and_faces_exist():
    for char in ("arif", "puchu"):
        for part in rig_mod.rig(char, "v2")["parts"]:
            assert rig_mod.part_path(char, part, variant="v2").exists()
        for expr in ("happy", "talk", "shocked", "sad", "angry",
                     "sleep", "wince", "blink", "laugh", "confused"):
            assert rig_mod.face_path(char, expr).exists(), (char, expr)


def _pilot():
    return Scene(json.loads(
        (CARTOON / "episodes/pilot-synfig/pilot.scene.json").read_text()))


def test_ball_hidden_until_reveal_and_stone_window():
    scene = _pilot()
    props = {p["desc"]: p for p in scene.spec["props"]}
    frames = [[scene.actor_fk(a, 0)] for a in scene.spec["actors"]]
    for t in (0, 10, 25, 38):
        assert scene.prop_state(props["red-ball"], t, frames, 0)[3] == 0
    assert scene.prop_state(props["red-ball"], 41, frames, 0)[3] == 1
    assert scene.prop_state(props["stone"], 10, frames, 0)[3] == 0
    assert scene.prop_state(props["stone"], 19, frames, 0)[3] == 1
    assert scene.prop_state(props["stone"], 26, frames, 0)[3] == 1  # v3 rests on ground
    assert scene.prop_state(props["biscuit-jar"], 25, frames, 0)[3] == 0
    assert scene.prop_state(props["biscuit-jar"], 28, frames, 0)[3] == 1


def test_faces_change_and_clamps_hold():
    scene = _pilot()
    arif, puchu = scene.spec["actors"]
    assert scene.face_at(arif, 16) == "shocked"
    assert scene.face_at(arif, 40.5) == "wince"
    assert scene.face_at(puchu, 34) == "sleep"
    exprs = {scene.face_at(arif, t / 2) for t in range(120)}
    assert len(exprs) >= 6
    for actor in (arif, puchu):
        for t10 in range(0, 600, 7):
            pose = scene.actor_pose(actor, t10 / 10)
            for joint, (lo, hi) in JOINT_CLAMPS[actor["char"]].items():
                if joint in pose["angles"]:
                    assert lo - 1e-9 <= pose["angles"][joint] <= hi + 1e-9


def test_sif_has_face_layers_with_constant_amount():
    sif = _pilot().to_sif(step=1.0)
    assert "arif-face-shocked" in sif and "puchu-face-sleep" in sif
    assert 'before="constant" after="constant"' in sif
    assert "shadow-arif" in sif and "stone" in sif


def test_v3_continuity_and_dynamics():
    scene = _pilot()
    props = {p["desc"]: p for p in scene.spec["props"]}
    frames = [[scene.actor_fk(a, 0)] for a in scene.spec["actors"]]
    # v4 jar: visible 12-frame slide-in, then stays in scene
    j0 = scene.prop_state(props["biscuit-jar"], 26.5, frames, 0)
    j1 = scene.prop_state(props["biscuit-jar"], 27.0, frames, 0)
    assert 1200 < j0[0] < 1280 and j0[3] == 1.0  # on-screen, visible
    assert abs(j1[0] - 1082) < 1
    assert scene.prop_state(props["biscuit-jar"], 59.0, frames, 0)[3] == 1.0
    assert scene.prop_state(props["red-ball"], 43.0, frames, 0)[1] < 560
    assert scene.prop_state(props["stone"], 22.0, frames, 0)[1] < 560
    # prop ground shadows track x and shrink on the arc
    sh = scene.prop_state(props["shadow-ball"], 43.0, frames, 0)
    assert abs(sh[0] - scene.prop_state(props["red-ball"], 43.0,
                                        frames, 0)[0]) < 1
    assert sh[2] < 0.85 and sh[3] < 0.8
    # Puchu neutral lead-in before reacting; bg never flips
    assert scene.face_at(scene.spec["actors"][1], 0.4) == "neutral"
    acting = json.loads((CARTOON / "episodes/pilot-synfig"
                         / "pilot.acting.json").read_text())
    assert all(b.get("bg", "bg-uthan-new") == "bg-uthan-new"
               for b in acting["beats"])
    # fall is bent-limb + squash, not stiff
    pose = scene.actor_pose(scene.spec["actors"][0], 40.45)
    assert pose["angles"]["lowerArmL"] > 35  # v10 elbow bent, hand planted front
    assert pose["angles"]["lowerLegL"] > 55
    impact = scene.actor_pose(scene.spec["actors"][0], 40.3)
    assert impact["sy"] < 0.92 and impact["sx"] > 1.03


def test_v4_parabolic_and_relax():
    scene = _pilot()
    props = {p["desc"]: p for p in scene.spec["props"]}
    # parabolic: ball rising leg y decreases monotonically, x steady
    ys = [scene.prop_state(props["red-ball"], t)[1]
          for t in (42.55, 42.7, 42.85, 43.0)]
    assert ys == sorted(ys, reverse=True)
    # fall arms relax after impact (upperArmL drops by 41.5s)
    a = scene.actor_pose(scene.spec["actors"][0], 40.1)["angles"]  # v6 pre-drop
    b = scene.actor_pose(scene.spec["actors"][0], 41.5)["angles"]
    assert b["upperArmL"] > 60  # v10 planted-front target
    # holds move: head angle differs across a quiet hold
    h = [scene.actor_pose(scene.spec["actors"][1], t)["angles"]["head"]
         for t in (21.2, 21.7, 22.2, 22.7)]
    assert max(h) - min(h) > 3.0


def test_v6_no_streaks_fall_drop_ball_hops():
    scene = _pilot()
    acting = json.loads((CARTOON / "episodes/pilot-synfig"
                         / "pilot.acting.json").read_text())
    assert all("speed" not in b.get("fx", []) for b in acting["beats"])
    arif, puchu = scene.spec["actors"]
    # fall arm drops within ~5 frames of impact, stays down
    hi = scene.actor_pose(arif, 40.1)["angles"]["upperArmL"]
    lo = scene.actor_pose(arif, 40.45)["angles"]["upperArmL"]
    assert abs(hi) > 60 and lo > 60  # v10
    assert scene.actor_pose(arif, 41.2)["angles"]["upperArmL"] > 60
    # spin never smear-thin
    for t in (36.0, 36.25, 36.5, 36.75, 37.0, 37.25):
        assert abs(scene.actor_pose(puchu, t)["sx"]) >= 0.55
    # ball visible slower larger hops
    props = {p["desc"]: p for p in scene.spec["props"]}
    assert scene.prop_state(props["red-ball"], 38.2)[3] == 0  # v10 invisible
    assert scene.prop_state(props["red-ball"], 39.6)[1] < 530
    assert scene.prop_state(props["red-ball"], 41.2)[1] < 610
    xs = [scene.prop_state(props["red-ball"], t / 24)[0]
          for t in range(int(38.6 * 24) + 1, int(42.55 * 24))]
    assert max(abs(b - a) for a, b in zip(xs, xs[1:])) < 7  # v10 no flicker
    # Puchu soft early + mid-beat expression changes
    assert scene.face_at(puchu, 0.4) == "neutral"
    assert scene.face_at(puchu, 2.6) in ("neutral", "blink")
    assert len({scene.face_at(puchu, t) for t in
                (21.2, 22.0, 22.8, 23.4)}) >= 2


def test_v7_fall_both_arms_flat_ball_long_entry_no_grin():
    scene = _pilot()
    arif, puchu = scene.spec["actors"]
    # BOTH hands flat on ground plane, spread apart, 40.45-41.5s
    for t in (40.5, 41.0, 41.5):  # v8 seated sprawl geometry
        _pose, world, _s, _sx = scene.actor_fk(arif, t)
        hl, hr = world["handL"][0], world["handR"][0]
        assert hl[1] > 600 and hr[1] > 560, (t, hl, hr)
        assert hr[0] - hl[0] > 140, (t, hl, hr)
    # ball: offscreen start, long visible bounce before jar (x1082)
    props = {p["desc"]: p for p in scene.spec["props"]}
    assert scene.prop_state(props["red-ball"], 38.2)[3] == 0  # v10
    assert scene.prop_state(props["red-ball"], 39.6)[0] > 1150
    assert scene.prop_state(props["red-ball"], 39.6)[1] < 530
    # Puchu tense grin (confused/angry teeth) never shown
    faces = {scene.face_at(puchu, t / 10) for t in range(600)}
    assert "confused" not in faces and "angry" not in faces
    # frown split: sad -> confused -> neutral, no long sad hold
    seq = [scene.face_at(arif, t / 10) for t in range(240, 275, 5)]
    assert seq[-1] == "neutral"  # v9 frown->neutral


def test_v8_fall_sprawl_ball_edge_puchu_mouth_stride_headturn():
    scene = _pilot()
    arif, puchu = scene.spec["actors"]
    # readable seated sprawl: hands spread wide, left hand on ground,
    # right hand down at his side away from torso centre
    for t in (40.5, 41.0, 41.5):
        _pose, world, _s, _sx = scene.actor_fk(arif, t)
        hl, hr = world["handL"][0], world["handR"][0]
        assert hr[0] - hl[0] > 140, (t, hl, hr)
        assert hl[1] > 600 and hr[1] > 560, (t, hl, hr)
    # ball edge-visible at entry, then bounces in (never offscreen pop)
    props = {p["desc"]: p for p in scene.spec["props"]}
    x0, y0, _s, a0, _a = scene.prop_state(props["red-ball"], 38.2)
    assert x0 > 1280 and a0 == 0.0  # v10 invisible until entry
    assert scene.prop_state(props["red-ball"], 39.6)[1] < 530
    assert scene.prop_state(props["red-ball"], 42.55)[0] < 880
    # Puchu mouth assets: no white teeth band in non-surprise faces
    # (mouth zone has no near-white pixels except cream muzzle edges;
    # check the exact mouth centre strip)
    for expr in ("happy", "laugh", "talk", "angry", "wince"):
        im = Image.open(ASSETS / "face-v2" / f"puchu-{expr}.png").convert("RGBA")
        strip = im.crop((168, 248, 200, 262))
        whites = sum(1 for px in strip.getdata()
                     if px[3] > 200 and px[0] > 245 and px[1] > 245
                     and px[2] > 245)
        assert whites == 0, (expr, whites)
    # frown cap: sad never held >0.7s continuously for Arif
    run = best = 0
    for i in range(600):
        run = run + 1 if scene.face_at(arif, i / 10) == "sad" else 0
        best = max(best, run)
    assert best <= 5, best  # v9 frown cap 0.45s
    # stride: walk knee lift + leg part_scale; head turn present
    pose = scene.actor_pose(arif, 9.2)
    assert pose["head_turn"] > 0.5
    assert any(v[1] < 0.95 for k, v in pose["part_scale"].items()
               if "Leg" in k)
    assert scene.actor_pose(puchu, 9.2)["head_turn"] < -0.5


def test_v9_fall_both_down_ball_slow_mouth_audit_walk():
    scene = _pilot(); arif, puchu = scene.spec["actors"]
    for t in (40.5, 41.0, 41.5):  # both hands low, beside hips, front
        pose, world, _s, _sx = scene.actor_fk(arif, t)
        hl, hr = world["handL"][0], world["handR"][0]
        assert hl[1] > 630 and hr[1] > 600, (t, hl, hr)
        assert hr[0] - hl[0] > 150 and hr[0] > 480, (t, hl, hr)
        assert pose["part_scale"]["handR"][0] >= 2.0  # fingers to ground
    props = {p["desc"]: p for p in scene.spec["props"]}
    xs = [scene.prop_state(props["red-ball"], t / 24)[0]
          for t in range(int(38.6 * 24) + 1, int(42.55 * 24))]
    assert max(abs(b - a) for a, b in zip(xs, xs[1:])) < 7
    # pixel audit composite head+face: zero near-white in mouth zone
    head = Image.open(ASSETS / "parts-v2/puchu/head.png").convert("RGBA")
    for expr in ("happy", "laugh", "talk", "talk2", "neutral", "sad"):
        comp = head.copy()
        comp.alpha_composite(Image.open(
            ASSETS / "face-v2" / f"puchu-{expr}.png").convert("RGBA"))
        whites = sum(1 for px in comp.crop((120, 205, 250, 320)).getdata()
                     if px[3] > 200 and px[0] > 242 and px[1] > 242
                     and px[2] > 238)
        assert whites == 0, (expr, whites)
    # walk displacement + alternating feet
    assert scene.actor_pose(arif, 11.0)["dx"] - scene.actor_pose(arif, 9.1)["dx"] > 0.1
    assert scene.actor_pose(puchu, 11.0)["dx"] - scene.actor_pose(puchu, 9.1)["dx"] > 0.18  # v10 chase same dir
    signs = []
    for t in (9.2, 9.6, 10.0, 10.4, 10.8):
        _p, w, _s, _sx = scene.actor_fk(arif, t)
        signs.append(w["footL"][0][1] - w["footR"][0][1])
    assert any(v > 8 for v in signs) and any(v < -8 for v in signs), signs


def test_v10_ball_invisible_fall_planted_mouth_closed_walk150():
    scene = _pilot(); arif, puchu = scene.spec["actors"]
    props = {p["desc"]: p for p in scene.spec["props"]}
    # ball invisible + offscreen until 38.6, then amount stays 1,
    # x monotonic decreasing to landing (no flicker/reverse)
    for t in (0, 20, 38.0, 38.5):
        x, _y, _s, amt, _a = scene.prop_state(props["red-ball"], t)
        assert amt == 0 and x > 1280, (t, x, amt)
    states = [scene.prop_state(props["red-ball"], t / 24)
              for t in range(int(38.6 * 24) + 1, int(42.55 * 24))]
    assert all(st[3] == 1.0 for st in states)
    xs = [st[0] for st in states]
    assert all(b <= a + 0.01 for a, b in zip(xs, xs[1:]))
    # fall both arms planted front + hand contact shadows on ground
    frames = [[scene.actor_fk(a, 41.0)] for a in scene.spec["actors"]]
    for t in (40.5, 41.0, 41.5):
        _pose, world, _s, _sx = scene.actor_fk(arif, t)
        hl, hr = world["handL"][0], world["handR"][0]
        assert hl[1] > 630 and hr[1] > 600, (t, hl, hr)
        assert 300 < hl[0] < 380 and 470 < hr[0] < 530, (t, hl, hr)
    for desc in ("shadow-handL", "shadow-handR"):
        sh = scene.prop_state(props[desc], 41.0, frames, 0)
        assert sh[1] == 662 and sh[3] > 0.5, (desc, sh)
    # Puchu mouth closed non-surprise: no open-red fill in mouth zone
    for expr in ("happy", "laugh", "talk", "talk2", "neutral"):
        im = Image.open(ASSETS / "face-v2" / f"puchu-{expr}.png").convert("RGBA")
        reds = sum(1 for px in im.crop((150, 235, 220, 280)).getdata()
                   if px[3] > 200 and px[0] > 90 and px[1] < 90
                   and px[2] < 90)
        assert reds == 0, (expr, reds)
    # walk travel 150px and persists after the beat (no slide-back)
    dx9 = scene.actor_pose(arif, 9.0)["dx"] * 460
    dx12 = scene.actor_pose(arif, 12.0)["dx"] * 460
    dx20 = scene.actor_pose(arif, 20.0)["dx"] * 460
    assert dx12 - dx9 >= 145, (dx9, dx12)
    assert abs(dx20 - dx12) < 6, (dx12, dx20)
    # elbow bend visible during walk arm swing
    bends = [abs(scene.actor_pose(arif, t)["angles"]["lowerArmL"])
             for t in (9.4, 9.8, 10.2, 10.6, 11.0)]
    assert max(bends) > 35, bends
