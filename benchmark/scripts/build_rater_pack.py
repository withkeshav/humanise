#!/usr/bin/env python3
"""Assemble a blinded rater pack and keep the answer key in a separate folder."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(SCRIPT_DIR))
from export_rater_bundle import build_bundle  # noqa: E402

RATER_DOCS = ("instructions.md", "consent-and-privacy.md", "training-example.md")
RATER_SHEETS = {
    "ratings-pairwise.csv": "item_id,rater_id,choice,reason,severe_error_a,severe_error_b\n",
    "ratings-audit.csv": "item_id,rater_id,target_id,flagged,location_note\n",
    "ratings-voice.csv": "item_id,rater_id,chosen_writer,confidence,notes\n",
    "ratings-rubric.csv": "item_id,rater_id,candidate,dimension,score,notes\n",
}
MEANING_SHEET = "ratings-meaning.csv"


def build_rater_pack(input_path: Path, out_dir: Path, key_dir: Path, seed: str = "humanise-rater-pack") -> dict:
    out_dir = out_dir.resolve()
    key_dir = key_dir.resolve()
    if out_dir == key_dir or out_dir in key_dir.parents or key_dir in out_dir.parents:
        raise ValueError("rater pack and key folders must be separate and not nested")
    data = json.loads(input_path.read_text(encoding="utf-8"))
    rater_bundle, key, audit_rows = build_bundle(data, seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    key_dir.mkdir(parents=True, exist_ok=True)
    pack_src = ROOT / "benchmark" / "rater-pack"
    for name in RATER_DOCS:
        shutil.copy2(pack_src / name, out_dir / name)
    template_dir = ROOT / "benchmark" / "templates"
    for name, header in RATER_SHEETS.items():
        with (out_dir / name).open("w", encoding="utf-8", newline="") as handle:
            handle.write(header)
    shutil.copy2(template_dir / MEANING_SHEET, out_dir / MEANING_SHEET)
    (out_dir / "rater-items.json").write_text(
        json.dumps(rater_bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (key_dir / "key.json").write_text(json.dumps(key, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    import csv
    with (key_dir / "audit-targets.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["item_id", "rater_target_id", "target_id", "label", "error_type"]
        )
        writer.writeheader()
        writer.writerows(audit_rows)
    return {"pack": str(out_dir), "key": str(key_dir), "items": len(rater_bundle["items"])}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a blinded rater pack and a separate private answer key.")
    parser.add_argument("--input", required=True, help="Passage JSON, public dev data for practice or private held-out data for scoring")
    parser.add_argument("--out-dir", required=True, help="Folder to send to raters; contains no key or labels")
    parser.add_argument("--key-dir", required=True, help="Separate private folder for key.json and audit-targets.csv")
    parser.add_argument("--seed", default="humanise-rater-pack", help="Randomisation seed for opaque audit target order")
    args = parser.parse_args(argv)
    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"build_rater_pack.py: input not found: {args.input}", file=sys.stderr)
        return 2
    try:
        info = build_rater_pack(input_path, Path(args.out_dir), Path(args.key_dir), args.seed)
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"build_rater_pack.py: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote blinded rater pack with {info['items']} items to {info['pack']}")
    print(f"Wrote private key to {info['key']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
