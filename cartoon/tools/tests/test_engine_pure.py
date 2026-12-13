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
