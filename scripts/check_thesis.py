"""Fail if rerunning the thesis analyses changes any committed thesis result.

Compares every JSON and CSV file in paper/results with the committed version (git HEAD).
Numbers may differ by TOLERANCE, for last-digit differences between machines.

Usage: make check-thesis
"""
import io
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

TOLERANCE = 0.00015  # results are rounded to 4 decimals (t/ha)
RESULTS = Path("paper/results")


def compare(a, b, path, problems):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                problems.append(f"{path}.{k}: only in the {'new' if k in b else 'committed'} file")
            else:
                compare(a[k], b[k], f"{path}.{k}", problems)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            compare(x, y, f"{path}[{i}]", problems)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if a != b and not abs(a - b) <= TOLERANCE * max(1.0, abs(a)):
            problems.append(f"{path}: {a} -> {b}")
    elif a != b:
        problems.append(f"{path}: {a!r} -> {b!r}")


def parse(text, suffix):
    if suffix == ".json":
        return json.loads(text)
    return pd.read_csv(io.StringIO(text)).astype(object).fillna("").to_dict("list")


def main():
    problems = []
    listed = subprocess.run(["git", "ls-files", str(RESULTS)], capture_output=True, text=True, check=True).stdout
    files = [Path(f) for f in listed.split("\n") if f.endswith((".json", ".csv"))]
    if not files:
        sys.exit("No committed thesis results found.")
    for f in files:
        committed = subprocess.run(["git", "show", f"HEAD:{f.as_posix()}"], capture_output=True, text=True)
        if committed.returncode != 0:
            problems.append(f"{f}: not committed")
        elif not f.exists():
            problems.append(f"{f}: missing after the rerun")
        else:
            compare(parse(committed.stdout, f.suffix), parse(f.read_text(), f.suffix), f.name, problems)
    if problems:
        print("The rerun does not reproduce the committed thesis results:")
        print("\n".join(problems[:30]))
        sys.exit(1)
    print(f"All {len(files)} thesis result files reproduced.")


if __name__ == "__main__":
    main()
