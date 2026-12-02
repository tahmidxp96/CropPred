"""Fail if regenerating public/data changed anything beyond float noise.

Compares each JSON file in public/data with the committed version (git HEAD).
Numbers may differ by up to TOLERANCE, because least-squares fits can differ in
the last bits between machines and flip a value at the 2-decimal rounding edge.
Date fields are ignored.

Usage: python scripts/check_reproducible.py   (run after `make pipeline`)
"""
import json
import subprocess
import sys
from pathlib import Path

TOLERANCE = 0.011
IGNORED_KEYS = {"generated_at", "run_date", "recorded_at"}
DATA = Path("public/data")


def compare(a, b, path, problems):
    if len(problems) >= 20:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in IGNORED_KEYS:
                continue
            if k not in a or k not in b:
                problems.append(f"{path}.{k}: key only in {'new' if k in b else 'committed'} file")
            else:
                compare(a[k], b[k], f"{path}.{k}", problems)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            problems.append(f"{path}: length {len(a)} -> {len(b)}")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            compare(x, y, f"{path}[{i}]", problems)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if abs(a - b) > TOLERANCE:
            problems.append(f"{path}: {a} -> {b}")
    elif a != b:
        problems.append(f"{path}: {a!r} -> {b!r}")


def main():
    problems = []
    for f in sorted(DATA.glob("*.json")):
        committed = subprocess.run(["git", "show", f"HEAD:{f.as_posix()}"], capture_output=True, text=True)
        if committed.returncode != 0:
            problems.append(f"{f}: not committed")
            continue
        compare(json.loads(committed.stdout), json.loads(f.read_text()), f.name, problems)
    if problems:
        print("Regenerated data differs from the committed files:")
        print("\n".join(problems))
        sys.exit(1)
    print("public/data matches the committed files (within float tolerance).")


if __name__ == "__main__":
    main()
