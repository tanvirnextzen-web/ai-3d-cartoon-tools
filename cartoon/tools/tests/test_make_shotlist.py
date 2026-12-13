"""make-shotlist.py: auto-director timing / camera / SFX-FX rules."""
import json

import pytest


# ------------------------------------------------------------- estimate_dur
@pytest.mark.parametrize("text,expected", [
    ("", 1.2),                 # clamped to minimum beat
    (None, 1.2),
    ("হ্যাঁ", 1.2),             # short line still gets the minimum
    ("ক" * 28, 2.0),           # ~14 chars/sec
    ("ক" * 140, 10.0),
    ("ক" * 1000, 12.0),        # clamped to maximum
])
def test_estimate_dur(make, text, expected):
    assert make.estimate_dur(text) == expected


# ------------------------------------------------------------ load_manifest
def _manifest(tmp_path, payload):
    (tmp_path / "manifest.json").write_text(
        payload if isinstance(payload, str) else json.dumps(payload),
        encoding="utf-8")
    return str(tmp_path)


@pytest.mark.parametrize("payload,expected", [
    (["001_arif.wav", "002_puchu.wav"],
     {0: ["001_arif.wav"], 1: ["002_puchu.wav"]}),
    ({"lines": [{"files": ["a.wav"]}, {"file": "b.wav"}]},
     {0: ["a.wav"], 1: ["b.wav"]}),
    ({"files": ["a.wav", "b.wav"]}, {0: ["a.wav"], 1: ["b.wav"]}),
    ({"001": "a.wav", "002": "b.wav"}, {0: ["a.wav"], 1: ["b.wav"]}),
    ({"lines": [{"index": 5, "files": ["a.wav", "b.wav"]}]},
     {5: ["a.wav", "b.wav"]}),
    ({"lines": [{"speaker": "arif"}]}, {}),  # no file info -> skipped
])
def test_load_manifest_shapes(make, tmp_path, payload, expected):
    assert make.load_manifest(_manifest(tmp_path, payload)) == expected


def test_load_manifest_missing_or_unreadable(make, tmp_path):
    assert make.load_manifest(None) == {}
    assert make.load_manifest(str(tmp_path)) == {}  # no manifest.json
    assert make.load_manifest(_manifest(tmp_path, "{broken")) == {}
    assert any("manifest.json unreadable" in w for w in make.warnings)


# ------------------------------------------------------------ resolve_files
def _touch(tmp_path, *names):
    for name in names:
        (tmp_path / name).touch()
    return str(tmp_path)


def test_resolve_explicit_files_win(make, tmp_path):
    audio = _touch(tmp_path, "custom.wav", "001_arif.wav")
    line = {"files": ["custom.wav"]}
    assert make.resolve_files(line, 0, "arif", {"arif": 1}, audio,
                              {0: ["001_arif.wav"]}) == ["custom.wav"]
    assert make.resolve_files({"file": "one.wav"}, 0, "arif", {},
                              None, {}) == ["one.wav"]


def test_resolve_explicit_missing_falls_back_to_manifest(make, tmp_path):
    # gen-audio renamed the source WAVs; manifest has the real names.
    audio = _touch(tmp_path, "001_arif.wav")
    line = {"files": ["source-name.wav"]}
    assert make.resolve_files(line, 0, "arif", {"arif": 1}, audio,
                              {0: ["001_arif.wav"]}) == ["001_arif.wav"]


def test_resolve_manifest_then_numbered_then_per_speaker(make, tmp_path):
    audio = _touch(tmp_path, "002_puchu.wav", "puchu-2.wav")
    assert make.resolve_files({}, 1, "puchu", {"puchu": 2}, audio,
                              {1: ["from-manifest.wav"]}) == ["from-manifest.wav"]
    # numbered beats per-speaker when both exist
    assert make.resolve_files({}, 1, "puchu", {"puchu": 2}, audio,
                              {}) == ["002_puchu.wav"]


@pytest.mark.parametrize("filename", [
    "003_arif.wav", "003-arif.wav", "003.wav", "03_arif.wav",
    "line-03.wav", "line03.wav", "arif-2.wav",
])
def test_resolve_numbering_conventions(make, tmp_path, filename):
    audio = _touch(tmp_path, filename)
    assert make.resolve_files({}, 2, "arif", {"arif": 2}, audio,
                              {}) == [filename]


