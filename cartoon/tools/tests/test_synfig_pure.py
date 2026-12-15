"""Synfig PNG-sequence timing + dialogue startOffset in engine/src/pure.ts
(real TS via Node type-stripping, same harness as test_engine_pure)."""
import pytest


@pytest.mark.parametrize("local,seq,start_from,expected", [
    (0, {}, 0, 1),                       # default startFrame 1, 24fps
    (0.5, {}, 0, 13),                    # 12 frames in
    (1.0, {"fps": 12}, 0, 13),           # sequence fps honoured
    (0, {"startFrame": 0}, 0, 0),        # 0-based exports
    (10, {"frames": 72}, 0, 72),         # hold last frame past end
    (10, {"frames": 72, "loop": True}, 0, 25),   # 240 % 72 = 24 -> +1
    (0, {"frames": 72}, 1.2, 29),        # reaction split: clock continues
    (-1, {}, 0, 1),                      # negative local clamps
])
def test_png_sequence_frame(pure, local, seq, start_from, expected):
    assert pure("pngSequenceFrame", local, seq, 24, start_from) == expected


@pytest.mark.parametrize("pattern,frame,expected", [
    ("clips/x/frame-{frame}.png", 1, "clips/x/frame-0001.png"),
    ("clips/x/frame-{frame}.png", 123, "clips/x/frame-0123.png"),
    ("clips/x/frame-%04d.png", 7, "clips/x/frame-0007.png"),
    ("clips/x/frame-%d.png", 7, "clips/x/frame-7.png"),
    ("clips/x/frame-%06d.png", 7, "clips/x/frame-000007.png"),
])
def test_format_frame_pattern(pure, pattern, frame, expected):
    assert pure("formatFramePattern", pattern, frame) == expected


def test_dialogue_amp_start_offset(pure):
    env = {"fps": 10, "envelopes": {"a.wav": [0.1] * 10 + [0.9] * 10}}
    dlg = {"text": "x", "files": ["a.wav"], "dur": 2.0}
    assert pure("dialogueAmp", env, dlg, 0.5) == pytest.approx(0.1)
    # Same instant reached via a reaction split at 1.2s + 0.3 local.
    split = {**dlg, "startOffset": 1.2, "continues": True}
    assert pure("dialogueAmp", env, split, 0.3) == pytest.approx(0.9)
