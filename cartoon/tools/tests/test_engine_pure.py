"""Engine pure logic (engine/src/pure.ts) via Node type-stripping:
mouth-shape amplitude thresholds, karaoke subtitle timing/word split,
dialogue envelope lookup. Tests the real TS source the renderer uses.
"""
import pytest

from conftest import ENGINE_SRC


# ------------------------------------------------------- mouthShapeForAmp
@pytest.mark.parametrize("amp,shape", [
    (0, "X"), (0.01, "X"), (0.079, "X"),      # silence / rest
    (0.08, "B"), (0.2, "B"), (0.349, "B"),    # slight opening
    (0.35, "C"), (0.5, "C"), (0.699, "C"),    # open
    (0.7, "D"), (0.9, "D"), (1, "D"),         # wide open
    (-0.5, "X"),                               # below-range clamps to rest
    (1.5, "D"),                                # above-range stays wide
])
def test_mouth_shape_thresholds(pure, amp, shape):
    assert pure("mouthShapeForAmp", amp) == shape


def test_mouth_shape_is_monotonic_in_amplitude(pure):
    order = ["X", "B", "C", "D"]
    shapes = [pure("mouthShapeForAmp", a / 100) for a in range(0, 101, 5)]
    indices = [order.index(s) for s in shapes]
    assert indices == sorted(indices)


# ------------------------------------------------------------------ charOf
@pytest.mark.parametrize("img,char", [
    ("arif-front", "arif"),
    ("puchu-left", "puchu"),
    ("puchu-right", "puchu"),
    ("ma-back", "ma"),
    ("puchu-move", "puchu"),
    ("puchu-move-2", "puchu"),
    ("karim-chacha-front", "karim-chacha"),  # hyphenated name survives
    ("rahim-dadu-left", "rahim-dadu"),
    ("arif", "arif"),                        # no suffix: unchanged
])
def test_char_of(pure, img, char):
    assert pure("charOf", img) == char


# ------------------------------------------------------- subtitle word split
@pytest.mark.parametrize("text,words", [
    ("পুচু মাথা ঠান্ডা রাখো", ["পুচু", "মাথা", "ঠান্ডা", "রাখো"]),
    ("হ্যাঁ!", ["হ্যাঁ!"]),
    ("", [""]),                # split('') quirk: one empty token
    ("দুই  ফাঁক", ["দুই", "", "ফাঁক"]),  # double space -> empty token;
    # scripts must be single-spaced or karaoke timing gets a dead beat
])
def test_split_subtitle_words(pure, text, words):
    assert pure("splitSubtitleWords", text) == words


# --------------------------------------------------------- karaoke timing
@pytest.mark.parametrize("progress,count,active", [
    (0, 4, 0),          # first word active at line start
    (0.24, 4, 0),
    (0.25, 4, 1),       # boundary belongs to the next word
    (0.5, 4, 2),
    (0.99, 4, 3),       # last word
    (1, 4, 4),          # progress 1: one past end, all words done
    (1.5, 4, 4),        # clamped above
    (-0.5, 4, 0),       # clamped below
    (0, 1, 0),
    (0.999, 1, 0),
    (1, 1, 1),
])
def test_active_word_index(pure, progress, count, active):
    assert pure("activeWordIndex", progress, count) == active


def test_karaoke_every_word_gets_a_turn(pure):
    words = pure("splitSubtitleWords", "এক দুই তিন চার পাঁচ")
    seen = [pure("activeWordIndex", p / 100, len(words))
            for p in range(0, 100)]
    assert sorted(set(seen)) == [0, 1, 2, 3, 4]


@pytest.mark.parametrize("index,active,state", [
    (0, 0, "active"), (1, 0, "upcoming"), (0, 1, "done"),
    (2, 2, "active"), (3, 5, "done"),  # active past end: all done
])
def test_word_state(pure, index, active, state):
    assert pure("wordState", index, active) == state


@pytest.mark.parametrize("local,dur,progress", [
    (0, 2.0, 0),
    (1.0, 2.0, 0.5),
    (2.0, 2.0, 1),
    (3.0, 2.0, 1),      # tail past dialogue end stays complete
    (0.5, 0, 1),        # zero-duration dialogue counts as spoken
    (0.5, -1, 1),
])
def test_subtitle_progress(pure, local, dur, progress):
    assert pure("subtitleProgress", local, dur) == progress


@pytest.mark.parametrize("local,dur,visible", [
    (0, 2.0, True),
    (2.0, 2.0, True),
    (2.19, 2.0, True),   # 0.2s tail after dialogue
    (2.2, 2.0, False),   # tail boundary is exclusive
    (5.0, 2.0, False),
])
def test_subtitle_visibility_tail(pure, local, dur, visible):
    assert pure("isSubtitleVisible", local, dur) is visible


