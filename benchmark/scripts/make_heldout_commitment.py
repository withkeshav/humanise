#!/usr/bin/env python3
"""Create a salted commitment record for private held-out benchmark items.

Publish only the commitment record, which never contains the unsalted manifest
hash. Keep the salt and full manifest private until ratings are closed, then
publish them for verification.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import secrets
from collections import Counter
from datetime import date
from pathlib import Path


def canonical_json(payload) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_manifest(data: dict) -> dict:
    items = []
    for item in sorted(data.get("items", []), key=lambda entry: entry["id"]):
        item_hash = sha256_hex(canonical_json(item))
        items.append({
            "id": item["id"],
            "genre": item.get("genre", ""),
            "subgenre": item.get("subgenre", ""),
            "language_variant": item.get("language_variant", ""),
            "word_count": len(str(item.get("text", "")).split()),
            "seeded_error_count": len(item.get("seeded_errors", [])),
            "clean_control_count": sum(1 for claim in item.get("claim_list", []) if claim.get("clean_control")),
            "item_sha256": item_hash,
        })
    return {
        "schema_version": "0.1",
        "item_count": len(items),
        "strata": dict(sorted(Counter(item["genre"] for item in items).items())),
        "items": items,
    }


def make_commitment(input_path: Path, salt_file: Path, out_path: Path, private_manifest_path: Path, created: str | None = None) -> dict:
    public_path = out_path.resolve()
    private_path = private_manifest_path.resolve()
    if private_path == public_path or public_path in private_path.parents or private_path in public_path.parents:
        raise ValueError("private manifest path and public commitment path must be separate files")
    data = json.loads(input_path.read_text(encoding="utf-8"))
    if salt_file.is_file():
        salt = salt_file.read_text(encoding="utf-8").strip()
    else:
        salt = secrets.token_hex(32)
        salt_file.parent.mkdir(parents=True, exist_ok=True)
        salt_file.write_text(salt + "\n", encoding="utf-8")
    if len(salt) < 32:
        raise ValueError("salt must be at least 32 characters")
    manifest = build_manifest(data)
    manifest_json = canonical_json(manifest)
    manifest_sha = sha256_hex(manifest_json)
    commitment = sha256_hex(salt + ":" + manifest_sha)
    created_date = created or date.today().isoformat()
    public_record = {
        "schema_version": "0.1",
        "algorithm": "SHA-256(salt + ':' + SHA-256(canonical JSON manifest))",
        "created": created_date,
        "item_count": manifest["item_count"],
        "strata": manifest["strata"],
        "commitment": commitment,
        "salt_release": "Hold the salt and manifest privately until ratings close, then publish them for verification.",
    }
    private = {
        "created": created_date,
        "salt": salt,
        "manifest": manifest,
        "manifest_sha256": manifest_sha,
        "commitment": commitment,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(public_record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    private_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    private_manifest_path.write_text(json.dumps(private, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return public_record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a salted commitment record for private held-out items.")
    parser.add_argument("--input", required=True, help="Private held-out passages JSON")
    parser.add_argument("--salt-file", required=True, help="Private salt file; created with a random salt if absent")
    parser.add_argument("--out", required=True, help="Public commitment JSON path to publish")
    parser.add_argument("--private-manifest", required=True, help="Private manifest and salt record path; keep private")
    parser.add_argument("--created", help="Optional ISO date override for reproducible tests")
    args = parser.parse_args(argv)
    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"make_heldout_commitment.py: input not found: {args.input}")
        return 2
    try:
        record = make_commitment(input_path, Path(args.salt_file), Path(args.out), Path(args.private_manifest), args.created)
    except (ValueError, json.JSONDecodeError, KeyError) as exc:
        print(f"make_heldout_commitment.py: {exc}")
        return 2
    print(f"Wrote public commitment for {record['item_count']} items to {args.out}")
    print(f"Kept salt and manifest private at {args.private_manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