def test_resolve_alias_speaker_filename(make, tmp_path):
    audio = _touch(tmp_path, "karim-1.wav")
    assert make.resolve_files({}, 0, "karim-chacha", {"karim-chacha": 1},
                              audio, {}) == ["karim-1.wav"]


def test_resolve_both_duet_needs_pair(make, tmp_path):
    audio = _touch(tmp_path, "puchu-1.wav")
    counts = {"arif": 0, "puchu": 0}
    assert make.resolve_files({}, 0, "both", counts, audio, {}) == []
    _touch(tmp_path, "arif-1.wav")
    assert make.resolve_files({}, 0, "both", counts, audio,
                              {}) == ["puchu-1.wav", "arif-1.wav"]


def test_resolve_nothing_found(make, tmp_path):
    assert make.resolve_files({}, 0, "arif", {"arif": 1},
                              str(tmp_path), {}) == []
    assert make.resolve_files({}, 0, "arif", {"arif": 1}, None, {}) == []


# ------------------------------------------------------------- stage_actors
def _by_img(actors):
    return {a["img"]: a for a in actors}


def test_stage_core_cast_speaker_talks_listener_idles(make, assets):
    actors = _by_img(make.stage_actors("arif", "idle", False, 1, 1, assets))
    assert set(actors) == {"arif-front", "puchu-front"}
    assert actors["arif-front"]["speaking"] is True
    assert actors["arif-front"]["anim"] == "talk"
    assert actors["arif-front"]["x"] == 420
    assert actors["puchu-front"]["speaking"] is False
    assert actors["puchu-front"]["anim"] == "idle"
    assert actors["puchu-front"]["x"] == 760


def test_stage_guest_keeps_arif_puchu_guest_order(make, assets):
    actors = make.stage_actors("rasel", "idle", False, 1, 1, assets)
    assert [a["img"] for a in actors] == [
        "arif-front", "puchu-front", "rasel-front"]
    assert actors[-1]["speaking"] is True and actors[-1]["x"] == 900


def test_stage_both_speakers(make, assets):
    actors = _by_img(make.stage_actors("both", "happy", False, 1, 1, assets))
    assert actors["arif-front"]["x"] == 470
    assert actors["puchu-front"]["x"] == 800
    assert all(a["speaking"] for a in actors.values())


@pytest.mark.parametrize("emotion,anim", [
    ("angry", "fist"), ("frustrated", "facepalm"), ("shocked", "shake"),
    ("laughing", "laugh"), ("excited", "hop"), ("happy", "talk"),
    ("idle", "talk"),
])
def test_stage_emotion_anim(make, assets, emotion, anim):
    actors = _by_img(make.stage_actors("puchu", emotion, False, 1, 1, assets))
    assert actors["puchu-front"]["anim"] == anim
    assert actors["puchu-front"]["emotion"] == emotion


def test_stage_listener_reacts_to_big_emotions(make, assets):
    actors = _by_img(make.stage_actors("arif", "angry", False, 1, 1, assets))
    assert actors["puchu-front"]["anim"] == "shake"
    assert actors["puchu-front"]["emotion"] == "shocked"


def test_stage_punchline_anim(make, assets):
    puchu = _by_img(make.stage_actors("puchu", "idle", True, 1, 1, assets))
    assert puchu["puchu-front"]["anim"] == "kabil"
    arif = _by_img(make.stage_actors("arif", "idle", True, 1, 1, assets))
    assert arif["arif-front"]["anim"] == "fist"
    # An emotion anim outranks the punchline anim.
    angry = _by_img(make.stage_actors("puchu", "laughing", True, 1, 1, assets))
    assert angry["puchu-front"]["anim"] == "laugh"


def test_stage_unknown_speaker_falls_back_to_core_cast(make, assets):
    actors = make.stage_actors("stranger", "idle", False, 1, 1, assets)
    assert [a["img"] for a in actors] == ["arif-front", "puchu-front"]
    assert not any(a["speaking"] for a in actors)
    assert any("unknown speaker 'stranger'" in w for w in make.warnings)


def test_stage_missing_sprite_skips_actor(make, empty_assets):
    assert make.stage_actors("arif", "idle", False, 1, 1, empty_assets) == []
    assert any("missing; skipping actor" in w for w in make.warnings)