# ------------------------------------------------------------ dialogueAmp
def _env(fps, envelopes):
    return {"fps": fps, "envelopes": envelopes}


def _dlg(files):
    return {"speaker": "arif", "text": "কথা", "files": files, "dur": 1}


def test_dialogue_amp_indexes_by_time(pure):
    env = _env(10, {"a.wav": [0.1, 0.2, 0.3, 0.4]})  # 0.4s of audio
    assert pure("dialogueAmp", env, _dlg(["a.wav"]), 0) == 0.1
    assert pure("dialogueAmp", env, _dlg(["a.wav"]), 0.15) == 0.2
    assert pure("dialogueAmp", env, _dlg(["a.wav"]), 0.39) == 0.4
    assert pure("dialogueAmp", env, _dlg(["a.wav"]), 0.4) == 0  # past end


def test_dialogue_amp_default_fps_30(pure):
    env = _env(0, {"a.wav": [0.5] * 30})  # fps 0 -> falls back to 30
    assert pure("dialogueAmp", env, _dlg(["a.wav"]), 0.5) == 0.5
    assert pure("dialogueAmp", env, _dlg(["a.wav"]), 1.0) == 0


def test_dialogue_amp_sequences_multiple_files(pure):
    # Two 0.2s files back-to-back (duet line): second file starts at 0.2.
    env = _env(10, {"p.wav": [0.9, 0.8], "a.wav": [0.3, 0.4]})
    dlg = _dlg(["p.wav", "a.wav"])
    assert pure("dialogueAmp", env, dlg, 0.1) == 0.8
    assert pure("dialogueAmp", env, dlg, 0.2) == 0.3
    assert pure("dialogueAmp", env, dlg, 0.35) == 0.4
    assert pure("dialogueAmp", env, dlg, 0.4) == 0


def test_dialogue_amp_missing_envelope_is_silence(pure):
    env = _env(24, {})
    assert pure("dialogueAmp", env, _dlg(["ghost.wav"]), 0) == 0
    assert pure("dialogueAmp", env, _dlg([]), 0) == 0


def test_amp_to_mouth_end_to_end(pure):
    """Envelope -> mouth shape chain the rig actually renders."""
    env = _env(10, {"a.wav": [0.0, 0.2, 0.5, 0.95]})
    shapes = [pure("mouthShapeForAmp",
                   pure("dialogueAmp", env, _dlg(["a.wav"]), t))
              for t in (0, 0.1, 0.2, 0.3, 0.4)]
    assert shapes == ["X", "B", "C", "D", "X"]  # back to rest after line


# ------------------------------------------------------------ wiring guard
def test_components_use_pure_module_not_copies():
    """The refactor only helps if the components keep importing the
    tested logic instead of growing inline copies again."""
    rig = (ENGINE_SRC / "CharacterRig.tsx").read_text(encoding="utf-8")
    sub = (ENGINE_SRC / "Subtitle.tsx").read_text(encoding="utf-8")
    ep = (ENGINE_SRC / "Episode.tsx").read_text(encoding="utf-8")
    assert "from './pure'" in rig and "mouthShapeForAmp" in rig
    assert "from './pure'" in sub and "activeWordIndex" in sub
    assert "from './pure'" in ep and "dialogueAmp" in ep
    # Thresholds / word-split live in pure.ts only.
    assert "amp < 0.08" not in rig
    assert "text.split" not in sub

# ------------------------------------------------- blueprint physics (2026-12-14)
def test_jump_anticipation_squash(pure):
    j = pure("jumpPhysics", 0.06, 190)
    assert j["phase"] == "anticipation" and j["offsetY"] == 0
    assert abs(j["scaleY"] - 0.925) < 1e-9 and abs(j["scaleX"] - 1.06) < 1e-9

def test_jump_arc_peak_and_stretch(pure):
    j = pure("jumpPhysics", 0.5, 190)  # u=0.5 -> -4*h*.25 = -h
    assert j["phase"] == "airborne" and abs(j["offsetY"] + 190) < 1e-6
    assert j["scaleY"] == 1.12 and j["scaleX"] == 0.9

def test_jump_landing_squash_and_rest(pure):
    j = pure("jumpPhysics", 0.94, 190)
    assert j["phase"] == "landing" and j["scaleY"] < 0.9 and j["scaleX"] > 1.1
    end = pure("jumpPhysics", 1, 190)
    assert end["offsetY"] == 0 and abs(end["scaleY"] - 1) < 1e-9

