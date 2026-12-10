"""Regenerate the IT ticket dataset from the bundled deterministic generator.

Run from any directory:
    python tools/generate_dataset.py

Requires Python 3 and Node.js. The scenario generation logic is in the
bundled JavaScript file because that is the source used for the committed data.
"""

from pathlib import Path
import csv
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "tools" / "generate_dataset.cjs"
GENERATED = ROOT / "work" / "it_ticket_dataset"
DESTINATION = ROOT / "data" / "supplied"
EXPECTED_ROWS = {
    "tickets.csv": 1300,
    "kb_articles.csv": 48,
    "taxonomy.csv": 20,
    "validation_inputs.csv": 100,
    "test_inputs.csv": 200,
    "evaluation_key.csv": 300,
}


def main() -> int:
    if shutil.which("node") is None:
        print("Node.js is required to run the bundled generator.", file=sys.stderr)
        return 1

    result = subprocess.run(["node", str(GENERATOR)], cwd=ROOT)
    if result.returncode:
        return result.returncode

    for filename, expected in EXPECTED_ROWS.items():
        with (GENERATED / filename).open(newline="", encoding="utf-8") as stream:
            actual = sum(1 for _ in csv.DictReader(stream))
        if actual != expected:
            raise ValueError(f"{filename}: expected {expected} rows, found {actual}")

    DESTINATION.mkdir(parents=True, exist_ok=True)
    for filename in (*EXPECTED_ROWS, "audit_log.csv", "feedback.csv"):
        shutil.copy2(GENERATED / filename, DESTINATION / filename)

    print(f"Dataset regenerated in {DESTINATION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