def test_stage_scales_to_stage_size(make, assets):
    actors = _by_img(make.stage_actors("arif", "idle", False, 0.5, 0.5, assets))
    assert actors["arif-front"]["x"] == 210
    assert actors["arif-front"]["y"] == 325
    assert actors["arif-front"]["h"] == 230


def test_speaker_x(make):
    actors = [{"x": 100, "speaking": False}, {"x": 760, "speaking": True}]
    assert make.speaker_x(actors, "puchu", 1280) == 760
    assert make.speaker_x([], "puchu", 1280) == 640


# ------------------------------------------------------------- CLI director
def run_director(cli, tmp_path, assets, script, *extra):
    script_path = tmp_path / "script.json"
    script_path.write_text(json.dumps(script, ensure_ascii=False),
                           encoding="utf-8")
    out = tmp_path / "shot-list.json"
    proc = cli("make-shotlist.py", script_path, "--out", out,
               "--assets", assets, *extra)
    data = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    return proc, data


def dialogue_shots(data):
    return [s for s in data["shots"] if s["dialogue"]]


def test_cli_establishing_then_dialogue_timing(cli, tmp_path, assets):
    script = {"title": "টেস্ট", "lines": [
        {"speaker": "arif", "text": "ক" * 28},     # est. 2.0s
        {"speaker": "puchu", "text": "ক" * 14},    # est. 1.2s (clamped)
    ]}
    proc, data = run_director(cli, tmp_path, assets, script)
    assert proc.returncode == 0, proc.stderr
    assert "SHOTLIST_DONE" in proc.stdout
    est, first, second = data["shots"]
    # 1.5s wide establishing shot first, hook = title, nobody speaking.
    assert est["start"] == 0 and est["dur"] == 1.5
    assert est["camera"]["preset"] == "wide"
    assert est["dialogue"] is None and est["hook"] == "টেস্ট"
    assert est["sfx"] == [{"file": "whoosh.wav", "at": 0.1, "vol": 0.4}]
    assert all(not a["speaking"] and a["anim"] == "idle"
               for a in est["actors"])
    # Dialogue dur = estimate + 0.25 pad; shots contiguous, no gaps.
    assert first["start"] == 1.5 and first["dur"] == 2.25
    assert first["dialogue"]["dur"] == 2.0
    assert second["start"] == 3.75 and second["dur"] == 1.45
    assert data["totalDur"] == 5.2
    assert data["totalDur"] == round(
        sum(s["dur"] for s in data["shots"]), 3)
    assert data["fps"] == 24 and data["width"] == 1280


def test_cli_no_establishing_when_disabled(cli, tmp_path, assets):
    script = {"lines": [{"speaker": "arif", "text": "হ্যালো"}]}
    proc, data = run_director(cli, tmp_path, assets, script,
                              "--establishing", "0")
    assert proc.returncode == 0
    assert len(data["shots"]) == 1
    assert data["shots"][0]["start"] == 0


def test_cli_bg_change_reestablishes_and_bg_is_sticky(
        cli, tmp_path, assets):
    script = {"bg": "bg-uthan", "lines": [
        {"speaker": "arif", "text": "এক"},
        {"speaker": "puchu", "text": "দুই", "bg": "bg-rasta"},
        {"speaker": "arif", "text": "তিন"},
    ]}
    proc, data = run_director(cli, tmp_path, assets, script)
    assert proc.returncode == 0, proc.stderr
    bgs = [(s["bg"], s["camera"]["preset"]) for s in data["shots"]]
    assert bgs == [("bg-uthan", "wide"), ("bg-uthan", "medium"),
                   ("bg-rasta", "wide"), ("bg-rasta", "medium"),
                   ("bg-rasta", "medium")]


def test_cli_scene_start_flag_reestablishes(cli, tmp_path, assets):
    script = {"lines": [
        {"speaker": "arif", "text": "এক"},
        {"speaker": "puchu", "text": "দুই", "sceneStart": True},
    ]}
    _, data = run_director(cli, tmp_path, assets, script)
    presets = [s["camera"]["preset"] for s in data["shots"]]
    assert presets == ["wide", "medium", "wide", "medium"]


