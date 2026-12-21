#!/usr/bin/env python3
"""Join blind audit flags to the private key for analysis.

Raters receive opaque target IDs such as t1 and leave labels and error types out.
This script maps the returned rater_target_id values to the original target IDs,
labels, and error types so analyse.py can read a standard ratings-audit.csv.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

RATER_FIELDS = ("item_id", "rater_id", "target_id", "flagged", "location_note")
ANALYSIS_FIELDS = ("item_id", "rater_id", "target_id", "label", "error_type", "flagged", "location_note")


def apply_key(input_path: Path, key_path: Path, out_path: Path) -> int:
    key = {}
    with key_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            key[(row["item_id"].strip(), row["rater_target_id"].strip())] = row
    rows = []
    with input_path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in RATER_FIELDS if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"rater audit sheet missing columns: {missing}")
        for row in reader:
            item_id = (row.get("item_id") or "").strip()
            rater_target_id = (row.get("target_id") or "").strip()
            mapped = key.get((item_id, rater_target_id))
            if mapped is None:
                raise ValueError(f"unknown audit target {rater_target_id} for item {item_id}")
            rows.append({
                "item_id": item_id,
                "rater_id": (row.get("rater_id") or "").strip(),
                "target_id": mapped["target_id"].strip(),
                "label": mapped["label"].strip(),
                "error_type": mapped["error_type"].strip(),
                "flagged": (row.get("flagged") or "").strip(),
                "location_note": row.get("location_note", ""),
            })
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=ANALYSIS_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Join blind audit ratings to the private audit key.")
    parser.add_argument("--input", required=True, help="Returned ratings-audit.csv from raters")
    parser.add_argument("--key", required=True, help="Private audit-targets.csv generated with the rater pack")
    parser.add_argument("--out", required=True, help="Mapped CSV for analyse.py")
    args = parser.parse_args(argv)
    try:
        count = apply_key(Path(args.input), Path(args.key), Path(args.out))
    except (OSError, ValueError, KeyError) as exc:
        print(f"apply_audit_key.py: {exc}")
        return 2
    print(f"Wrote {count} mapped audit rows to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
