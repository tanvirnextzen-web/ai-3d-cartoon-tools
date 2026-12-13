"""validate-shotlist.py: schema / asset / timing validation."""
import json

import pytest


def errors(validate, data, assets, audio_dir=None):
    return validate.validate(data, assets, audio_dir).errors


def warnings(validate, data, assets, audio_dir=None):
    return validate.validate(data, assets, audio_dir).warnings


def any_match(messages, needle):
    return any(needle in m for m in messages)


# ------------------------------------------------------------------ valid
def test_valid_shotlist_passes_clean(validate, shotlist, assets):
    rep = validate.validate(shotlist, assets, None)
    assert rep.errors == []
    assert rep.warnings == []


def test_valid_with_audio_dir_and_files_present(
        validate, shotlist, assets, tmp_path):
    for name in ("001_arif.wav", "002_puchu.wav"):
        (tmp_path / name).touch()
    assert errors(validate, shotlist, assets, str(tmp_path)) == []


def test_establishing_shot_with_null_dialogue_is_valid(
        validate, shotlist, assets):
    shotlist["shots"][0]["dialogue"] = None
    assert errors(validate, shotlist, assets) == []


def test_full_paths_and_png_suffix_accepted(validate, shotlist, assets):
    shotlist["shots"][0]["bg"] = "backgrounds/bg-uthan.png"
    shotlist["shots"][0]["actors"][0]["img"] = "characters/arif-front.png"
    shotlist["shots"][0]["props"][0]["img"] = "props/prop-kettle.png"
    assert errors(validate, shotlist, assets) == []


# ----------------------------------------------------------- missing assets
@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["shots"][0].update(bg="bg-nowhere"),
     "background backgrounds/bg-nowhere.png not in assets-library"),
    (lambda s: s["shots"][0]["actors"][0].update(img="ghost-front"),
     "sprite characters/ghost-front.png not in assets-library"),
    (lambda s: s["shots"][0]["props"][0].update(img="prop-ghost"),
     "prop props/prop-ghost.png not in assets-library"),
    (lambda s: s["shots"][0].update(
        sfx=[{"file": "nope.wav", "at": 0, "vol": 0.5}]),
     "sfx/nope.wav not in assets-library"),
    (lambda s: s["shots"][0]["actors"][0].update(
        expressionImg="expressions/arif-ghost.png"),
     "expressionImg expressions/arif-ghost.png missing"),
    (lambda s: s["shots"][0]["actors"][0].update(
        expressionImgs={"angry": "expressions/ghost.png"}),
     "expressionImgs[angry] expressions/ghost.png missing"),
    (lambda s: s["shots"][0]["actors"][0].update(
        mouthImgs={"A": "mouths/ghost-A.png"}),
     "mouthImgs[A] mouths/ghost-A.png missing"),
])
def test_missing_asset_is_error(validate, shotlist, assets, mutate, needle):
    mutate(shotlist)
    assert any_match(errors(validate, shotlist, assets), needle)


def test_missing_dialogue_file_is_error_with_audio_dir(
        validate, shotlist, assets, tmp_path):
    errs = errors(validate, shotlist, assets, str(tmp_path))
    assert any_match(errs, "dialogue file 001_arif.wav not in --audio-dir")
    assert any_match(errs, "dialogue file 002_puchu.wav not in --audio-dir")


def test_dialogue_files_not_checked_without_audio_dir(
        validate, shotlist, assets):
    # No --audio-dir: file existence is the mixer's problem, not ours.
    assert errors(validate, shotlist, assets, None) == []


# ------------------------------------------------------ enums: bad values
def test_bad_emotion_is_warning_not_error(validate, shotlist, assets):
    shotlist["shots"][0]["actors"][0]["emotion"] = "furious"
    rep = validate.validate(shotlist, assets, None)
    assert rep.errors == []
    assert any_match(rep.warnings, "unknown emotion 'furious'")


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["shots"][0]["actors"][0].update(anim="dance"),
     "unknown anim 'dance'"),
    (lambda s: s["shots"][0].update(fx=["confetti"]),
     "unknown fx 'confetti'"),
    (lambda s: s["shots"][0]["dialogue"].update(speaker="stranger"),
     "unknown speaker 'stranger'"),
    (lambda s: s["shots"][0]["actors"][0].update(phoneme="Z"),
     "phoneme 'Z' not in A-H/X"),
    (lambda s: s["shots"][0]["actors"][0].update(
        mouthImgs={"Z": "mouths/arif-A.png"}),
     "mouthImgs key 'Z' not a mouth shape"),
    (lambda s: s["shots"][0]["props"][0].update(layer="back"),
     "layer should be mid|fg"),
    (lambda s: s["shots"][0]["actors"][0].update(anim="walk"),
     "needs numeric target x"),
    (lambda s: s["shots"][0]["actors"][0].update(anim="walk:soon"),
     "needs numeric target x"),
])
def test_unknown_enum_values_warn(validate, shotlist, assets, mutate, needle):
    mutate(shotlist)
    rep = validate.validate(shotlist, assets, None)
    assert rep.errors == []
    assert any_match(rep.warnings, needle)


