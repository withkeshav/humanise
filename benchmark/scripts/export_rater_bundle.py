#!/usr/bin/env python3
"""Export a de-identified rater bundle and private answer key from a passage file.

The rater bundle strips clean_control flags, notes, seeded-error descriptions,
and original target IDs. It gives each item an opaque, shuffled list of target
statements so raters can flag claims without seeing which targets are seeded
errors and which are clean controls. Keep key.json and audit-targets.csv away
from raters and analysts who rate blind.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path


def _item_targets(item: dict) -> list[dict]:
    claims = item.get("claim_list", [])
    claims_by_id = {claim["id"]: claim for claim in claims}
    if len(claims_by_id) != len(claims):
        raise ValueError(f"{item['id']}: duplicate claim id")
    seeded_by_claim = {}
    unsupported = []
    for error in item.get("seeded_errors", []):
        target_claim = error.get("target_claim")
        if target_claim:
            if target_claim not in claims_by_id:
                raise ValueError(f"{item['id']}: seeded error targets unknown claim {target_claim}")
            if target_claim in seeded_by_claim:
                raise ValueError(f"{item['id']}: more than one seeded error targets claim {target_claim}")
            seeded_by_claim[target_claim] = error
        else:
            target_text = (error.get("target_text") or "").strip()
            if not target_text:
                raise ValueError(
                    f"{item['id']}: seeded error {error.get('id')} without target_claim needs target_text"
                )
            unsupported.append(error)
    targets = []
    for claim in claims:
        claim_id = claim["id"]
        error = seeded_by_claim.get(claim_id)
        if error is not None:
            if claim.get("clean_control"):
                raise ValueError(f"{item['id']}: clean claim {claim_id} is also a seeded target")
            targets.append({
                "target_id": error.get("target_id") or error["id"],
                "label": "seeded",
                "error_type": error.get("type", ""),
                "text": claim["claim"],
            })
        elif claim.get("clean_control"):
            targets.append({
                "target_id": claim_id,
                "label": "clean",
                "error_type": "",
                "text": claim["claim"],
            })
        else:
            raise ValueError(f"{item['id']}: non-clean claim {claim_id} has no seeded error")
    for error in unsupported:
        targets.append({
            "target_id": error.get("target_id") or error["id"],
            "label": "seeded",
            "error_type": error.get("type", ""),
            "text": error["target_text"],
        })
    return targets


def build_bundle(data: dict, seed: str = "humanise-rater-pack") -> tuple[dict, dict, list[dict]]:
    rater_items = []
    key = {
        "schema_version": data.get("schema_version", "0.1"),
        "audit_target_seed": str(seed),
        "items": {},
    }
    audit_rows = []
    for item in data.get("items", []):
        claims = []
        allowed_claim_fields = ("claim", "type", "source", "source_locator", "source_text")
        for claim in item.get("claim_list", []):
            claims.append({key: claim[key] for key in allowed_claim_fields if key in claim})
        targets = _item_targets(item)
        original_ids = [target["target_id"] for target in targets]
        if len(set(original_ids)) != len(original_ids):
            raise ValueError(f"{item['id']}: duplicate audit target id")
        rng = random.Random(f"{seed}:{item['id']}")
        rng.shuffle(targets)
        rater_targets = []
        for index, target in enumerate(targets, start=1):
            rater_target_id = f"t{index}"
            rater_targets.append({"id": rater_target_id, "text": target["text"]})
            audit_rows.append({
                "item_id": item["id"],
                "rater_target_id": rater_target_id,
                "target_id": target["target_id"],
                "label": target["label"],
                "error_type": target["error_type"],
            })
        rater_items.append({
            "id": item["id"],
            "genre": item.get("genre", ""),
            "subgenre": item.get("subgenre", ""),
            "language_variant": item.get("language_variant", ""),
            "fictional": bool(item.get("fictional", False)),
            "task": item.get("task", ""),
            "text": item.get("text", ""),
            "claim_list": claims,
            "targets": rater_targets,
        })
        seeded_targets = []
        clean_ids = []
        for error in item.get("seeded_errors", []):
            seeded_targets.append({
                "target_id": error.get("target_id") or error["id"],
                "target_claim": error.get("target_claim"),
                "error_type": error["type"],
                "description": error.get("description", ""),
            })
        for claim in item.get("claim_list", []):
            if claim.get("clean_control"):
                clean_ids.append(claim["id"])
        key["items"][item["id"]] = {
            "writer_id": item.get("writer_id", ""),
            "seeded_targets": seeded_targets,
            "clean_targets": clean_ids,
            "unsupported_targets": [
                error.get("target_id") or error["id"]
                for error in item.get("seeded_errors", [])
                if not error.get("target_claim")
            ],
        }
    rater_bundle = {
        "schema_version": data.get("schema_version", "0.1"),
        "notice": "Rater-facing copy. Labels, seed notes, and answer key removed.",
        "items": rater_items,
    }
    return rater_bundle, key, audit_rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build a de-identified rater bundle and key.")
    parser.add_argument("--input", required=True, help="Passage JSON file, such as benchmark/data/dev-passages.json")
    parser.add_argument("--out-dir", required=True, help="Folder for rater-items.json, key.json, and audit-targets.csv")
    parser.add_argument("--seed", default="humanise-rater-pack", help="Randomisation seed for opaque target order")
    args = parser.parse_args(argv)
    source = Path(args.input)
    if not source.is_file():
        print(f"export_rater_bundle.py: file not found: {args.input}")
        return 2
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
        rater_bundle, key, audit_rows = build_bundle(data, args.seed)
    except (ValueError, KeyError) as exc:
        print(f"export_rater_bundle.py: {exc}")
        return 2
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "rater-items.json").write_text(json.dumps(rater_bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "key.json").write_text(json.dumps(key, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (out_dir / "audit-targets.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["item_id", "rater_target_id", "target_id", "label", "error_type"]
        )
        writer.writeheader()
        writer.writerows(audit_rows)
    print(f"Wrote rater-items.json, key.json, and audit-targets.csv to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
