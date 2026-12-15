#!/usr/bin/env python3
"""Compile acting beats -> engine shot-list.json.

  python3 compile-acting.py <beats.acting.json> [-o shot-list.json]
                            [--validate-shotlist] [--assets DIR]

Without -o the shot-list JSON goes to stdout. --validate-shotlist also
runs tools/validate-shotlist.py logic on the result (asset existence
included) and fails the compile if the timeline would not render.
Exit 0 = ok, 1 = validation errors, 2 = IO/usage.
"""
import os
for _k, _v in {"DO_NOT_TRACK": "1", "REMOTION_TELEMETRY_DISABLED": "1",
               "ORT_DISABLE_TELEMETRY": "1"}.items():
    os.environ.setdefault(_k, _v)

import argparse
import importlib.util
import json
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
from acting import compile_acting, validate_acting  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("beats")
    ap.add_argument("-o", "--out", help="write shot-list here (default stdout)")
    ap.add_argument("--validate-shotlist", action="store_true")
    ap.add_argument("--assets", default=str(TOOLS_DIR.parent
                                            / "assets-library"))
    args = ap.parse_args()
    try:
        data = json.loads(Path(args.beats).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: cannot read {args.beats}: {e}", file=sys.stderr)
        return 2
    rep = validate_acting(data)
    for w in rep.warnings:
        print(f"WARN: {w}", file=sys.stderr)
    if rep.errors:
        for e in rep.errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    shot_data = compile_acting(data)
    if args.validate_shotlist:
        spec = importlib.util.spec_from_file_location(
            "validate_shotlist", TOOLS_DIR / "validate-shotlist.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        srep = mod.validate(shot_data, Path(args.assets), None)
        for w in srep.warnings:
            print(f"WARN(shotlist): {w}", file=sys.stderr)
        if srep.errors:
            for e in srep.errors:
                print(f"ERROR(shotlist): {e}", file=sys.stderr)
            return 1
    text = json.dumps(shot_data, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.out} shots={len(shot_data['shots'])} "
              f"totalDur={shot_data['totalDur']}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
