#!/usr/bin/env python3
"""Validate an acting-beats JSON file (acting/acting-beats.schema.json).

  python3 validate-acting.py <beats.acting.json> [--strict] [--json]

Exit 0 = pass (warnings allowed unless --strict), 1 = errors, 2 = IO.
"""
import os
for _k, _v in {"DO_NOT_TRACK": "1", "REMOTION_TELEMETRY_DISABLED": "1",
               "ORT_DISABLE_TELEMETRY": "1"}.items():
    os.environ.setdefault(_k, _v)

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acting import validate_acting  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("beats")
    ap.add_argument("--strict", action="store_true",
                    help="warnings also fail")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        data = json.loads(Path(args.beats).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: cannot read {args.beats}: {e}", file=sys.stderr)
        return 2
    rep = validate_acting(data)
    ok = rep.ok and not (args.strict and rep.warnings)
    n = len(data.get("beats") or []) if isinstance(data, dict) else 0
    if args.json:
        print(json.dumps({"file": args.beats, "ok": ok, "beats": n,
                          "errors": rep.errors,
                          "warnings": rep.warnings},
                         ensure_ascii=False, indent=1))
    else:
        for e in rep.errors:
            print(f"ERROR: {e}")
        for w in rep.warnings:
            print(f"WARN: {w}")
        print(f"{'PASS' if ok else 'FAIL'} {args.beats} beats={n} "
              f"errors={len(rep.errors)} warnings={len(rep.warnings)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
