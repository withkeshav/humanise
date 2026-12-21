#!/usr/bin/env python3
"""Create a balanced, seeded A/B presentation order for pairwise rating sheets."""

from __future__ import annotations

import argparse
import csv
import random
from collections import Counter


def make_orders(items: list[str], raters: list[str], seed: str) -> list[dict]:
    if not items or not raters:
        raise ValueError("need at least one item and one rater")
    if len(set(items)) != len(items) or len(set(raters)) != len(raters):
        raise ValueError("item and rater IDs must be unique")
    rng = random.Random(seed)
    rows = []
    offset = 0
    for item_id in items:
        shuffled = list(raters)
        rng.shuffle(shuffled)
        for index, rater_id in enumerate(shuffled):
            order = "AB" if (offset + index) % 2 == 0 else "BA"
            rows.append({"item_id": item_id, "rater_id": rater_id, "presentation_order": order})
        offset += len(shuffled)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a balanced seeded A/B presentation order.")
    parser.add_argument("--items", required=True, help="Comma-separated item IDs")
    parser.add_argument("--raters", required=True, help="Comma-separated rater IDs")
    parser.add_argument("--seed", required=True, help="Recorded randomisation seed")
    parser.add_argument("--out", required=True, help="CSV path for item_id,rater_id,presentation_order")
    args = parser.parse_args(argv)
    items = [entry.strip() for entry in args.items.split(",") if entry.strip()]
    raters = [entry.strip() for entry in args.raters.split(",") if entry.strip()]
    try:
        rows = make_orders(items, raters, args.seed)
    except ValueError as exc:
        print(f"make_blind_order.py: {exc}")
        return 2
    with open(args.out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["item_id", "rater_id", "presentation_order"])
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row["presentation_order"] for row in rows)
    print(f"Wrote {len(rows)} presentation orders to {args.out} (AB {counts['AB']}, BA {counts['BA']}); seed {args.seed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
