#!/usr/bin/env python3
"""Smoke-check SARIF 2.1.0 output through the unified Humanise CLI."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "skills" / "humanise" / "scripts" / "humanise.py"
SARIF_SCHEMA = "https://docs.oasis-open.org/sarif/sarif/v2.1.0/cs01/schemas/sarif-schema-2.1.0.json"


def run_sarif(args: list[str], allow_one: bool = False) -> dict:
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), *args, "--format", "sarif"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    allowed = (0, 1) if allow_one else (0,)
    if proc.returncode not in allowed:
        raise AssertionError(f"command failed ({proc.returncode}): {' '.join(args)}\n{proc.stderr}\n{proc.stdout}")
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"invalid SARIF JSON: {exc}\n{proc.stdout[:500]}") from exc
    if payload.get("version") != "2.1.0" or payload.get("$schema") != SARIF_SCHEMA:
        raise AssertionError(f"unexpected SARIF header: {payload.get('version')} {payload.get('$schema')}")
    runs = payload.get("runs")
    if not isinstance(runs, list) or not runs:
        raise AssertionError("SARIF has no runs")
    for run in runs:
        driver = run.get("tool", {}).get("driver", {})
        if not driver.get("name"):
            raise AssertionError("SARIF run has no tool driver name")
        if not isinstance(run.get("results", []), list):
            raise AssertionError("SARIF run results must be a list")
    return payload


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        draft = root / "draft.md"
        draft.write_text(
            "In today's fast-paced world, we delve into the robust tool (Smith, 2024).\n\n"
            "## References\n\nJones, A. (2020). Title.\n",
            encoding="utf-8",
        )
        before = root / "before.md"
        after = root / "after.md"
        before.write_text("The sample was 120 mg on 4 May 2024.", encoding="utf-8")
        after.write_text("The sample was 150 mg on 4 May 2024.", encoding="utf-8")
        results = {
            "lint": run_sarif(["lint", str(draft)]),
            "diff": run_sarif(
                ["diff", "--before", str(before), "--after", str(after), "--level", "2", "--domain", "general"],
                allow_one=True,
            ),
            "audit": run_sarif(["audit", "--draft", str(draft)]),
        }
    for name, payload in results.items():
        count = sum(len(run.get("results", [])) for run in payload["runs"])
        if count < 1:
            print(f"sarif_smoke.py: {name} produced no SARIF results", file=sys.stderr)
            return 1
    print("SARIF 2.1.0 smoke OK: humanise.py lint, diff, audit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
