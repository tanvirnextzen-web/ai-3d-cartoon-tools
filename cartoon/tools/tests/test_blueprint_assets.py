"""Blueprint completion assets: eyes_closed, candidate poses, BGM count."""
from pathlib import Path

LIB = Path(__file__).resolve().parents[2] / "assets-library"


def test_eyes_closed_overlays_exist():
    for char in ("arif", "puchu", "rasel", "karim-chacha"):
        assert (LIB / "eyes" / f"{char}-eyes-closed.png").stat().st_size > 0


def test_candidate_expression_and_walk_poses_exist():
    poses = LIB / "candidates" / "poses"
    for name in ("rasel-angry", "rasel-laughing", "rasel-shocked",
                 "karim-chacha-angry", "karim-chacha-laughing",
                 "karim-chacha-shocked"):
        assert (poses / f"{name}.png").stat().st_size > 0
    for char in ("arif", "rasel", "karim-chacha"):
        for i in (1, 2, 3):
            assert (poses / f"{char}-walk-{i}.png").stat().st_size > 0


def test_bgm_library_has_4_to_5_real_wav():
    bgm = sorted((LIB / "sfx").glob("bgm-*.wav"))
    assert 4 <= len(bgm) <= 5
    sources = (LIB / "sfx" / "SOURCES.md").read_text()
    for f in bgm:
        assert f.name in sources
