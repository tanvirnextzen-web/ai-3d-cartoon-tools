"""Body-part FK rig: parts, anchors, neutral fidelity, pure FK math."""
import json
import subprocess
from pathlib import Path

from PIL import Image

CARTOON = Path(__file__).resolve().parents[2]
ASSETS = CARTOON / "assets-library"
ANCHORS = json.loads((ASSETS / "characters" / "anchors.json").read_text())
RIGS = ANCHORS["bodyParts"]


def test_rigs_cover_arif_and_puchu_parts():
    assert {"head", "torso", "upperArmL", "lowerArmR", "handL",
            "upperLegR", "lowerLegL", "footR"} <= set(RIGS["arif"]["parts"])
    assert {"head", "body", "earL", "earR", "tail", "frontUpperL",
            "frontLowerR", "pawL", "hindLegR", "hindPawL"} <= set(RIGS["puchu"]["parts"])


def test_part_files_exist_both_variants():
    for char, rig in RIGS.items():
        for name in rig["parts"]:
            for variant in (char, f"{char}-mouthless"):
                p = ASSETS / "parts" / variant / f"{name}.png"
                assert p.exists(), p
                assert list(Image.open(p).size) == rig["size"]


def test_pivots_in_range_and_parents_valid():
    for rig in RIGS.values():
        for name, part in rig["parts"].items():
            assert all(0 <= v <= 1 for v in part["pivot"]), name
            assert part["parent"] is None or part["parent"] in rig["parts"], name
            assert len(part["polygon"]) >= 3, name


def test_fk_tree_single_root_no_cycles():
    for rig in RIGS.values():
        roots = [n for n, p in rig["parts"].items() if p["parent"] is None]
        assert len(roots) == 1
        for name in rig["parts"]:
            seen, cur = set(), name
            while rig["parts"][cur]["parent"] is not None:
                cur = rig["parts"][cur]["parent"]
                assert cur not in seen
                seen.add(cur)


def _mae(a, b):
    return sum(abs(x - y) for x, y in zip(a.tobytes(), b.tobytes())) / len(a.tobytes())


def test_neutral_assembly_matches_locked_art():
    # Arif: near-identical (joint caps peek slightly at shoulders).
    # Puchu: baked ground shadow is excluded on purpose (engine draws
    # its own), so allow a larger but bounded diff.
    limits = {"arif": 1.8, "puchu": 4.0}
    for char, rig in RIGS.items():
        orig = Image.open(ASSETS / "characters" / f"{char}-front.png").convert("RGBA")
        canvas = Image.new("RGBA", orig.size, (0, 0, 0, 0))
        for name in sorted(rig["parts"], key=lambda n: rig["parts"][n]["z"]):
            canvas.alpha_composite(Image.open(ASSETS / "parts" / char / f"{name}.png"))
        assert _mae(canvas, orig) < limits[char], char


def test_pure_fk_and_poses_via_node():
    js = """
import {fkPoint, rotatePoint, bodyPoseForAnim, clampJoint} from './engine/src/pure.ts';
const assert = (c, m) => { if (!c) throw new Error(m); };
// 90deg about origin: (1,0) -> (0,1)
let p = rotatePoint(1, 0, 0, 0, 90);
assert(Math.abs(p.x) < 1e-9 && Math.abs(p.y - 1) < 1e-9, 'rotate');
// FK: wrist point carried by elbow then shoulder (both 90deg about origin-ish pivots)
p = fkPoint([0.1, 0.7], [{pivot:[0.2,0.43],deg:90},{pivot:[0.12,0.58],deg:90}]);
assert(Number.isFinite(p.x) && Number.isFinite(p.y), 'fk finite');
// zero chain = identity
p = fkPoint([0.3, 0.4], [{pivot:[0.5,0.5],deg:0}]);
assert(Math.abs(p.x-0.3)<1e-9 && Math.abs(p.y-0.4)<1e-9, 'identity');
const wave = bodyPoseForAnim('wave', 0.25);
assert(wave.upperArmR < -100 && 'lowerArmR' in wave && 'head' in wave, 'wave pose');
const walk = bodyPoseForAnim('walk', 0.3);
assert(Math.sign(walk.upperLegL) !== Math.sign(walk.upperLegR) || walk.upperLegL===0, 'opposite legs');
assert(walk.lowerLegL >= 0 && walk.lowerLegR >= 0, 'knee bends one way');
assert(clampJoint(80, 50) === 50 && clampJoint(-80, 50) === -50, 'clamp');
console.log('ok');
"""
    # strip-types: Node <22.18 needs it for .ts (see conftest _NodePure)
    r = subprocess.run(["node", "--experimental-strip-types",
                        "--disable-warning=ExperimentalWarning",
                        "--input-type=module", "-e", js],
                       cwd=CARTOON, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert "ok" in r.stdout


def test_joint_caps_cover_every_pivot():
    # Every non-root joint pivot must be opaque in the parent layer or
    # the child's own layer (the painted overlap cap), so rotating the
    # child to a big angle cannot tear a transparent hole at the joint.
    for char, rig in RIGS.items():
        W, H = rig["size"]
        for name, part in rig["parts"].items():
            if part["parent"] is None:
                continue
            x = min(W - 1, int(part["pivot"][0] * W))
            y = min(H - 1, int(part["pivot"][1] * H))
            covered = False
            for layer in (part["parent"], name):
                im = Image.open(
                    ASSETS / "parts" / char / f"{layer}.png").convert("RGBA")
                # cap is an ellipse around the pivot: check a small disc
                for dy in range(-3, 4):
                    for dx in range(-3, 4):
                        if im.getpixel((x + dx, y + dy))[3] > 200:
                            covered = True
            assert covered, (char, name)
