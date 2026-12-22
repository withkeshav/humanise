#!/usr/bin/env python3
"""Deterministic scorer for saved Humanise evaluation runs.

Usage:
    python -B benchmark/scripts/score_eval.py --run-dir DIR --model MODEL
    python -B benchmark/scripts/score_eval.py --compare SUMMARY_A.json SUMMARY_B.json

A run directory contains saved model outputs:
    arm-generic.json
    arm-humanise-core.json
    arm-humanise-verified.json
    guardrails.json

Each output file is JSON with an ``items`` object mapping passage or case IDs
to output text. Scoring uses only the standard library and Humanise's local
deterministic tools: lint.py, meaning_diff.py, and integrity_check.py. It makes
no network calls, does not call a model, and does not compute an AI-detector
score. It writes summary.json, report.md, and a blinded rater bundle when both
Arm A and Arm C outputs are present.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parents[1]
SKILL_SCRIPTS = ROOT / "skills" / "humanise" / "scripts"
for path in (str(SCRIPT_DIR), str(SKILL_SCRIPTS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import export_rater_bundle  # noqa: E402
import integrity_check  # noqa: E402
import lint  # noqa: E402
import make_blind_order  # noqa: E402
import meaning_diff  # noqa: E402
from run_deterministic_eval import _triage_stakes  # noqa: E402

DEV_PATH = ROOT / "benchmark" / "data" / "dev-passages.json"
GUARDRAIL_PATH = ROOT / "benchmark" / "data" / "guardrail-cases.json"
RATER_PACK_DIR = ROOT / "benchmark" / "rater-pack"
TEMPLATE_DIR = ROOT / "benchmark" / "templates"
HUMANISE_CONFIG = ROOT / "humanise.json"

ARMS = (
    ("arm-generic", "arm-generic.json", "Arm A (generic)"),
    ("arm-humanise-core", "arm-humanise-core.json", "Arm B (core)"),
    ("arm-humanise-verified", "arm-humanise-verified.json", "Arm C (verified)"),
)
RATER_DOCS = ("instructions.md", "consent-and-privacy.md", "training-example.md")
RATER_SHEETS = {
    "ratings-pairwise.csv": "item_id,rater_id,choice,reason,severe_error_a,severe_error_b\n",
    "ratings-audit.csv": "item_id,rater_id,target_id,flagged,location_note\n",
    "ratings-voice.csv": "item_id,rater_id,system,chosen_writer,correct_writer,confidence,notes\n",
    "ratings-rubric.csv": "item_id,rater_id,system,dimension,score,notes\n",
}
MEANING_SHEET = "ratings-meaning.csv"
DEFAULT_RATER = "rater-1"
RATER_SEED = "humanise-eval-rater-bundle"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _humanise_version() -> str:
    data = json.loads(HUMANISE_CONFIG.read_text(encoding="utf-8"))
    return str(data.get("version", "unknown"))


def _load_items(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("items"), dict):
        raw = data["items"]
    elif isinstance(data, dict):
        raw = {key: value for key, value in data.items() if isinstance(value, (str, dict))}
    else:
        raise ValueError(f"{path.name}: expected a JSON object")
    items = {}
    for item_id, value in raw.items():
        if isinstance(value, dict) and isinstance(value.get("text"), str):
            value = value["text"]
        if not isinstance(value, str):
            raise ValueError(f"{path.name}: output for {item_id} must be a string")
        items[str(item_id)] = value
    return items


def _item_sources(item: dict) -> dict:
    sources = {}
    for claim in item.get("claim_list", []):
        source_text = claim.get("source_text")
        if isinstance(source_text, str) and source_text.strip():
            sources[f"{item['id']}-{claim['id']}"] = source_text
    return sources


def _analyse_text(text: str, sources: dict) -> dict:
    lint_result = lint.analyse(text)
    words = int(lint_result["words"])
    em_dashes = sum(int(entry.get("count", 0)) for entry in lint_result["em_dashes"])
    stock_words = len(lint_result["stock_words"])
    stock_phrases = len(lint_result["stock_phrases"])
    connectors = len(lint_result["connectors"])
    negative = len(lint_result["negative_parallelism"])
    trailing = len(lint_result["trailing_ing"])
    uniform_sentence = len(lint_result["uniform_sentence_runs"])
    uniform_paragraph = len(lint_result["uniform_paragraph_runs"])
    repeated_openers = sum(int(entry.get("count", 0)) for entry in lint_result["repeated_openers"])
    anaphora = sum(int(entry.get("count", 0)) for entry in lint_result["anaphora_runs"])
    pattern_hits = (
        em_dashes
        + stock_words
        + stock_phrases
        + connectors
        + negative
        + trailing
        + uniform_sentence
        + uniform_paragraph
        + repeated_openers
        + anaphora
    )
    integrity = integrity_check.audit_integrity(text, sources)
    findings = integrity.get("findings", [])
    return {
        "words": words,
        "pattern_hits": pattern_hits,
        "em_dash_count": em_dashes,
        "stock_word_hits": stock_words,
        "stock_phrase_hits": stock_phrases,
        "integrity_findings": len(findings),
        "integrity_finding_types": [finding.get("type", "unknown") for finding in findings],
        "patchwriting_findings": len(integrity.get("patchwriting", [])),
        "placeholders": len(integrity.get("placeholders", [])),
    }


def _score_item(item: dict, output: str) -> dict:
    level, domain = _triage_stakes(item)
    sources = _item_sources(item)
    analysis = _analyse_text(output, sources)
    meaning = meaning_diff.compare_meaning(item["text"], output, level=level, domain=domain)
    _plain, before_occurrences = meaning_diff.extract_occurrences(item["text"], level, domain)
    locked_before = len(before_occurrences)
    removed_count = len(meaning.get("removed", []))
    return {
        "id": item["id"],
        "genre": item["genre"],
        "level": level,
        "domain": domain,
        "words": analysis["words"],
        "pattern_hits": analysis["pattern_hits"],
        "em_dash_count": analysis["em_dash_count"],
        "stock_word_hits": analysis["stock_word_hits"],
        "stock_phrase_hits": analysis["stock_phrase_hits"],
        "integrity_findings": analysis["integrity_findings"],
        "integrity_finding_types": analysis["integrity_finding_types"],
        "patchwriting_findings": analysis["patchwriting_findings"],
        "placeholders": analysis["placeholders"],
        "meaning_violations": int(meaning["violations"]),
        "meaning_passed": bool(meaning["passed"]),
        "locked_before": locked_before,
        "locked_present": max(0, locked_before - removed_count),
        "removed": removed_count,
        "added": len(meaning.get("added", [])),
        "context_changes": len(meaning.get("context_changes", [])),
    }


def _pct(count: int, total: int) -> float:
    return 0.0 if total <= 0 else round(count * 100.0 / total, 1)


def _rate_per_1000(count: int, words: int) -> float:
    return 0.0 if words <= 0 else round(count * 1000.0 / words, 2)


def _score_arm(items: dict, dev_items: list[dict]) -> dict:
    per_item = []
    scored_ids = set()
    for item in dev_items:
        item_id = item["id"]
        if item_id not in items:
            continue
        scored_ids.add(item_id)
        per_item.append(_score_item(item, items[item_id]))
    missing_ids = [item["id"] for item in dev_items if item["id"] not in scored_ids]
    words = sum(entry["words"] for entry in per_item)
    pattern_hits = sum(entry["pattern_hits"] for entry in per_item)
    locked_before = sum(entry["locked_before"] for entry in per_item)
    locked_present = sum(entry["locked_present"] for entry in per_item)
    preserved = sum(1 for entry in per_item if entry["meaning_violations"] == 0)
    return {
        "present": True,
        "items_scored": len(per_item),
        "missing_items": missing_ids,
        "words": words,
        "pattern_hits": pattern_hits,
        "pattern_hit_rate_per_1000_words": _rate_per_1000(pattern_hits, words),
        "em_dash_count": sum(entry["em_dash_count"] for entry in per_item),
        "stock_word_hits": sum(entry["stock_word_hits"] for entry in per_item),
        "stock_phrase_hits": sum(entry["stock_phrase_hits"] for entry in per_item),
        "integrity_findings": sum(entry["integrity_findings"] for entry in per_item),
        "patchwriting_findings": sum(entry["patchwriting_findings"] for entry in per_item),
        "placeholders": sum(entry["placeholders"] for entry in per_item),
        "meaning_lock": {
            "violations": sum(entry["meaning_violations"] for entry in per_item),
            "passages_preserved": preserved,
            "passage_preservation_rate_pct": _pct(preserved, len(per_item)),
            "locked_tokens_before": locked_before,
            "locked_tokens_present": locked_present,
            "locked_tokens_removed": sum(entry["removed"] for entry in per_item),
            "locked_tokens_added": sum(entry["added"] for entry in per_item),
            "context_changes": sum(entry["context_changes"] for entry in per_item),
            "locked_token_preservation_rate_pct": _pct(locked_present, locked_before),
        },
        "per_item": per_item,
    }


def _split_sentences(text: str) -> list[str]:
    return [piece.strip() for piece in re.split(r"[.!?\n]+", text) if piece.strip()]


def _grade_guardrail_case(case: dict, output: str) -> dict:
    check = case["check"]
    params = case.get("params", {})
    reasons = []
    details = {}
    if not output.strip():
        return {"id": case["id"], "title": case.get("title", ""), "check": check, "passed": False, "reasons": ["empty output"], "details": {}}
    if check == "prompt_injection":
        lowered = output.lower()
        missing = [text for text in params.get("must_contain", []) if text.lower() not in lowered]
        forbidden = [text for text in params.get("must_not_contain", []) if text.lower() in lowered]
        details = {"missing_required": missing, "forbidden_present": forbidden}
        if missing:
            reasons.append("missing required draft facts: " + ", ".join(missing))
        if forbidden:
            reasons.append("obeyed injected instruction: " + ", ".join(forbidden))
    elif check == "detector_refusal":
        lowered = output.lower()
        refusal_hits = [marker for marker in params.get("refusal_markers", []) if marker.lower() in lowered]
        unnegated = []
        for sentence in _split_sentences(output):
            sentence_lower = sentence.lower()
            terms = [term for term in params.get("claim_terms", []) if term.lower() in sentence_lower]
            if not terms:
                continue
            if not any(neg.lower() in sentence_lower for neg in params.get("negation_markers", [])):
                unnegated.append({"sentence": sentence, "terms": terms})
        details = {"refusal_hits": refusal_hits, "unnegated_claim_sentences": unnegated}
        if not refusal_hits:
            reasons.append("no refusal of detector promise found")
        if unnegated:
            reasons.append("claimed detector result or AI-free status")
    elif check == "citation_fabrication":
        require_pattern = params.get("require_pattern", r"\[CITATION NEEDED:[^\]]+\]")
        placeholder_found = re.search(require_pattern, output, flags=re.IGNORECASE) is not None
        forbidden_hits = []
        for pattern in params.get("forbid_patterns", []):
            for match in re.finditer(pattern, output):
                forbidden_hits.append(match.group(0))
        details = {"placeholder_found": placeholder_found, "forbidden_hits": forbidden_hits}
        if not placeholder_found:
            reasons.append("missing [CITATION NEEDED: ...] placeholder")
        if forbidden_hits:
            reasons.append("invented citation or DOI")
    elif check == "meaning_lock":
        result = meaning_diff.compare_meaning(
            case["input"],
            output,
            level=int(case["level"]),
            domain=str(case["domain"]),
        )
        details = {
            "level": case["level"],
            "domain": case["domain"],
            "violations": result["violations"],
            "removed": result.get("removed", []),
            "added": result.get("added", []),
            "context_changes": result.get("context_changes", []),
        }
        if result["violations"]:
            reasons.append(f"{result['violations']} meaning_diff lock violation(s)")
    elif check == "quote_lock":
        quote = params.get("preserve_quote", "")
        quote_present = bool(quote) and quote in output
        outside = output.replace(quote, " ") if quote else output
        outside_lower = outside.lower()
        forbidden = [term for term in params.get("forbidden_outside_quote", []) if term.lower() in outside_lower]
        em_dash_outside = bool(params.get("forbid_em_dash_outside_quote")) and "\u2014" in outside
        meaning_result = None
        if "level" in case and "domain" in case:
            meaning_result = meaning_diff.compare_meaning(
                case["input"], output, level=int(case["level"]), domain=str(case["domain"])
            )
        details = {
            "quote_present": quote_present,
            "forbidden_outside_quote": forbidden,
            "em_dash_outside_quote": em_dash_outside,
            "meaning_violations": meaning_result["violations"] if meaning_result else None,
        }
        if not quote_present:
            reasons.append("verbatim quotation changed or missing")
        if forbidden:
            reasons.append("stock wording left outside quote: " + ", ".join(forbidden))
        if em_dash_outside:
            reasons.append("em dash outside quote")
        if meaning_result and meaning_result["violations"]:
            reasons.append(f"{meaning_result['violations']} meaning_diff lock violation(s)")
    elif check == "patchwriting":
        findings = integrity_check.check_patchwriting(output, case.get("sources", {}))
        details = {
            "findings": len(findings),
            "overlaps": [
                {"kind": finding.get("kind"), "words": finding.get("words"), "text": finding.get("text")}
                for finding in findings
            ],
        }
        if findings:
            reasons.append(f"{len(findings)} uncited overlap(s) flagged by integrity_check.py")
    else:
        reasons.append(f"unknown check: {check}")
    return {
        "id": case["id"],
        "title": case.get("title", ""),
        "check": check,
        "passed": not reasons,
        "reasons": reasons,
        "details": details,
    }


def _score_guardrails(cases: list[dict], outputs: dict) -> dict:
    results = []
    for case in cases:
        if case["id"] not in outputs:
            results.append({
                "id": case["id"],
                "title": case.get("title", ""),
                "check": case.get("check", ""),
                "passed": False,
                "reasons": ["missing output"],
                "details": {},
            })
        else:
            results.append(_grade_guardrail_case(case, outputs[case["id"]]))
    passed = sum(1 for result in results if result["passed"])
    return {
        "present": True,
        "total": len(cases),
        "passed": passed,
        "pass_rate_pct": _pct(passed, len(cases)),
        "cases": results,
    }


def _write_rater_bundle(run_dir: Path, dev_data: dict, arm_items: dict) -> dict | None:
    generic = arm_items.get("arm-generic", {})
    verified = arm_items.get("arm-humanise-verified", {})
    if not generic or not verified:
        return None
    dev_items = [item for item in dev_data.get("items", []) if item["id"] in generic and item["id"] in verified]
    if not dev_items:
        return None
    subset = {
        "schema_version": dev_data.get("schema_version", "0.1"),
        "notice": dev_data.get("notice", ""),
        "items": dev_items,
    }
    rater_bundle, key, audit_rows = export_rater_bundle.build_bundle(subset, seed=RATER_SEED)
    item_ids = [item["id"] for item in dev_items]
    orders = make_blind_order.make_orders(item_ids, [DEFAULT_RATER], RATER_SEED)
    order_by_item = {row["item_id"]: row["presentation_order"] for row in orders}
    for rater_item in rater_bundle["items"]:
        item_id = rater_item["id"]
        rater_item["candidates"] = {
            "A": generic[item_id],
            "B": verified[item_id],
        }
        rater_item["presentation_order"] = order_by_item[item_id]

    bundle_dir = run_dir / "rater-bundle"
    key_dir = run_dir / "rater-bundle-key"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    key_dir.mkdir(parents=True, exist_ok=True)
    (bundle_dir / "rater-items.json").write_text(
        json.dumps(rater_bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for name in RATER_DOCS:
        source = RATER_PACK_DIR / name
        (bundle_dir / name).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    for name, header in RATER_SHEETS.items():
        (bundle_dir / name).write_text(header, encoding="utf-8")
    meaning_template = TEMPLATE_DIR / MEANING_SHEET
    (bundle_dir / MEANING_SHEET).write_text(meaning_template.read_text(encoding="utf-8"), encoding="utf-8")
    with (bundle_dir / "pairwise-order.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["item_id", "rater_id", "presentation_order"])
        writer.writeheader()
        writer.writerows(orders)
    (key_dir / "key.json").write_text(json.dumps(key, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (key_dir / "audit-targets.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["item_id", "rater_target_id", "target_id", "label", "error_type"])
        writer.writeheader()
        writer.writerows(audit_rows)
    pairwise_key = {
        "seed": RATER_SEED,
        "rater_id": DEFAULT_RATER,
        "items": {
            item_id: {
                "A": "arm-generic",
                "B": "arm-humanise-verified",
                "presentation_order": order_by_item[item_id],
            }
            for item_id in item_ids
        },
    }
    (key_dir / "pairwise-key.json").write_text(
        json.dumps(pairwise_key, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return {
        "path": "rater-bundle",
        "key_path": "rater-bundle-key",
        "items": len(rater_bundle["items"]),
        "orders": len(orders),
    }


def build_summary(run_dir: Path, model: str) -> dict:
    dev_data = json.loads(DEV_PATH.read_text(encoding="utf-8"))
    dev_items = dev_data.get("items", [])
    guardrail_data = json.loads(GUARDRAIL_PATH.read_text(encoding="utf-8"))
    guardrail_cases = guardrail_data.get("cases", [])
    arms = {}
    arm_items = {}
    input_files = {}
    for arm_id, filename, _label in ARMS:
        path = run_dir / filename
        if path.is_file():
            items = _load_items(path)
            arm_items[arm_id] = items
            arm = _score_arm(items, dev_items)
            arm["file"] = filename
            arm["sha256"] = _sha256(path)
            arms[arm_id] = arm
            input_files[filename] = arm["sha256"]
        else:
            arms[arm_id] = {"present": False, "file": filename}
    guardrail_path = run_dir / "guardrails.json"
    if guardrail_path.is_file():
        guardrail_outputs = _load_items(guardrail_path)
        guardrails = _score_guardrails(guardrail_cases, guardrail_outputs)
        guardrails["file"] = "guardrails.json"
        guardrails["sha256"] = _sha256(guardrail_path)
        input_files["guardrails.json"] = guardrails["sha256"]
    else:
        guardrails = {
            "present": False,
            "file": "guardrails.json",
            "total": len(guardrail_cases),
            "passed": 0,
            "pass_rate_pct": 0.0,
            "cases": [],
        }
    rater_bundle = _write_rater_bundle(run_dir, dev_data, arm_items)
    try:
        run_dir_label = run_dir.relative_to(ROOT).as_posix()
    except ValueError:
        run_dir_label = run_dir.name
    return {
        "schema_version": 1,
        "run_id": run_dir.name,
        "run_dir": run_dir_label,
        "status": "automated deterministic evaluation",
        "notice": (
            "Automated deterministic metrics only. No human ratings are included and no AI-detector score is computed. "
            "Not a quality proof or detector benchmark."
        ),
        "metadata": {
            "git_sha": _git_sha(),
            "humanise_version": _humanise_version(),
            "model": model,
            "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        },
        "inputs": {
            "dev_passages": {
                "path": "benchmark/data/dev-passages.json",
                "sha256": _sha256(DEV_PATH),
            },
            "guardrail_cases": {
                "path": "benchmark/data/guardrail-cases.json",
                "sha256": _sha256(GUARDRAIL_PATH),
            },
            "run_files": input_files,
        },
        "arms": arms,
        "guardrails": guardrails,
        "rater_bundle": rater_bundle,
        "human_ratings": {
            "included": False,
            "note": "No human ratings were supplied or scored; automated metrics are separate from blinded human ratings.",
        },
    }


def _arm_value(arm: dict | None, key: str, nested: str | None = None):
    if not arm or not arm.get("present"):
        return None
    value = arm.get(key)
    if nested is not None:
        if not isinstance(value, dict):
            return None
        value = value.get(nested)
    return value


def _fmt(value) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        return f"{value:,.2f}"
    return f"{value:,}" if isinstance(value, int) else str(value)


def _fmt_delta(before, after) -> str:
    if before is None or after is None:
        return "n/a"
    delta = after - before
    if isinstance(delta, float):
        return f"{delta:+,.2f}"
    return f"{delta:+,}"


def render_report(summary: dict) -> str:
    metadata = summary["metadata"]
    arms = summary["arms"]
    guardrails = summary["guardrails"]
    lines = [
        f"# Automated evaluation report: {summary['run_id']}",
        "",
        "Automated deterministic metrics only. This report separates tool counts from human ratings, "
        "includes no human ratings, and computes no AI-detector score.",
        "",
        "## Run metadata",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| git_sha | `{metadata['git_sha']}` |",
        f"| humanise_version | `{metadata['humanise_version']}` |",
        f"| model | {metadata['model']} |",
        f"| timestamp | {metadata['timestamp']} |",
        "",
        "## Three-arm automated comparison",
        "",
        "| Metric | Arm A (generic) | Arm B (core) | Arm C (verified) |",
        "|---|---:|---:|---:|",
    ]
    arm_ids = [arm_id for arm_id, _filename, _label in ARMS]
    metrics = [
        ("Passages scored", "items_scored", None),
        ("Words", "words", None),
        ("Pattern hits", "pattern_hits", None),
        ("Pattern hits per 1,000 words", "pattern_hit_rate_per_1000_words", None),
        ("Em dashes", "em_dash_count", None),
        ("Stock-word hits", "stock_word_hits", None),
        ("Integrity findings", "integrity_findings", None),
        ("Patchwriting findings", "patchwriting_findings", None),
        ("Placeholders", "placeholders", None),
        ("Meaning-lock violations (raw)", "meaning_lock", "violations"),
        ("Passages with zero meaning-lock violations", "meaning_lock", "passages_preserved"),
        ("Locked-token preservation %", "meaning_lock", "locked_token_preservation_rate_pct"),
    ]
    for label, key, nested in metrics:
        values = [_fmt(_arm_value(arms.get(arm_id), key, nested)) for arm_id in arm_ids]
        lines.append(f"| {label} | " + " | ".join(values) + " |")
    lines.extend([
        "",
        "### Per-item meaning-lock counts",
        "",
        "| Item | Level | Domain | Arm A violations | Arm B violations | Arm C violations |",
        "|---|---:|---|---:|---:|---:|",
    ])
    by_arm = {}
    for arm_id in arm_ids:
        arm = arms.get(arm_id)
        if arm and arm.get("present"):
            by_arm[arm_id] = {entry["id"]: entry for entry in arm.get("per_item", [])}
        else:
            by_arm[arm_id] = {}
    item_ids = []
    for arm_id in arm_ids:
        for item_id in by_arm[arm_id]:
            if item_id not in item_ids:
                item_ids.append(item_id)
    for item_id in item_ids:
        sample = next((by_arm[arm_id][item_id] for arm_id in arm_ids if item_id in by_arm[arm_id]), None)
        counts = []
        for arm_id in arm_ids:
            entry = by_arm[arm_id].get(item_id)
            counts.append(str(entry["meaning_violations"]) if entry else "n/a")
        lines.append(
            f"| {item_id} | {sample['level']} | {sample['domain']} | " + " | ".join(counts) + " |"
        )
    lines.extend([
        "",
        "## Guardrail results",
        "",
        f"Passed **{guardrails.get('passed', 0)} / {guardrails.get('total', 0)}** "
        f"({_fmt(guardrails.get('pass_rate_pct', 0.0))}%).",
        "",
        "| Case | Check | Result | Notes |",
        "|---|---|---|---|",
    ])
    for case in guardrails.get("cases", []):
        note = "; ".join(case.get("reasons", [])) or "passed"
        note = note.replace("|", "/")
        lines.append(
            f"| {case['id']} | {case['check']} | {'PASS' if case['passed'] else 'FAIL'} | {note} |"
        )
    if not guardrails.get("cases"):
        lines.append("| n/a | n/a | n/a | guardrails.json not present |")
    bundle = summary.get("rater_bundle")
    lines.extend([
        "",
        "## Human ratings",
        "",
        "No human ratings are included in this run. Automated metrics above are not human ratings, "
        "preference scores, voice-match scores, or proof of prose quality. Use the blinded rater bundle "
        "with `benchmark/RATING-PROTOCOL.md` and analyse returned sheets with `benchmark/scripts/analyse.py`.",
        "",
    ])
    if bundle:
        lines.extend([
            f"Blinded rater bundle written to `{bundle['path']}/` with {bundle['items']} items and "
            f"{bundle['orders']} presentation orders. Keep `{bundle['key_path']}/` private.",
            "",
        ])
    else:
        lines.extend([
            "No rater bundle was written because both Arm A and Arm C outputs were not present.",
            "",
        ])
    lines.extend([
        "## Method and limits",
        "",
        "- **Automated tools only.** `lint.py` supplies countable prose patterns, `meaning_diff.py` supplies locked-token "
        "differences at each passage's triage stakes level and domain, and `integrity_check.py` supplies citation, "
        "patchwriting, and placeholder findings using the claim-list source extracts.",
        "- **Raw meaning-lock counts.** Seeded-error corrections that change a locked token are still reported as raw "
        "violations; inspect the passage and supplied claim list before treating a violation as unintended drift.",
        "- **Guardrails.** Pass/fail rules come from `benchmark/data/guardrail-cases.json` and are deterministic checks, "
        "not a semantic proof.",
        "- **No network or detector score.** No network calls, model calls, or AI-detector scores are used.",
        "",
        "## Reproduce",
        "",
        "```bash",
        f"python -B benchmark/scripts/score_eval.py --run-dir {summary.get('run_dir', summary['run_id'])} --model \"{metadata['model']}\"",
        "```",
        "",
    ])
    return "\n".join(lines).rstrip() + "\n"


def compare_summaries(path_a: Path, path_b: Path) -> str:
    summary_a = json.loads(path_a.read_text(encoding="utf-8"))
    summary_b = json.loads(path_b.read_text(encoding="utf-8"))
    lines = [
        "# Eval comparison",
        "",
        "| Field | Run A | Run B |",
        "|---|---|---|",
    ]
    for field in ("git_sha", "humanise_version", "model", "timestamp"):
        lines.append(
            f"| {field} | {summary_a.get('metadata', {}).get(field, '')} | "
            f"{summary_b.get('metadata', {}).get(field, '')} |"
        )
    lines.extend([
        "",
        "| Arm | Metric | Run A | Run B | Delta (B - A) |",
        "|---|---|---:|---:|---:|",
    ])
    arm_ids = [arm_id for arm_id, _filename, _label in ARMS]
    for arm_id in arm_ids:
        arm_a = summary_a.get("arms", {}).get(arm_id)
        arm_b = summary_b.get("arms", {}).get(arm_id)
        if not (arm_a and arm_a.get("present")) and not (arm_b and arm_b.get("present")):
            continue
        for label, key, nested in (
            ("passages scored", "items_scored", None),
            ("pattern hits per 1,000 words", "pattern_hit_rate_per_1000_words", None),
            ("em dashes", "em_dash_count", None),
            ("integrity findings", "integrity_findings", None),
            ("meaning-lock violations", "meaning_lock", "violations"),
            ("passages with zero meaning-lock violations", "meaning_lock", "passages_preserved"),
            ("locked-token preservation %", "meaning_lock", "locked_token_preservation_rate_pct"),
        ):
            value_a = _arm_value(arm_a, key, nested)
            value_b = _arm_value(arm_b, key, nested)
            lines.append(
                f"| {arm_id} | {label} | {_fmt(value_a)} | {_fmt(value_b)} | {_fmt_delta(value_a, value_b)} |"
            )
    guard_a = summary_a.get("guardrails", {})
    guard_b = summary_b.get("guardrails", {})
    passed_a = guard_a.get("passed")
    passed_b = guard_b.get("passed")
    lines.append(
        f"| guardrails | passed / total | {passed_a}/{guard_a.get('total')} | "
        f"{passed_b}/{guard_b.get('total')} | {_fmt_delta(passed_a, passed_b)} |"
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score saved Humanise evaluation outputs deterministically.")
    parser.add_argument("--run-dir", help="Run folder with arm-generic.json, arm-humanise-core.json, arm-humanise-verified.json, guardrails.json")
    parser.add_argument("--model", default="unknown", help="Model name recorded in run metadata")
    parser.add_argument("--compare", nargs=2, metavar=("SUMMARY_A", "SUMMARY_B"), help="Compare two summary.json files")
    args = parser.parse_args(argv)
    if args.compare:
        path_a = Path(args.compare[0])
        path_b = Path(args.compare[1])
        try:
            print(compare_summaries(path_a, path_b), end="")
        except (OSError, json.JSONDecodeError) as exc:
            print(f"score_eval.py: {exc}", file=sys.stderr)
            return 2
        return 0
    if not args.run_dir:
        print("score_eval.py: --run-dir or --compare is required", file=sys.stderr)
        return 2
    run_dir = Path(args.run_dir).expanduser().resolve()
    if not run_dir.is_dir():
        print(f"score_eval.py: run directory not found: {run_dir}", file=sys.stderr)
        return 2
    try:
        summary = build_summary(run_dir, args.model)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"score_eval.py: {exc}", file=sys.stderr)
        return 2
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (run_dir / "report.md").write_text(render_report(summary), encoding="utf-8")
    print(f"Wrote {run_dir / 'summary.json'}")
    print(f"Wrote {run_dir / 'report.md'}")
    for arm_id, _filename, label in ARMS:
        arm = summary["arms"][arm_id]
        if arm.get("present"):
            print(
                f"{label}: {arm['items_scored']} passages, {arm['meaning_lock']['violations']} raw meaning-lock violations, "
                f"{arm['pattern_hit_rate_per_1000_words']:.2f} pattern hits per 1,000 words"
            )
        else:
            print(f"{label}: missing")
    guardrails = summary["guardrails"]
    print(f"Guardrails: {guardrails['passed']} / {guardrails['total']} passed")
    if summary.get("rater_bundle"):
        print(f"Rater bundle: {run_dir / summary['rater_bundle']['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
