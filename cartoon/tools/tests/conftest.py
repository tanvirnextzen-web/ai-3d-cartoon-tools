"""Shared fixtures for cartoon pipeline unit tests.

No telemetry, no rendering, no network: asset trees are empty files in
tmp dirs (the tools only check existence), audio is estimated from text
or faked with empty files, and the engine's pure TS logic is exercised
through Node's built-in type-stripping against the real source file.
"""
import os

# Telemetry opt-out (Tanvir 2026-12-13) — before importing anything else.
for _k, _v in {
    "ORT_DISABLE_TELEMETRY": "1", "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "POWERSHELL_TELEMETRY_OPTOUT": "1",
    "POWERSHELL_UPDATECHECK": "Off", "AZURE_CORE_COLLECT_TELEMETRY": "0",
    "VSCODE_TELEMETRY_DISABLED": "1", "DO_NOT_TRACK": "1",
    "REMOTION_TELEMETRY_DISABLED": "1", "HYPERFRAMES_TELEMETRY_DISABLED": "1",
}.items():
    os.environ.setdefault(_k, _v)

import copy
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS_DIR = Path(__file__).resolve().parent.parent
CARTOON_DIR = TOOLS_DIR.parent
ENGINE_SRC = CARTOON_DIR / "engine" / "src"
PURE_TS = ENGINE_SRC / "pure.ts"


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, TOOLS_DIR / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


validate_mod = _load("validate_shotlist", "validate-shotlist.py")
make_mod = _load("make_shotlist", "make-shotlist.py")


@pytest.fixture()
def validate():
    return validate_mod


@pytest.fixture()
def make():
    make_mod.warnings.clear()
    return make_mod


# ---------------------------------------------------------------- assets
# Every file the auto-director / validator may look for in a happy-path
# run. Empty files: existence is all the tools check.
ASSET_FILES = [
    "backgrounds/bg-uthan.png",
    "backgrounds/bg-rasta.png",
    "backgrounds/bg-chadokan.png",
    "characters/arif-front.png",
    "characters/puchu-front.png",
    "characters/rasel-front.png",
    "characters/karim-chacha-front.png",
    "characters/ma-front.png",
    "characters/mitu-front.png",
    "characters/rahim-dadu-front.png",
    "characters/mini-front.png",
    "characters/bhulu-front.png",
    "expressions/arif-angry.png",
    "mouths/arif-A.png",
    "mouths/arif-X.png",
    "props/prop-kettle.png",
] + [f"sfx/{name}" for name in {
    "whoosh.wav", "boing.wav", "gasp.wav", "record-scratch.wav",
    "pop.wav", "sparkle.wav", "sad-trombone.wav",
    "slide-whistle-updown.wav",
}]


def build_assets(root: Path, files=ASSET_FILES) -> Path:
    for rel in files:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
    return root


@pytest.fixture()
def assets(tmp_path):
    """A complete fake assets-library in a tmp dir."""
    return build_assets(tmp_path / "assets-library")


@pytest.fixture()
def empty_assets(tmp_path):
    root = tmp_path / "empty-assets"
    root.mkdir()
    return root


# ------------------------------------------------------------ shot-lists
def valid_shot(**over):
    shot = {
        "start": 0.0,
        "dur": 2.0,
        "bg": "bg-uthan",
        "camera": {"preset": "medium", "cx": 420, "cy": 380},
        "actors": [
            {"img": "arif-front", "x": 420, "y": 650, "h": 460,
             "anim": "talk", "flip": 0, "emotion": "idle",
             "speaking": True},
            {"img": "puchu-front", "x": 760, "y": 650, "h": 330,
             "anim": "idle", "flip": 0, "emotion": "happy",
             "speaking": False},
        ],
        "props": [{"img": "prop-kettle", "x": 600, "y": 650, "h": 120}],
        "fx": ["sparkle"],
        "dialogue": {"speaker": "arif", "text": "পুচু, শোনো!",
                     "files": ["001_arif.wav"], "dur": 1.5, "index": 0},
        "sfx": [{"file": "pop.wav", "at": 0.05, "vol": 0.5}],
    }
    shot.update(over)
    return shot


def valid_shotlist(**over):
    """Two contiguous shots, totalDur == sum(dur) == last end."""
    second = valid_shot(start=2.0, dur=3.0,
                         camera={"preset": "closeup", "cx": 760, "cy": 360},
                         dialogue={"speaker": "puchu", "text": "হ্যাঁ আরিফ ভাই!",
                                   "files": ["002_puchu.wav"], "dur": 2.5,
                                   "index": 1},
                         fx=[], sfx=[])
    data = {"fps": 24, "width": 1280, "height": 720,
            "totalDur": 5.0, "shots": [valid_shot(), second]}
    data.update(over)
    return data


@pytest.fixture()
def shotlist():
    return copy.deepcopy(valid_shotlist())


@pytest.fixture()
def make_shot():
    return valid_shot


# ------------------------------------------------------------------- CLI
def run_cli(script, *args):
    env = {**os.environ, "DO_NOT_TRACK": "1",
           "REMOTION_TELEMETRY_DISABLED": "1"}
    return subprocess.run(
        [sys.executable, str(TOOLS_DIR / script), *map(str, args)],
        capture_output=True, text=True, env=env, timeout=60)


@pytest.fixture()
def cli():
    return run_cli


# ------------------------------------------------- engine pure TS via Node
class _NodePure:
    """One persistent Node worker evaluating engine/src/pure.ts calls
    over stdin/stdout JSON lines. This tests the real render logic, not
    a Python replica that could drift from it."""

    def __init__(self):
        self.proc = None
        self.cache = {}

    def _start(self):
        if not shutil.which("node"):
            pytest.skip("node not available for engine pure-logic tests")
        code = (
            # file:// URL so the ESM loader accepts Windows drive paths too
            f"import * as pure from {json.dumps(Path(PURE_TS).resolve().as_uri())};\n"
            "import readline from 'node:readline';\n"
            "const rl = readline.createInterface({input: process.stdin});\n"
            "rl.on('line', (line) => {\n"
            "  const {fn, args} = JSON.parse(line);\n"
            "  console.log(JSON.stringify(pure[fn](...args)));\n"
            "});\n"
        )
        self.proc = subprocess.Popen(
            # strip-types: Node <22.18 (e.g. Windows dev box) needs it for
            # .ts; newer Node has it on by default and accepts the flag.
            ["node", "--experimental-strip-types",
             "--disable-warning=ExperimentalWarning",
             "--input-type=module", "-e", code],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
            env={**os.environ, "DO_NOT_TRACK": "1"})

    def __call__(self, fn, *args):
        key = (fn, json.dumps(args, ensure_ascii=False, sort_keys=True))
        if key in self.cache:
            return self.cache[key]
        if self.proc is None:
            self._start()
        self.proc.stdin.write(
            json.dumps({"fn": fn, "args": args}, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        assert line, f"node pure.{fn} died: {self.proc.stderr.read()}"
        result = json.loads(line)
        self.cache[key] = result
        return result


pure_call = _NodePure()


@pytest.fixture(scope="session")
def pure():
    return pure_call