def test_walk_cycle_swaps_every_3_frames(pure):
    assert [pure("walkCycleFrame", t / 24, 3) for t in (0, 3, 6, 9, 12)] == [0, 1, 2, 1, 0]  # ping-pong 1,2,3,2
    assert pure("walkCycleFrame", 0, 0) == 0

def test_breathing_range(pure):
    lo, hi = pure("breathingScale", 2.4), pure("breathingScale", 0.8)
    assert 1.0 <= lo["scaleY"] <= 1.02 and 1.0 <= hi["scaleY"] <= 1.02
    assert hi["scaleY"] > lo["scaleY"]

def test_blink_two_frames_per_cycle(pure):
    assert sum(pure("blinkActive", f, 1) for f in range(200)) in range(2, 9)

def test_safe_margin_clamp(pure):
    assert pure("clampSafeX", 0, 1280) == 128
    assert pure("clampSafeX", 2000, 1280) == 1152
    assert pure("clampSafeX", 640, 1280) == 640
    assert pure("isInSafeMargin", 100, 1280) is False
    assert pure("isInSafeMargin", 640, 1280) is True

def test_hand_anchor_pos_and_flip(pure):
    a = {"x": 640, "y": 650, "h": 400, "w": 208}
    p = pure("handAnchorPos", a, {"handX": 0.88, "handY": 0.52})
    assert abs(p["x"] - (640 + 0.38 * 208)) < 1e-9
    assert abs(p["y"] - (650 - 400 + 0.52 * 400)) < 1e-9
    pf = pure("handAnchorPos", {**a, "flip": 1}, {"handX": 0.88, "handY": 0.52})
    assert pf["x"] < 640 < p["x"]

def test_contact_shadow_grounded_opacity(pure):
    s = pure("contactShadow", 0)
    assert s["opacity"] == 0.25 and s["blur"] == 4 and s["scale"] == 1
    air = pure("contactShadow", 300)
    assert air["opacity"] < 0.25 and air["scale"] < 1

def test_pose_anchor_fallback(pure):
    anchors = {"arif-front": {"mouthX": .5, "mouthY": .335, "scale": 1, "rot": 0},
               "arif-angry": {"mouthX": .52, "mouthY": .41, "scale": 1.15, "rot": -3}}
    assert pure("poseAnchor", anchors, "arif-angry")["rot"] == -3
    assert pure("poseAnchor", anchors, "arif-happy")["mouthY"] == .335
    assert pure("poseAnchor", anchors, "mitu-front") is None


# ------------------------------------------- Gemini iteration P2-P5 (2026-12-14)
def test_jump_default_height_135(pure):
    assert abs(pure("jumpPhysics", 0.5)["offsetY"] + 135) < 1e-6

def test_walk_lean_and_talk_bob(pure):
    assert pure("walkLean", False, 1) == 4
    assert pure("walkLean", True, 1) == 10
    assert pure("walkLean", True, -5) == -10
    assert pure("talkHeadBob", 1) == -3
    assert pure("talkHeadBob", 0) == 0

def test_camera_cy_headroom_clamp(pure):
    assert pure("clampCameraCy", 100, 720) == 720 * 0.42
    assert pure("clampCameraCy", 360, 720) == 360
    assert pure("clampCameraCy", 700, 720) == 720 * 0.62

def test_hand_anchor_rot_and_flip(pure):
    a = {"x": 640, "y": 650, "h": 400, "w": 208}
    p = pure("handAnchorPos", a, {"handX": .85, "handY": .55, "offsetX": 12, "offsetY": -35, "rot": -25})
    assert p["rot"] == -25
    pf = pure("handAnchorPos", {**a, "flip": 1}, {"handX": .85, "handY": .55, "rot": -25})
    assert pf["rot"] == 25

# ------------------------------------------- iteration 2 (2026-12-14)
def test_walk_progress_anticipation_and_overshoot(pure):
    assert pure("walkProgress", 0) == 0
    assert pure("walkProgress", 0.05) < 0          # wind-up steps back
    assert abs(pure("walkProgress", 0.1) + 0.035) < 1e-9
    assert pure("walkProgress", 0.95) > 1          # overshoot
    assert abs(pure("walkProgress", 1) - 1) < 1e-9  # settle on target

def test_spring_value_overshoots_and_settles(pure):
    assert pure("springValue", 0) == 0
    assert max(pure("springValue", t / 100) for t in range(1, 60)) > 1
    assert abs(pure("springValue", 3) - 1) < 0.01