@pytest.mark.parametrize("line,preset,shake", [
    ({"speaker": "arif", "text": "সাধারণ কথা"}, "medium", None),
    ({"speaker": "arif", "text": "রাগ!", "emotion": "angry"}, "closeup", 6),
    ({"speaker": "puchu", "text": "অবাক!", "emotion": "shocked"},
     "closeup", 6),
    ({"speaker": "puchu", "text": "ভয়!", "emotion": "scared"}, "closeup", 6),
    ({"speaker": "arif", "text": "হতাশ", "emotion": "frustrated"},
     "closeup", 6),
    ({"speaker": "puchu", "text": "পাঞ্চলাইন!", "punchline": True},
     "closeup", None),  # punchline closeup has no shake
    ({"speaker": "puchu", "text": "হাসি", "emotion": "laughing"},
     "medium", None),
])
def test_cli_camera_rules(cli, tmp_path, assets, line, preset, shake):
    _, data = run_director(cli, tmp_path, assets, {"lines": [line]},
                           "--establishing", "0")
    camera = data["shots"][0]["camera"]
    assert camera["preset"] == preset
    assert camera.get("shakeAmp") == shake
    # Camera centred near the speaker's stage x.
    speaker_x = 420 if line["speaker"] == "arif" else 760
    assert camera["cx"] == speaker_x


@pytest.mark.parametrize("emotion,sfx_file,fx_prefix", [
    ("shocked", "gasp.wav", "question:"),
    ("scared", "gasp.wav", "question:"),
    ("angry", "record-scratch.wav", "steam:"),
    ("frustrated", "record-scratch.wav", "steam:"),
    ("confused", "pop.wav", "question:"),
    ("laughing", "boing.wav", "sparkle"),
    ("happy", "sparkle.wav", "sparkle"),
    ("excited", "sparkle.wav", "sparkle"),
    ("sad", "sad-trombone.wav", "tears:"),
    ("crying", "sad-trombone.wav", "tears:"),
    ("dizzy", "slide-whistle-updown.wav", "birds:"),
])
def test_cli_emotion_sfx_fx_injection(
        cli, tmp_path, assets, emotion, sfx_file, fx_prefix):
    line = {"speaker": "puchu", "text": "কথা", "emotion": emotion}
    _, data = run_director(cli, tmp_path, assets, {"lines": [line]},
                           "--establishing", "0")
    shot = data["shots"][0]
    assert [s["file"] for s in shot["sfx"]] == [sfx_file]
    assert shot["sfx"][0]["at"] == 0.05
    assert any(f.startswith(fx_prefix) for f in shot["fx"])
    if fx_prefix.endswith(":"):  # positional fx sits at the speaker's x
        assert f"{fx_prefix}760" in shot["fx"]


def test_cli_disappointed_sfx_without_fx(cli, tmp_path, assets):
    line = {"speaker": "arif", "text": "আহা", "emotion": "disappointed"}
    _, data = run_director(cli, tmp_path, assets, {"lines": [line]},
                           "--establishing", "0")
    shot = data["shots"][0]
    assert [s["file"] for s in shot["sfx"]] == ["sad-trombone.wav"]
    assert shot["fx"] == []


def test_cli_punchline_sfx_only_without_emotion_cue(cli, tmp_path, assets):
    plain = {"speaker": "puchu", "text": "পাঞ্চ!", "punchline": True}
    _, data = run_director(cli, tmp_path, assets, {"lines": [plain]},
                           "--establishing", "0")
    assert [s["file"] for s in data["shots"][0]["sfx"]] == ["boing.wav"]
    assert data["shots"][0]["fx"] == ["stars"]
    # With an emotion cue, the cue wins and no boing/stars are added.
    angry = {**plain, "emotion": "angry"}
    _, data = run_director(cli, tmp_path, assets, {"lines": [angry]},
                           "--establishing", "0")
    assert [s["file"] for s in data["shots"][0]["sfx"]] == [
        "record-scratch.wav"]
    assert "stars" not in data["shots"][0]["fx"]


def test_cli_explicit_camera_actors_sfx_win(cli, tmp_path, assets):
    line = {
        "speaker": "arif", "text": "রাগ!", "emotion": "angry",
        "camera": {"preset": "pan", "panFromX": 100, "panToX": 900},
        "actors": [{"img": "arif-front", "x": 300, "speaking": True}],
        "sfx": [{"file": "record-scratch.wav", "at": 0.5, "vol": 1.0}],
        "fx": ["steam:300"],
    }
    _, data = run_director(cli, tmp_path, assets, {"lines": [line]},
                           "--establishing", "0")
    shot = data["shots"][0]
    assert shot["camera"] == {"preset": "pan", "panFromX": 100, "panToX": 900}
    # Explicit actor kept, missing fields defaulted.
    (actor,) = shot["actors"]
    assert actor["x"] == 300 and actor["y"] == 650 and actor["h"] == 460
    # Cue not duplicated when the explicit sfx/fx already carry it.
    assert shot["sfx"] == [{"file": "record-scratch.wav", "at": 0.5,
                            "vol": 1.0}]
    assert shot["fx"] == ["steam:300"]