def test_walk_with_numeric_target_is_fine(validate, shotlist, assets):
    shotlist["shots"][0]["actors"][0]["anim"] = "walk:900"
    assert warnings(validate, shotlist, assets) == []


def test_unknown_camera_preset_is_error(validate, shotlist, assets):
    shotlist["shots"][0]["camera"]["preset"] = "dutch-angle"
    assert any_match(errors(validate, shotlist, assets),
                     "unknown camera preset 'dutch-angle'")


@pytest.mark.parametrize("preset", ["wide", "medium", "closeup", "pan", "shake"])
def test_known_camera_presets_pass(validate, shotlist, assets, preset):
    shotlist["shots"][0]["camera"]["preset"] = preset
    assert errors(validate, shotlist, assets) == []


# ------------------------------------------------------------------ timing
def test_overlapping_shots_are_error(validate, shotlist, assets):
    shotlist["shots"][1]["start"] = 1.0  # previous ends at 2.0
    assert any_match(errors(validate, shotlist, assets),
                     "overlaps previous shot")


def test_non_monotonic_starts_are_error(validate, shotlist, assets):
    shotlist["shots"][0].update(start=3.0)
    shotlist["shots"][1].update(start=0.0)
    assert any_match(errors(validate, shotlist, assets), "overlaps")


def test_tiny_overlap_within_tolerance_passes(validate, shotlist, assets):
    # TOL = 0.06s (~1.5 frames at 24fps): rounding jitter is not an error.
    shotlist["shots"][1]["start"] = 2.0 - validate.TOL / 2
    assert not any_match(errors(validate, shotlist, assets), "overlaps")


def test_gap_between_shots_warns(validate, shotlist, assets):
    shotlist["shots"][1]["start"] = 2.5
    shotlist["totalDur"] = 5.5  # matches last end, not the duration sum
    rep = validate.validate(shotlist, assets, None)
    assert any_match(rep.warnings, "gap 0.500s after previous shot")
    # A gap can never satisfy totalDur == sum(dur) == last end at once.
    assert any_match(rep.errors, "totalDur 5.5 != sum of shot durations")


def test_first_shot_not_at_zero_warns(validate, shotlist, assets):
    for shot in shotlist["shots"]:
        shot["start"] += 1.0
    shotlist["totalDur"] = 6.0
    assert any_match(warnings(validate, shotlist, assets),
                     "first shot starts at 1.0, not 0")
    assert any_match(errors(validate, shotlist, assets),
                     "totalDur 6.0 != sum of shot durations")


def test_total_dur_mismatch_is_error(validate, shotlist, assets):
    shotlist["totalDur"] = 9.0
    errs = errors(validate, shotlist, assets)
    assert any_match(errs, "totalDur 9.0 != sum of shot durations 5.000")
    assert any_match(errs, "last shot ends 5.000 but totalDur is 9.0")


def test_dialogue_longer_than_shot_is_error(validate, shotlist, assets):
    shotlist["shots"][0]["dialogue"]["dur"] = 2.5  # shot dur is 2.0
    assert any_match(errors(validate, shotlist, assets),
                     "dialogue dur 2.5 exceeds shot dur 2.0")


def test_sfx_after_shot_end_warns(validate, shotlist, assets):
    shotlist["shots"][0]["sfx"] = [{"file": "pop.wav", "at": 99, "vol": 0.5}]
    assert any_match(warnings(validate, shotlist, assets),
                     "is after shot ends")


# ------------------------------------------------------------ schema shape
@pytest.mark.parametrize("data", [None, [], "shotlist", 42])
def test_top_level_must_be_object(validate, assets, data):
    assert errors(validate, data, assets) == ["top level is not a JSON object"]


@pytest.mark.parametrize("shots", [None, [], "two", {}])
def test_shots_must_be_nonempty_array(validate, shotlist, assets, shots):
    shotlist["shots"] = shots
    assert any_match(errors(validate, shotlist, assets),
                     "shots must be a non-empty array")


@pytest.mark.parametrize("field", ["start", "dur", "bg", "camera",
                                   "actors", "props", "fx", "dialogue"])
def test_missing_shot_field_is_error(validate, shotlist, assets, field):
    del shotlist["shots"][0][field]
    assert any_match(errors(validate, shotlist, assets),
                     f"missing required field '{field}'")


@pytest.mark.parametrize("field", ["img", "x", "y", "h"])
def test_missing_actor_field_is_error(validate, shotlist, assets, field):
    del shotlist["shots"][0]["actors"][0][field]
    assert any_match(errors(validate, shotlist, assets),
                     f"actor missing required field '{field}'")


