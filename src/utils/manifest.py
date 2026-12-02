"""Record where every raw file came from, so a simulated or stale input can't pass as real.

data/raw/MANIFEST.json maps each raw file name to its source, fetch date and SHA-256.
"""
import datetime
import hashlib
import json
import os

RAW_DIR = "data/raw"
MANIFEST_PATH = os.path.join(RAW_DIR, "MANIFEST.json")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(path=MANIFEST_PATH):
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)


def record(file_name, source, note="", path=MANIFEST_PATH):
    """Add or replace the manifest entry for data/raw/<file_name>."""
    manifest = load_manifest(path)
    manifest[file_name] = {
        "source": source,
        "note": note,
        "recorded_at": datetime.date.today().isoformat(),
        "sha256": sha256(os.path.join(os.path.dirname(path), file_name)),
    }
    with open(path, "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")


def verify(path=MANIFEST_PATH):
    """Return the names of raw files whose contents no longer match the manifest."""
    manifest = load_manifest(path)
    bad = []
    for name, entry in manifest.items():
        file_path = os.path.join(os.path.dirname(path), name)
        if not os.path.exists(file_path) or sha256(file_path) != entry["sha256"]:
            bad.append(name)
    return bad