def test_cli_missing_sfx_file_skips_cue_with_warning(
        cli, tmp_path, assets):
    (assets / "sfx" / "gasp.wav").unlink()
    line = {"speaker": "puchu", "text": "অবাক!", "emotion": "shocked"}
    proc, data = run_director(cli, tmp_path, assets, {"lines": [line]},
                              "--establishing", "0")
    assert proc.returncode == 0
    assert data["shots"][0]["sfx"] == []
    assert "gasp.wav not in assets-library" in proc.stderr


def test_cli_action_dur_floors_shot_and_action_only_line(
        cli, tmp_path, assets):
    script = {"lines": [
        {"speaker": "arif", "text": "ছোট", "actionDur": 4.0},
        {"speaker": "puchu", "text": "", "actionDur": 2.0},
        {"speaker": "puchu", "text": ""},
    ]}
    _, data = run_director(cli, tmp_path, assets, script,
                           "--establishing", "0")
    shots = data["shots"]
    assert shots[0]["dur"] == 4.0  # action beats dialogue+pad
    assert shots[1]["dur"] == 2.0 and shots[1]["dialogue"] is None
    assert shots[2]["dur"] == 1.5  # default action beat
    assert data["totalDur"] == 7.5


def test_cli_pad_flag(cli, tmp_path, assets):
    script = {"lines": [{"speaker": "arif", "text": "ক" * 28}]}
    _, data = run_director(cli, tmp_path, assets, script,
                           "--establishing", "0", "--pad", "0.5")
    assert data["shots"][0]["dur"] == 2.5


def test_cli_alias_speaker_and_bare_list_script(cli, tmp_path, assets):
    script = [{"speaker": "karim", "text": "আসসালামু আলাইকুম"}]
    proc, data = run_director(cli, tmp_path, assets, script,
                              "--establishing", "0")
    assert proc.returncode == 0, proc.stderr
    shot = data["shots"][0]
    assert shot["dialogue"]["speaker"] == "karim"
    speaking = [a for a in shot["actors"] if a["speaking"]]
    assert [a["img"] for a in speaking] == ["karim-chacha-front"]


def test_cli_missing_audio_fails_unless_allowed(cli, tmp_path, assets):
    audio = tmp_path / "audio"
    audio.mkdir()
    script = {"lines": [{"speaker": "arif", "text": "কথা বলো"}]}
    proc, _ = run_director(cli, tmp_path, assets, script,
                           "--audio-dir", audio)
    assert proc.returncode == 1
    assert "missing audio" in proc.stderr
    proc, data = run_director(cli, tmp_path, assets, script,
                              "--audio-dir", audio, "--allow-missing-audio")
    assert proc.returncode == 0 and data is not None


def test_cli_empty_script_exits_2(cli, tmp_path, assets):
    proc, _ = run_director(cli, tmp_path, assets, {"lines": []})
    assert proc.returncode == 2
    assert "no non-empty lines" in proc.stderr


def test_cli_output_passes_validator(cli, tmp_path, assets, validate):
    """Director output must satisfy the validator against the same
    asset tree — the two tools share one schema."""
    # Explicit files (as gen-audio would produce): with no audio at all
    # the director emits dialogue.files=[] which the validator rejects.
    script = {"title": "পুচুর উল্টা বুঝ", "lines": [
        {"speaker": "arif", "text": "পুচু, মাথা ঠান্ডা রাখো!",
         "files": ["001_arif.wav"]},
        {"speaker": "puchu", "text": "ঠিক আছে!", "emotion": "excited",
         "punchline": True, "files": ["002_puchu.wav"]},
        {"speaker": "karim", "text": "কী হইলো?", "emotion": "confused",
         "bg": "bg-rasta", "files": ["003_karim.wav"]},
    ]}
    proc, data = run_director(cli, tmp_path, assets, script)
    assert proc.returncode == 0, proc.stderr
    rep = validate.validate(data, assets, None)
    assert rep.errors == []
    assert rep.warnings == []