def test_resolve_actor_pose_walk_anticipation(pure):
    a = {"img": "arif-front", "x": 220, "y": 650, "h": 470, "anim": "walk:560"}
    wind = pure("resolveActorPose", a, 0.2, 4, 0.2)   # p=0.05 wind-up
    assert wind["x"] < 220 and wind["sy"] < 1
    mid = pure("resolveActorPose", a, 2, 4, 2)
    assert 220 < mid["x"] < 560
    over = pure("resolveActorPose", a, 3.8, 4, 3.8)   # p=0.95 overshoot
    assert over["x"] > 560
    end = pure("resolveActorPose", a, 4, 4, 4)
    assert abs(end["x"] - 560) < 1

def test_animated_hand_anchor_tracks_walk_and_jump(pure):
    hand = {"handX": 0.85, "handY": 0.55, "offsetX": 12, "offsetY": -35, "rot": -25}
    walker = {"img": "arif-front", "x": 220, "y": 650, "h": 470, "anim": "walk:560"}
    p0 = pure("animatedHandAnchorPos", walker, hand, 0.4, 4, 0.4)
    p1 = pure("animatedHandAnchorPos", walker, hand, 2, 4, 2)
    p2 = pure("animatedHandAnchorPos", walker, hand, 4, 4, 4)
    assert p0["x"] < p1["x"] < p2["x"]               # prop travels with actor
    jumper = {"img": "rasel-front", "x": 640, "y": 650, "h": 470, "anim": "jump:640"}
    ground = pure("animatedHandAnchorPos", jumper, hand, 0, 2, 0)
    air = pure("animatedHandAnchorPos", jumper, hand, 1, 2, 1)
    assert air["y"] < ground["y"] - 80               # prop rises on arc

def test_prop_and_rig_share_pose(pure):
    """Hand point derived from resolveActorPose == animatedHandAnchorPos."""
    a = {"img": "arif-front", "x": 300, "y": 650, "h": 400, "anim": "hop"}
    pose = pure("resolveActorPose", a, 0.5, 2, 0.5)
    hand = pure("animatedHandAnchorPos", a, {"handX": 0.5, "handY": 1}, 0.5, 2, 0.5)
    assert abs(hand["x"] - pose["x"]) < 2 and abs(hand["y"] - pose["y"]) < 2

def test_follow_through_lag_capped(pure):
    a = {"img": "puchu-front", "x": 200, "y": 650, "h": 300, "anim": "run:900"}
    ft = pure("followThroughOffset", a, 1, 2, 1)
    assert ft["dx"] < 0 and abs(ft["dx"]) <= 7 and abs(ft["dy"]) <= 7
    idle = pure("followThroughOffset", {**a, "anim": "idle"}, 1, 2, 1)
    assert abs(idle["dx"]) < 0.6

def test_mouth_shape_style_cartoon(pure):
    d = pure("mouthShapeStyle", "D"); c = pure("mouthShapeStyle", "C")
    g = pure("mouthShapeStyle", "G"); h = pure("mouthShapeStyle", "H")
    x = pure("mouthShapeStyle", "X")
    assert d["open"] > c["open"] > x["open"] == 0
    assert d["widthScale"] < c["widthScale"]         # D tall+narrow
    assert g["teeth"] > c["teeth"]                   # G clenched teeth
    assert h["tongue"] > c["tongue"] > 0             # H tongue out

def test_iteration2_wiring():
    rig = (ENGINE_SRC / "CharacterRig.tsx").read_text(encoding="utf-8")
    ep = (ENGINE_SRC / "Episode.tsx").read_text(encoding="utf-8")
    assert "resolveActorPose" in rig and "followThroughOffset" in rig
    assert "animatedHandAnchorPos" in ep and "handAnchorPos(actors" not in ep
    assert "actorTransform" not in rig               # single shared resolver


# ------------------------------------------- validated smoothness (yt04-kan)
def test_derive_eye_y_from_mouth(pure):
    assert pure("deriveEyeY", 0.43, "puchu") == pytest.approx(0.30)
    assert pure("deriveEyeY", 0.335, "arif") == pytest.approx(0.255)
    assert pure("deriveEyeY", 0.02, "arif") == 0.05  # clamped


def test_derive_eye_anchor_spread(pure):
    a = pure("deriveEyeAnchor", {"mouthX": 0.5, "mouthY": 0.43}, "puchu",
             {"eyeX": [0.4, 0.6], "eyeY": 0.3})
    assert a["eyeX"] == [pytest.approx(0.4), pytest.approx(0.6)]
    assert a["eyeY"] == pytest.approx(0.30)
    fb = {"eyeX": [0.425, 0.575], "eyeY": 0.255}
    assert pure("deriveEyeAnchor", None, "arif", fb) == fb


