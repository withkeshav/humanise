#!/usr/bin/env python3
"""Zero-cost deterministic evaluation over the public dev set and pilot edits.

Usage:
    python -B benchmark/scripts/run_deterministic_eval.py
    python -B benchmark/scripts/run_deterministic_eval.py --json
    python -B benchmark/scripts/run_deterministic_eval.py --out path/to/report.md

This script runs Humanise's deterministic stdlib tools (lint.py,
meaning_diff.py, integrity_check.py) on:
  - benchmark/data/dev-passages.json as a source baseline
  - benchmark/results/pilot-2026-12-21/generic-edits.json and humanise-edits.json
    paired against the source passages in the dev set

It writes benchmark/results/deterministic-baseline.md by default. This is an
automated deterministic evaluation, not a blinded human rating, not a quality
proof, and not an AI-detector benchmark. It makes no network calls.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "humanise" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import integrity_check  # noqa: E402
import lint  # noqa: E402
import meaning_diff  # noqa: E402

DEV_PATH = ROOT / "benchmark" / "data" / "dev-passages.json"
PILOT_DIR = ROOT / "benchmark" / "results" / "pilot-2026-12-21"
GENERIC_PATH = PILOT_DIR / "generic-edits.json"
HUMANISE_PATH = PILOT_DIR / "humanise-edits.json"
OUT_PATH = ROOT / "benchmark" / "results" / "deterministic-baseline.md"


def _triage_stakes(item: dict) -> tuple[int, str]:
    """Infer the triage stakes level and domain from passage metadata, then id."""
    genre = str(item.get("genre", "")).lower()
    item_id = str(item.get("id", "")).lower()
    if genre == "legal" or item_id.startswith("legal"):
        return 3, "legal"
    if genre == "finance" or item_id.startswith("finance"):
        return 3, "finance"
    if genre == "academic" or item_id.startswith("acad"):
        return 2, "academic"
    if genre in {"technical", "technical-docs"}:
        return 2, "technical"
    if genre == "social" or item_id.startswith("social"):
        return 0, "general"
    return 1, "general"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _rate_per_1000(count: int, words: int) -> float:
    if words <= 0:
        return 0.0
    return round(count * 1000.0 / words, 2)


def _pct(count: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round(count * 100.0 / total, 1)


def _analyse_text(text: str) -> dict:
    lint_result = lint.analyse(text)
    words = int(lint_result["words"])
    em_dashes = sum(int(item.get("count", 0)) for item in lint_result["em_dashes"])
    stock_words = len(lint_result["stock_words"])
    stock_phrases = len(lint_result["stock_phrases"])
    connectors = len(lint_result["connectors"])
    negative = len(lint_result["negative_parallelism"])
    trailing = len(lint_result["trailing_ing"])
    uniform_sentence = len(lint_result["uniform_sentence_runs"])
    uniform_paragraph = len(lint_result["uniform_paragraph_runs"])
    repeated_openers = sum(int(item.get("count", 0)) for item in lint_result["repeated_openers"])
    anaphora = sum(int(item.get("count", 0)) for item in lint_result["anaphora_runs"])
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
    stdev = lint_result["sentence_stats"].get("stdev") or 0.0
    integrity = integrity_check.audit_integrity(text, {})
    placeholder_findings = sum(1 for finding in integrity["findings"] if finding.get("type") == "placeholder")
    return {
        "words": words,
        "pattern_hits": pattern_hits,
        "em_dash_count": em_dashes,
        "stock_word_hits": stock_words,
        "stock_phrase_hits": stock_phrases,
        "connectors": connectors,
        "negative_parallelism": negative,
        "trailing_ing": trailing,
        "uniform_sentence_runs": uniform_sentence,
        "uniform_paragraph_runs": uniform_paragraph,
        "repeated_openers": repeated_openers,
        "anaphora_runs": anaphora,
        "sentence_length_stdev": float(stdev),
        "integrity_findings": len(integrity["findings"]),
        "integrity_finding_types": [finding.get("type", "unknown") for finding in integrity["findings"]],
        "placeholder_findings": placeholder_findings,
        "placeholders": len(integrity["placeholders"]),
    }


def _aggregate(texts: list[str]) -> dict:
    analyses = [_analyse_text(text) for text in texts]
    words = sum(item["words"] for item in analyses)
    pattern_hits = sum(item["pattern_hits"] for item in analyses)
    em_dashes = sum(item["em_dash_count"] for item in analyses)
    stock_words = sum(item["stock_word_hits"] for item in analyses)
    stock_phrases = sum(item["stock_phrase_hits"] for item in analyses)
    findings = sum(item["integrity_findings"] for item in analyses)
    placeholder_findings = sum(item["placeholder_findings"] for item in analyses)
    placeholders = sum(item["placeholders"] for item in analyses)
    finding_types = Counter()
    for item in analyses:
        finding_types.update(item["integrity_finding_types"])
    stdevs = [item["sentence_length_stdev"] for item in analyses]
    return {
        "passages": len(texts),
        "words": words,
        "pattern_hits": pattern_hits,
        "pattern_hit_rate_per_1000_words": _rate_per_1000(pattern_hits, words),
        "em_dash_count": em_dashes,
        "em_dash_per_1000_words": _rate_per_1000(em_dashes, words),
        "stock_word_hits": stock_words,
        "stock_word_density_per_1000_words": _rate_per_1000(stock_words, words),
        "stock_phrase_hits": stock_phrases,
        "stock_phrase_density_per_1000_words": _rate_per_1000(stock_phrases, words),
        "sentence_length_stdev": round(statistics.fmean(stdevs), 3) if stdevs else 0.0,
        "integrity_findings": findings,
        "integrity_findings_per_1000_words": _rate_per_1000(findings, words),
        "integrity_finding_types": dict(sorted(finding_types.items())),
        "placeholder_findings": placeholder_findings,
        "placeholders": placeholders,
    }


def _category_counter(items: list[dict]) -> dict:
    counter = Counter(item.get("category", "unknown") for item in items)
    return dict(sorted(counter.items()))


def _compare_meaning(source: str, edit: str, level: int, domain: str) -> dict:
    result = meaning_diff.compare_meaning(source, edit, level=level, domain=domain)
    _plain, before_occurrences = meaning_diff.extract_occurrences(source, level, domain)
    before_locked = len(before_occurrences)
    removed_count = len(result["removed"])
    return {
        "level": level,
        "domain": domain,
        "violations": int(result["violations"]),
        "passed": bool(result["passed"]),
        "locked_before": before_locked,
        "locked_present": max(0, before_locked - removed_count),
        "removed_count": removed_count,
        "added_count": len(result["added"]),
        "context_changes": len(result["context_changes"]),
        "removed": result["removed"],
        "added": result["added"],
        "contexts": result["context_changes"],
    }


def _meaning_summary(pairs: list[dict]) -> dict:
    violations = sum(item["violations"] for item in pairs)
    preserved = sum(1 for item in pairs if item["passed"])
    locked_before = sum(item["locked_before"] for item in pairs)
    locked_present = sum(item["locked_present"] for item in pairs)
    removed = sum(item["removed_count"] for item in pairs)
    added = sum(item["added_count"] for item in pairs)
    contexts = sum(item["context_changes"] for item in pairs)
    added_categories = Counter()
    removed_categories = Counter()
    context_categories = Counter()
    for item in pairs:
        added_categories.update(entry.get("category", "unknown") for entry in item["added"])
        removed_categories.update(entry.get("category", "unknown") for entry in item["removed"])
        context_categories.update(entry.get("category", "unknown") for entry in item["contexts"])
    return {
        "pairs": len(pairs),
        "level_policy": "actual triage stakes level and domain per passage",
        "violations": violations,
        "passages_preserved": preserved,
        "passage_preservation_rate_pct": _pct(preserved, len(pairs)),
        "locked_tokens_before": locked_before,
        "locked_tokens_present": locked_present,
        "locked_tokens_removed": removed,
        "locked_tokens_added": added,
        "context_changes": contexts,
        "locked_token_preservation_rate_pct": 100.0 if locked_before == 0 else _pct(locked_present, locked_before),
        "added_by_category": dict(sorted(added_categories.items())),
        "removed_by_category": dict(sorted(removed_categories.items())),
        "context_by_category": dict(sorted(context_categories.items())),
        "per_passage": [
            {
                "id": item["id"],
                "genre": item["genre"],
                "level": item["level"],
                "domain": item["domain"],
                "violations": item["violations"],
                "passed": item["passed"],
                "locked_before": item["locked_before"],
                "locked_present": item["locked_present"],
                "removed": item["removed_count"],
                "added": item["added_count"],
                "context_changes": item["context_changes"],
            }
            for item in pairs
        ],
    }


def build_report() -> dict:
    dev_data = json.loads(DEV_PATH.read_text(encoding="utf-8"))
    generic_data = json.loads(GENERIC_PATH.read_text(encoding="utf-8"))
    humanise_data = json.loads(HUMANISE_PATH.read_text(encoding="utf-8"))
    items = dev_data.get("items", [])
    by_id = {item["id"]: item for item in items}
    dev_source = _aggregate([item["text"] for item in items])
    generic_items = generic_data.get("items", {})
    humanise_items = humanise_data.get("items", {})
    pilot_ids = sorted(set(generic_items) & set(humanise_items) & set(by_id))
    if not pilot_ids:
        raise ValueError("no overlapping pilot items and dev passages")
    source_metrics = _aggregate([by_id[item_id]["text"] for item_id in pilot_ids])
    generic_metrics = _aggregate([generic_items[item_id] for item_id in pilot_ids])
    humanise_metrics = _aggregate([humanise_items[item_id] for item_id in pilot_ids])
    conditions = {
        "source": source_metrics,
        "generic": generic_metrics,
        "humanise": humanise_metrics,
    }
    generic_pairs = []
    humanise_pairs = []
    for item_id in pilot_ids:
        item = by_id[item_id]
        source_text = item["text"]
        level, domain = _triage_stakes(item)
        generic_compare = _compare_meaning(source_text, generic_items[item_id], level, domain)
        generic_compare.update({"id": item_id, "genre": item["genre"]})
        humanise_compare = _compare_meaning(source_text, humanise_items[item_id], level, domain)
        humanise_compare.update({"id": item_id, "genre": item["genre"]})
        generic_pairs.append(generic_compare)
        humanise_pairs.append(humanise_compare)
    evaluated_texts = len(items) + len(pilot_ids) * 3
    total_evaluated_words = dev_source["words"] + source_metrics["words"] + generic_metrics["words"] + humanise_metrics["words"]
    return {
        "schema_version": 1,
        "report": "deterministic-baseline",
        "status": "automated deterministic evaluation",
        "notice": (
            "Automated deterministic evaluation on the public dev set and the 2026-12-21 three-item pilot edits. "
            "This is not a blinded human rater score, not a quality proof, and not an AI-detector benchmark. "
            "It reports counts from lint.py, meaning_diff.py, and integrity_check.py only."
        ),
        "not_human_rated": True,
        "not_ai_detector_benchmark": True,
        "inputs": {
            "dev_passages": {
                "path": "benchmark/data/dev-passages.json",
                "sha256": _sha256(DEV_PATH),
            },
            "generic_edits": {
                "path": "benchmark/results/pilot-2026-12-21/generic-edits.json",
                "sha256": _sha256(GENERIC_PATH),
            },
            "humanise_edits": {
                "path": "benchmark/results/pilot-2026-12-21/humanise-edits.json",
                "sha256": _sha256(HUMANISE_PATH),
            },
        },
        "totals": {
            "unique_dev_passages": len(items),
            "pilot_paired_passages": len(pilot_ids),
            "evaluated_texts": evaluated_texts,
            "dev_source_words": dev_source["words"],
            "pilot_condition_words": {
                "source": source_metrics["words"],
                "generic": generic_metrics["words"],
                "humanise": humanise_metrics["words"],
            },
            "total_evaluated_words": total_evaluated_words,
        },
        "dev_source": dev_source,
        "pilot_paired": {
            "ids": pilot_ids,
            "conditions": conditions,
            "meaning_lock": {
                "generic": _meaning_summary(generic_pairs),
                "humanise": _meaning_summary(humanise_pairs),
            },
        },
    }


def _fmt(value) -> str:
    return f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"


def render_markdown(report: dict) -> str:
    totals = report["totals"]
    dev = report["dev_source"]
    pilot = report["pilot_paired"]
    conditions = pilot["conditions"]
    lines = [
        "# Deterministic baseline",
        "",
        "Automated deterministic evaluation on the public dev set and the 2026-12-21 three-item pilot edits. "
        "This is not a blinded human rater score, not a quality proof, and not an AI-detector benchmark. "
        "It reports counts from `lint.py`, `meaning_diff.py`, and `integrity_check.py` only. Every figure comes from "
        "`python -B benchmark/scripts/run_deterministic_eval.py` with no model calls or network access.",
        "",
        "## Scope and totals",
        "",
        "| Item | Value |",
        "|---|---|",
        f"| Unique dev passages | {totals['unique_dev_passages']:,} |",
        f"| Pilot paired passages | {totals['pilot_paired_passages']:,} |",
        f"| Text evaluations ({totals['unique_dev_passages']} dev source + {totals['pilot_paired_passages']} pilot x 3 conditions) | {totals['evaluated_texts']:,} |",
        f"| Dev source words | {totals['dev_source_words']:,} |",
        f"| Pilot source words | {totals['pilot_condition_words']['source']:,} |",
        f"| Pilot generic edit words | {totals['pilot_condition_words']['generic']:,} |",
        f"| Pilot Humanise edit words | {totals['pilot_condition_words']['humanise']:,} |",
        f"| Total words across all evaluated texts | {totals['total_evaluated_words']:,} |",
        "",
        "## Public dev source baseline (12 passages)",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Passages | {dev['passages']:,} |",
        f"| Words | {dev['words']:,} |",
        f"| Pattern hits | {dev['pattern_hits']:,} |",
        f"| Pattern hit rate per 1,000 words | {_fmt(dev['pattern_hit_rate_per_1000_words'])} |",
        f"| Em-dash count | {dev['em_dash_count']:,} |",
        f"| Em dashes per 1,000 words | {_fmt(dev['em_dash_per_1000_words'])} |",
        f"| Stock-word hits | {dev['stock_word_hits']:,} |",
        f"| Stock-word density per 1,000 words | {_fmt(dev['stock_word_density_per_1000_words'])} |",
        f"| Stock-phrase hits | {dev['stock_phrase_hits']:,} |",
        f"| Mean passage sentence-length standard deviation | {_fmt(dev['sentence_length_stdev'])} |",
        f"| Integrity findings | {dev['integrity_findings']:,} |",
        f"| Integrity findings per 1,000 words | {_fmt(dev['integrity_findings_per_1000_words'])} |",
        f"| Placeholders | {dev['placeholders']:,} |",
        "",
        "## Pilot paired comparison (3 passages: source vs generic edit vs Humanise edit)",
        "",
        "| Metric | Source | Generic edit | Humanise edit |",
        "|---|---:|---:|---:|",
        f"| Passages | {conditions['source']['passages']} | {conditions['generic']['passages']} | {conditions['humanise']['passages']} |",
        f"| Words | {_fmt(conditions['source']['words'])} | {_fmt(conditions['generic']['words'])} | {_fmt(conditions['humanise']['words'])} |",
        f"| Pattern hits | {_fmt(conditions['source']['pattern_hits'])} | {_fmt(conditions['generic']['pattern_hits'])} | {_fmt(conditions['humanise']['pattern_hits'])} |",
        f"| Pattern hit rate per 1,000 words | {_fmt(conditions['source']['pattern_hit_rate_per_1000_words'])} | {_fmt(conditions['generic']['pattern_hit_rate_per_1000_words'])} | {_fmt(conditions['humanise']['pattern_hit_rate_per_1000_words'])} |",
        f"| Em-dash count | {conditions['source']['em_dash_count']} | {conditions['generic']['em_dash_count']} | {conditions['humanise']['em_dash_count']} |",
        f"| Stock-word hits | {conditions['source']['stock_word_hits']} | {conditions['generic']['stock_word_hits']} | {conditions['humanise']['stock_word_hits']} |",
        f"| Stock-word density per 1,000 words | {_fmt(conditions['source']['stock_word_density_per_1000_words'])} | {_fmt(conditions['generic']['stock_word_density_per_1000_words'])} | {_fmt(conditions['humanise']['stock_word_density_per_1000_words'])} |",
        f"| Mean passage sentence-length standard deviation | {_fmt(conditions['source']['sentence_length_stdev'])} | {_fmt(conditions['generic']['sentence_length_stdev'])} | {_fmt(conditions['humanise']['sentence_length_stdev'])} |",
        f"| Integrity findings | {conditions['source']['integrity_findings']} | {conditions['generic']['integrity_findings']} | {conditions['humanise']['integrity_findings']} |",
        f"| Placeholders | {conditions['source']['placeholders']} | {conditions['generic']['placeholders']} | {conditions['humanise']['placeholders']} |",
        "",
        "## Meaning-lock preservation via meaning_diff.py (actual triage stakes level and domain)",
        "",
        "| Metric | Generic edit | Humanise edit |",
        "|---|---:|---:|",
        f"| Paired passages | {pilot['meaning_lock']['generic']['pairs']} | {pilot['meaning_lock']['humanise']['pairs']} |",
        f"| Meaning-lock violations | {pilot['meaning_lock']['generic']['violations']} | {pilot['meaning_lock']['humanise']['violations']} |",
        f"| Passages with zero violations | {pilot['meaning_lock']['generic']['passages_preserved']} | {pilot['meaning_lock']['humanise']['passages_preserved']} |",
        f"| Passage preservation rate | {_fmt(pilot['meaning_lock']['generic']['passage_preservation_rate_pct'])}% | {_fmt(pilot['meaning_lock']['humanise']['passage_preservation_rate_pct'])}% |",
        f"| Locked tokens before edits | {pilot['meaning_lock']['generic']['locked_tokens_before']} | {pilot['meaning_lock']['humanise']['locked_tokens_before']} |",
        f"| Locked tokens still present | {pilot['meaning_lock']['generic']['locked_tokens_present']} | {pilot['meaning_lock']['humanise']['locked_tokens_present']} |",
        f"| Locked tokens removed | {pilot['meaning_lock']['generic']['locked_tokens_removed']} | {pilot['meaning_lock']['humanise']['locked_tokens_removed']} |",
        f"| Locked tokens added | {pilot['meaning_lock']['generic']['locked_tokens_added']} | {pilot['meaning_lock']['humanise']['locked_tokens_added']} |",
        f"| Locked-token preservation rate | {_fmt(pilot['meaning_lock']['generic']['locked_token_preservation_rate_pct'])}% | {_fmt(pilot['meaning_lock']['humanise']['locked_token_preservation_rate_pct'])}% |",
        f"| Context changes | {pilot['meaning_lock']['generic']['context_changes']} | {pilot['meaning_lock']['humanise']['context_changes']} |",
        "",
        "Per-passage meaning-lock results at the passage's triage level and domain:",
        "",
        "| Item | Genre | Level | Domain | Generic violations | Humanise violations |",
        "|---|---|---:|---|---:|---:|",
    ]
    generic_by_id = {item["id"]: item for item in pilot["meaning_lock"]["generic"]["per_passage"]}
    humanise_by_id = {item["id"]: item for item in pilot["meaning_lock"]["humanise"]["per_passage"]}
    for item_id in pilot["ids"]:
        generic = generic_by_id[item_id]
        humanise = humanise_by_id[item_id]
        lines.append(
            f"| {item_id} | {generic['genre']} | {generic['level']} | {generic['domain']} | "
            f"{generic['violations']} | {humanise['violations']} |"
        )
    categories = sorted(
        set(pilot["meaning_lock"]["generic"]["added_by_category"])
        | set(pilot["meaning_lock"]["generic"]["removed_by_category"])
        | set(pilot["meaning_lock"]["generic"]["context_by_category"])
        | set(pilot["meaning_lock"]["humanise"]["added_by_category"])
        | set(pilot["meaning_lock"]["humanise"]["removed_by_category"])
        | set(pilot["meaning_lock"]["humanise"]["context_by_category"])
    )
    if categories:
        lines.extend([
            "",
            "Drifted locked-token categories (added, removed, and context changes):",
            "",
            "| Category | Generic added | Generic removed | Generic context | Humanise added | Humanise removed | Humanise context |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ])
        generic_ml = pilot["meaning_lock"]["generic"]
        humanise_ml = pilot["meaning_lock"]["humanise"]
        for category in categories:
            lines.append(
                f"| {category} | {generic_ml['added_by_category'].get(category, 0)} | "
                f"{generic_ml['removed_by_category'].get(category, 0)} | {generic_ml['context_by_category'].get(category, 0)} | "
                f"{humanise_ml['added_by_category'].get(category, 0)} | {humanise_ml['removed_by_category'].get(category, 0)} | "
                f"{humanise_ml['context_by_category'].get(category, 0)} |"
            )
    lines.extend([
        "",
        "## Integrity findings by tool type",
        "",
        "| Dataset or condition | Total findings | Finding types |",
        "|---|---:|---|",
        f"| Dev source | {dev['integrity_findings']} | {', '.join(f'{k}={v}' for k, v in dev['integrity_finding_types'].items()) or 'none'} |",
        f"| Pilot source | {conditions['source']['integrity_findings']} | {', '.join(f'{k}={v}' for k, v in conditions['source']['integrity_finding_types'].items()) or 'none'} |",
        f"| Pilot generic edit | {conditions['generic']['integrity_findings']} | {', '.join(f'{k}={v}' for k, v in conditions['generic']['integrity_finding_types'].items()) or 'none'} |",
        f"| Pilot Humanise edit | {conditions['humanise']['integrity_findings']} | {', '.join(f'{k}={v}' for k, v in conditions['humanise']['integrity_finding_types'].items()) or 'none'} |",
        "",
        "## Method and limits",
        "",
        "- **Automated evaluation only.** These are deterministic tool counts on the public dev set and three pilot items. "
        "They are separate from blinded human rater scores and are not a quality proof. This is not an AI-detector benchmark.",
        "- **Pattern hits** count positive linter findings for em dashes, stock words, stock phrases, connectors, negative parallelism, "
        "trailing -ing clauses, uniform sentence runs, uniform paragraph runs, repeated openers, and consecutive same-opener runs.",
        "- **Stock-word density** counts single-word stock vocabulary hits per 1,000 words. Stock phrases are counted separately in pattern hits.",
        "- **Meaning lock** runs `meaning_diff.py` at each pilot passage's actual triage stakes level and domain: "
        "`social-01` at Level 0 / `general`, `acad-lit-01` at Level 2 / `academic`, and `legal-01` at Level 3 / `legal`. "
        "Passage preservation means zero lock violations. Locked-token preservation is locked tokens still present after edits divided by locked tokens before edits; "
        "removed tokens and context changes are listed separately. Humanise review placeholders are masked before extraction, and DOI spans are not double-counted as numbers.",
        "- **Integrity findings** come from `integrity_check.audit_integrity(text, {})` with no supplied source files. "
        "Placeholders are counted as reported by the tool.",
        "- **Sentence-length standard deviation** is the mean of each passage's population standard deviation reported by `lint.py`, "
        "used here as the rhythm-variance measure.",
        "- **Inputs are fixed files.** The script writes this report deterministically and makes no network calls or model calls.",
        "",
        "## Reproduce",
        "",
        "```bash",
        "python -B benchmark/scripts/run_deterministic_eval.py",
        "python -B benchmark/scripts/run_deterministic_eval.py --json",
        "```",
        "",
    ])
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the zero-cost deterministic evaluation on the dev and pilot data.")
    parser.add_argument("--json", action="store_true", help="Print the structured JSON report to stdout")
    parser.add_argument("--out", default=str(OUT_PATH), help="Markdown report path (default: benchmark/results/deterministic-baseline.md)")
    parser.add_argument("--no-write", action="store_true", help="Do not write the Markdown report")
    args = parser.parse_args(argv)
    try:
        report = build_report()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"run_deterministic_eval.py: {exc}", file=sys.stderr)
        return 2
    markdown = render_markdown(report)
    if not args.no_write:
        out = Path(args.out).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(markdown.encode("utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    dev = report["dev_source"]
    pilot = report["pilot_paired"]
    gen = pilot["conditions"]["generic"]
    hum = pilot["conditions"]["humanise"]
    dev_path = str(Path(args.out).expanduser().resolve())
    print(f"Deterministic baseline written to {dev_path}")
    print(
        f"Dev source baseline: {dev['passages']} passages, {dev['words']} words, "
        f"pattern hit rate {dev['pattern_hit_rate_per_1000_words']:.2f} per 1,000 words, "
        f"em dashes {dev['em_dash_count']}, stock-word density {dev['stock_word_density_per_1000_words']:.2f} per 1,000 words."
    )
    print(
        f"Pilot paired ({pilot['meaning_lock']['humanise']['pairs']} passages): "
        f"generic pattern hit rate {gen['pattern_hit_rate_per_1000_words']:.2f}, "
        f"Humanise edit {hum['pattern_hit_rate_per_1000_words']:.2f}; "
        f"meaning-lock violations generic {pilot['meaning_lock']['generic']['violations']} vs Humanise {pilot['meaning_lock']['humanise']['violations']}; "
        f"passage preservation {pilot['meaning_lock']['generic']['passage_preservation_rate_pct']:.1f}% vs {pilot['meaning_lock']['humanise']['passage_preservation_rate_pct']:.1f}%."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