@pytest.mark.parametrize("over,needle", [
    ({"totalDur": None}, "totalDur must be a positive number"),
    ({"totalDur": 0}, "totalDur must be a positive number"),
    ({"totalDur": "5"}, "totalDur must be a positive number"),
    ({"fps": 0}, "fps must be a positive number"),
    ({"width": -1280}, "width must be a positive number"),
    ({"height": True}, "height must be a positive number"),  # bool != number
])
def test_bad_top_level_numbers(validate, shotlist, assets, over, needle):
    shotlist.update(over)
    assert any_match(errors(validate, shotlist, assets), needle)


def test_fps_not_24_warns(validate, shotlist, assets):
    shotlist["fps"] = 30
    rep = validate.validate(shotlist, assets, None)
    assert rep.errors == []
    assert any_match(rep.warnings, "fps=30; engine standard is 24")


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["shots"][0].update(start=-1), "start must be a number >= 0"),
    (lambda s: s["shots"][0].update(dur=0), "dur must be a number > 0"),
    (lambda s: s["shots"][0].update(dur="2"), "dur must be a number > 0"),
    (lambda s: s["shots"][0]["actors"][0].update(h=0), "actor h must be > 0"),
    (lambda s: s["shots"][0]["actors"][0].update(x="left"),
     "actor x must be a number"),
    (lambda s: s["shots"][0].update(camera="medium"),
     "camera must be an object"),
    (lambda s: s["shots"][0]["camera"].update(cx="middle"),
     "camera.cx must be a number"),
    (lambda s: s["shots"][0].update(actors={}), "actors must be an array"),
    (lambda s: s["shots"][0].update(fx=[42]), "fx entries must be strings"),
    (lambda s: s["shots"][0].update(dialogue="hello"),
     "dialogue must be an object or null"),
    (lambda s: s["shots"][0]["dialogue"].update(files=[]),
     "dialogue.files must be a non-empty array"),
    (lambda s: s["shots"][0]["dialogue"].update(dur=0),
     "dialogue.dur must be > 0"),
    (lambda s: s["shots"][0].update(sfx=[{"at": 0}]),
     "sfx entry needs a file string"),
    (lambda s: s["shots"][0].update(
        sfx=[{"file": "pop.wav", "at": -1}]), "at must be a number >= 0"),
])
def test_wrong_typed_fields_are_errors(
        validate, shotlist, assets, mutate, needle):
    mutate(shotlist)
    assert any_match(errors(validate, shotlist, assets), needle)


def test_offstage_and_zoom_warn_not_error(validate, shotlist, assets):
    shotlist["shots"][0]["actors"][0].update(x=9999, y=-50)
    shotlist["shots"][0]["camera"].update(zoomFrom=9.0, cx=9999)
    rep = validate.validate(shotlist, assets, None)
    assert rep.errors == []
    assert any_match(rep.warnings, "far off-stage")
    assert any_match(rep.warnings, "camera.zoomFrom=9.0 outside 0.4-3.0")


def test_empty_actors_and_empty_dialogue_text_warn(
        validate, shotlist, assets):
    shotlist["shots"][0]["actors"] = []
    shotlist["shots"][0]["dialogue"]["text"] = "  "
    rep = validate.validate(shotlist, assets, None)
    assert any_match(rep.warnings, "no actors on stage")
    assert any_match(rep.warnings, "dialogue text empty/missing")


# --------------------------------------------------------------------- CLI
def _write(tmp_path, data):
    p = tmp_path / "shot-list.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


def test_cli_valid_exits_0(cli, shotlist, assets, tmp_path):
    proc = cli("validate-shotlist.py", _write(tmp_path, shotlist),
               "--assets", assets)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout and "errors=0" in proc.stdout


def test_cli_error_exits_1(cli, shotlist, assets, tmp_path):
    shotlist["shots"][1]["start"] = 0.5  # overlap
    proc = cli("validate-shotlist.py", _write(tmp_path, shotlist),
               "--assets", assets)
    assert proc.returncode == 1
    assert "FAIL" in proc.stdout and "overlaps" in proc.stdout


def test_cli_warning_passes_unless_strict(cli, shotlist, assets, tmp_path):
    shotlist["shots"][0]["actors"][0]["emotion"] = "furious"
    path = _write(tmp_path, shotlist)
    assert cli("validate-shotlist.py", path, "--assets", assets).returncode == 0
    strict = cli("validate-shotlist.py", path, "--assets", assets, "--strict")
    assert strict.returncode == 1
    assert "WARN:" in strict.stdout


def test_cli_unreadable_file_exits_2(cli, assets, tmp_path):
    proc = cli("validate-shotlist.py", tmp_path / "missing.json",
               "--assets", assets)
    assert proc.returncode == 2
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert cli("validate-shotlist.py", bad, "--assets", assets).returncode == 2


def test_cli_json_report(cli, shotlist, assets, tmp_path):
    shotlist["shots"][0]["bg"] = "bg-nowhere"
    proc = cli("validate-shotlist.py", _write(tmp_path, shotlist),
               "--assets", assets, "--json")
    assert proc.returncode == 1
    report = json.loads(proc.stdout)
    assert report["ok"] is False
    assert report["shots"] == 2 and report["totalDur"] == 5.0
    assert any("bg-nowhere" in e for e in report["errors"])