def test_tail_sway_active_bigger_than_idle(pure):
    idle = max(abs(pure("tailSway", t / 10, "idle")["rot"]) for t in range(40))
    run = max(abs(pure("tailSway", t / 10, "run:900")["rot"]) for t in range(40))
    assert run > idle > 0


def test_bat_grip_top_left_pins_handle_on_hand(pure):
    g = pure("propGripTopLeft", 500, 400, 150, "props/prop-cricket-bat.png")
    # grip point (0.86w, 0.16h) lands exactly on the hand (500,400)
    assert g["left"] + 0.86 * g["width"] == pytest.approx(500)
    assert g["top"] + 0.16 * 150 == pytest.approx(400)
    assert g["originX"] == pytest.approx(86)


# ------------------------------------------------------- SVG rig motion
def test_ease_out_back_overshoots(pure):
    assert pure("easeOutBack", 0) == pytest.approx(0)
    assert pure("easeOutBack", 1) == pytest.approx(1)
    assert max(pure("easeOutBack", i / 50) for i in range(51)) > 1.05  # overshoot
    assert pure("overshootValue", 0, 100, 1) == pytest.approx(100)

def test_hit_stop_freezes_then_resumes(pure):
    assert pure("hitStopTime", 5.0, 6.9) == pytest.approx(5.0)
    assert pure("hitStopTime", 6.95, 6.9) == pytest.approx(6.9)   # frozen
    assert pure("hitStopTime", 7.2, 6.9) == pytest.approx(7.075)  # shifted
    assert pure("isHitStop", 6.95, 6.9) is True
    assert pure("isHitStop", 7.2, 6.9) is False

def test_smear_ghosts_only_fast(pure):
    assert pure("smearGhosts", 100) == []
    g = pure("smearGhosts", 600)
    assert len(g) == 3 and all(x["dx"] < 0 for x in g)  # trail behind
    assert g[0]["opacity"] > g[1]["opacity"] > g[2]["opacity"] > 0
    assert g[2]["stretch"] > g[0]["stretch"] > 1

def test_joint_cap_and_layer_order(pure):
    c = pure("jointCap", 44)
    assert c["fillR"] == pytest.approx(22) and c["outlineR"] > c["fillR"]
    assert c["overlap"] == pytest.approx(44 * 0.18)
    src = (ENGINE_SRC / "SvgActor.tsx").read_text(encoding="utf-8")
    assert "joint cap" in src.lower() and "smearGhosts" in src
    assert "hitStopTime" in src and "overshootValue" in src

def test_emotion_face_and_ik_and_profile(pure):
    assert pure("emotionFace","angry")["browTilt"] > 0
    assert pure("emotionFace","surprised")["lid"] > 1
    assert pure("emotionFace","scared")["pupilScale"] < 1
    ik = pure("twoBoneIK", 60, 90, 70, 70, 1)
    assert 0 < ik["jointDeg"] < 180 and ik["reach"] <= 140
    assert pure("profileTransform", 1)["scaleX"] == pytest.approx(0.84)
    assert pure("profileTransform", -1)["scaleX"] == pytest.approx(-0.84)
    src = (ENGINE_SRC / "SvgActor.tsx").read_text(encoding="utf-8")
    assert "emotionFace" in src and "biscuit" in src and "hari" in src

def test_gemini_final_spine_turn_look_parallax(pure):
    sp=pure("spinePose","run",0.1); assert sp["pelvis"]*sp["chest"]<=0  # counter-rotate
    assert pure("turnTransform",0)["back"] is False
    assert pure("turnTransform",180)["back"] is True
    assert abs(pure("turnTransform",90)["scaleX"])<=0.2  # profile squash
    assert abs(pure("lookAtPupil",100,0)["dx"])<=7.001
    par=pure("headParallax",60); assert par["faceDx"]>par["hairDx"]>0
    assert pure("dragOffset",600)["handDeg"]<0  # lag behind motion
    sr=pure("dynamicShadowRim",300,600); assert sr["shadowOpacity"]<pure("dynamicShadowRim",0,0)["shadowOpacity"]
    assert sr["rimOpacity"]>pure("dynamicShadowRim",0,0)["rimOpacity"]
    assert pure("limbSmear",600)[0]["limbsOnly"] is True
    src=(ENGINE_SRC/"SvgActor.tsx").read_text(encoding="utf-8")
    for k in ["rasel","backwards blue cap","limbBand","spinePose","headParallax"]:
        assert k in src
