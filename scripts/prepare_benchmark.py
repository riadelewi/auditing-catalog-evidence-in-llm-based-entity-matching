"""Download and validate the four official benchmark files for the experiments."""

import csv
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


SOURCE = "https://pages.cs.wisc.edu/~anhai/data1/deepmatcher_data/Structured/Walmart-Amazon/exp_data/"
FILES = ("tableA.csv", "tableB.csv", "valid.csv", "test.csv")
DATA = Path(__file__).resolve().parents[1] / "data"


def read_rows(path, required_columns):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not required_columns.issubset(reader.fieldnames or ()):
            raise ValueError(f"{path.name} is missing one or more required columns.")
        rows = list(reader)
    if not rows or any(None in row or None in row.values() for row in rows):
        raise ValueError(f"{path.name} is empty or contains rows of the wrong width.")
    return rows


def listing_ids(path):
    rows = read_rows(path, {"id", "title", "modelno"})
    ids = {row["id"] for row in rows}
    if len(ids) != len(rows) or "" in ids:
        raise ValueError(f"{path.name} contains duplicate or empty listing IDs.")
    return ids


def check_pairs(path, left_ids, right_ids):
    rows = read_rows(path, {"ltable_id", "rtable_id", "label"})
    seen = set()
    matches = 0
    for line, row in enumerate(rows, start=2):
        left, right, label = row["ltable_id"], row["rtable_id"], row["label"]
        if left not in left_ids or right not in right_ids:
            raise ValueError(f"{path.name}, row {line} refers to a missing listing.")
        if label not in {"0", "1"}:
            raise ValueError(f"{path.name}, row {line} has an invalid label.")
        if (left, right) in seen:
            raise ValueError(f"{path.name}, row {line} repeats a listing pair.")
        seen.add((left, right))
        matches += label == "1"
    return {"pairs": len(rows), "matches": matches, "non_matches": len(rows) - matches}


def build_manifest(paths):
    left_ids = listing_ids(paths["tableA.csv"])
    right_ids = listing_ids(paths["tableB.csv"])
    files = {}
    for name, path in paths.items():
        content = path.read_bytes()
        files[name] = {
            "url": SOURCE + name,
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    return {
        "dataset": "DeepMatcher Structured Walmart–Amazon",
        "source": SOURCE,
        "files": files,
        "listing_counts": {"tableA.csv": len(left_ids), "tableB.csv": len(right_ids)},
        "split_counts": {
            name: check_pairs(paths[name], left_ids, right_ids)
            for name in ("valid.csv", "test.csv")
        },
    }


def prepare_benchmark():
    raw_dir = DATA / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = DATA / "benchmark_manifest.json"
    with TemporaryDirectory(prefix="benchmark-", dir=DATA) as temp:
        staging = Path(temp)
        paths = {}
        for name in FILES:
            path = raw_dir / name
            if not path.is_file():
                path = staging / name
                subprocess.run(
                    [
                        "curl", "--fail", "--silent", "--show-error", "--location",
                        "--proto", "=https", "--max-time", "60",
                        "--output", str(path), SOURCE + name,
                    ],
                    check=True,
                )
            paths[name] = path

        manifest = build_manifest(paths)
        if manifest_path.is_file():
            pinned = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest != pinned:
                raise ValueError("The files differ from the saved benchmark manifest.")

        for name, path in paths.items():
            if path.parent == staging:
                path.replace(raw_dir / name)
        if not manifest_path.exists():
            staged_manifest = staging / manifest_path.name
            staged_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            staged_manifest.replace(manifest_path)

    for name, counts in manifest["split_counts"].items():
        print(f"{name}: all {counts['pairs']} pairs link to both listings.")
        print(f"  {counts['matches']} matches and {counts['non_matches']} non-matches")
    print(f"Sources and checksums: {manifest_path}")


if __name__ == "__main__":
    try:
        prepare_benchmark()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Benchmark setup failed: {exc}")
