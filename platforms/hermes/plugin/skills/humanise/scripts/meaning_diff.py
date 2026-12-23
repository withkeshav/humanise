#!/usr/bin/env python3
"""Deterministic Level 0 to Level 3 meaning-lock verifier.

Usage:
    python meaning_diff.py --before BEFORE --after AFTER --level 2 --domain general --format text

This extends the locked-token engine already in lint.py with level and domain
rules. It reports additions, removals, and context changes for locked tokens.
It is deterministic and heuristic, not a proof of meaning.

Exit codes:
    0: no locked-token violations
    1: lock violations found
    2: input or usage error
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
sys.dont_write_bytecode = True
import lint as _lint  # noqa: E402

LEVELS = (0, 1, 2, 3)
DOMAINS = ("general", "academic", "legal", "finance", "technical")
FORMATS = ("text", "json", "sarif")

ALL_LEVEL_CATEGORIES = {
    "quote", "url", "citation", "code", "doi", "cli_flag", "file_path", "cross_reference",
}
LEVEL_TWO_CATEGORIES = {"date", "unit", "number", "statistic", "reporting_period"}
LATE_CATEGORIES = {"negation", "modal"}

DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", re.IGNORECASE)
CLI_FLAG_RE = re.compile(r"(?<![\w-])--[A-Za-z0-9][A-Za-z0-9-]*|(?<![\w-])-[A-Za-z]\b")
FILE_PATH_RE = re.compile(
    r"(?<![\w])(?:[A-Za-z]:[\\/]|\.{1,2}[/\\]|/)?(?:[A-Za-z0-9_.-]+[/\\])+[A-Za-z0-9_.-]+(?:\.[A-Za-z0-9]{1,8})?"
)
CROSS_REFERENCE_RE = re.compile(
    r"\b(?i:Section|Clause|Table|Appendix|Figure|Fig\.|Article|Paragraph|Schedule|Annex)\s+"
    r"(?:(?:\d+(?:\.\d+)*|[A-Z](?:\d+)?)(?:\([A-Za-z0-9]+\))?)(?![A-Za-z0-9])"
)
REPORTING_PERIOD_RE = re.compile(
    r"\b(?:Q[1-4](?:\s+(?:19|20)\d{2})?|FY\s?(?:19|20)?\d{2,4}|H[12](?:\s+(?:19|20)\d{2})?)\b",
    re.IGNORECASE,
)
SAMPLE_SIZE_RE = re.compile(r"\bn\s*=\s*\d[\d,]*\b", re.IGNORECASE)
P_VALUE_RE = re.compile(r"\bp\s*(?:<|>|<=|>=|=|≤|≥)\s*(?:0?\.\d+|\d+(?:\.\d+)?)\b", re.IGNORECASE)
CI_RE = re.compile(
    r"\b\d{1,3}(?:\.\d+)?%\s*CI\b"
    r"|\bCI\s*(?:[:=]|\[)?\s*\[?\s*[-+]?\d+(?:\.\d+)?\s*(?:,|to|-)\s*[-+]?\d+(?:\.\d+)?",
    re.IGNORECASE,
)
EFFECT_SIZE_RE = re.compile(
    r"\b(?:Cohen['’]?s\s+d|Cronbach['’]?s\s+alpha|eta\s+squared|η²|odds\s+ratio|hazard\s+ratio|"
    r"risk\s+ratio|effect\s+size|OR|HR|RR|d|r)\s*[=:]\s*[+-]?\d+(?:\.\d+)?",
    re.IGNORECASE,
)
LEGAL_TERMS = (
    "shall not", "must not", "may not", "provided that", "subject to", "notwithstanding",
    "not", "no", "never", "shall", "must", "may", "will", "unless", "except", "indemnify", "liable",
)
LEGAL_RE = re.compile(
    r"(?<![A-Za-z])(?:" + "|".join(re.escape(term) for term in sorted(LEGAL_TERMS, key=len, reverse=True)) + r")(?![A-Za-z])",
    re.IGNORECASE,
)
FINANCE_BASIS = ("non-gaap", "constant currency", "pro forma", "gaap", "ifrs", "adjusted", "unaudited")
FINANCE_FORECAST = ("preliminary", "projected", "estimated", "guidance", "expected")
FINANCE_BASIS_RE = re.compile(
    r"(?<![A-Za-z])(?:" + "|".join(re.escape(term) for term in sorted(FINANCE_BASIS, key=len, reverse=True)) + r")(?![A-Za-z])",
    re.IGNORECASE,
)
FINANCE_FORECAST_RE = re.compile(
    r"(?<![A-Za-z])(?:" + "|".join(re.escape(term) for term in sorted(FINANCE_FORECAST, key=len, reverse=True)) + r")(?![A-Za-z])",
    re.IGNORECASE,
)
DEFINED_TERM_RE = re.compile(
    r"^[A-Z][A-Za-z0-9'’-]*(?:\s+(?:(?:of|and|the|for|to|in|on|or)\s+)?[A-Z][A-Za-z0-9'’-]*)*$"
)
UNQUOTED_DEFINED_TERM_RE = re.compile(
    r"\b[A-Z][A-Za-z0-9'’-]+(?:\s+(?:(?:of|and|the|for|to|in|on|or)\s+)?[A-Z][A-Za-z0-9'’-]+)+"
)


PLACEHOLDER_RE = re.compile(
    r"\[(?:CITATION NEEDED|UNVERIFIED|LEGAL REVIEW NEEDED|FINANCE REVIEW NEEDED|NAME TO CONFIRM):[^\]]*\]",
    re.IGNORECASE,
)
DEFINED_TERM_STARTERS = {
    "a", "after", "all", "an", "any", "appendix", "article", "as", "at", "before", "by",
    "clause", "dear", "during", "each", "every", "figure", "for", "from", "he", "her", "his",
    "however", "if", "in", "it", "its", "meanwhile", "my", "nevertheless", "no", "not",
    "nothing", "notice", "on", "our", "paragraph", "please", "schedule", "section", "she",
    "such", "table", "thank", "that", "the", "their", "these", "they", "this", "those",
    "thus", "to", "under", "unless", "upon", "we", "where", "when", "with", "you", "your",
}


def _mask_placeholders(raw: str) -> str:
    """Mask Humanise review placeholders without changing offsets or line numbers."""
    return PLACEHOLDER_RE.sub(
        lambda match: "".join("\n" if ch == "\n" else "\r" if ch == "\r" else " " for ch in match.group(0)),
        raw,
    )


def _add_unquoted_defined_terms(text: str, occurrences: list[dict]) -> str:
    spans = []
    for match in UNQUOTED_DEFINED_TERM_RE.finditer(text):
        spans.append(match.span())
        original = match.group(0)
        words = original.split()
        while words and words[0].strip("'’").lower() in DEFINED_TERM_STARTERS:
            words.pop(0)
        if len(words) < 2:
            continue
        candidate = " ".join(words).strip(".,;:")
        if not UNQUOTED_DEFINED_TERM_RE.fullmatch(candidate):
            continue
        local = original.find(words[0])
        start = match.start() + (local if local >= 0 else 0)
        occurrences.append(
            {
                "category": "defined_term",
                "text": candidate,
                "start": start,
                "end": match.end(),
            }
        )
    return _lint.mask_spans(text, spans)


def _normalise_quote_text(text: str) -> str:
    """Ignore wrapping whitespace and typographic apostrophe differences, not wording."""
    value = _lint.normal_space(text).replace("’", "'").replace("‘", "'")
    return value.rstrip(".,;:")


def _line_snippet(raw: str, offset: int) -> tuple[int | None, str]:
    if offset is None or offset < 0:
        return None, ""
    line_no = raw.count("\n", 0, offset) + 1
    lines = raw.splitlines()
    if 1 <= line_no <= len(lines):
        return line_no, lines[line_no - 1].strip()[:160]
    return line_no, ""


def _allowed_categories(level: int, domain: str) -> set[str]:
    allowed = set(ALL_LEVEL_CATEGORIES)
    if level >= 2:
        allowed |= LEVEL_TWO_CATEGORIES
    if level >= 3:
        allowed |= LATE_CATEGORIES
        if domain == "legal":
            allowed.discard("negation")
            allowed.discard("modal")
            allowed.add("legal_term")
            allowed.add("defined_term")
        elif domain == "finance":
            allowed.add("finance_basis")
            allowed.add("finance_qualifier")
    return allowed


def _is_probable_path(value: str) -> bool:
    if value.startswith(("./", "../", "/", ".\\", "..\\")) or "\\" in value:
        return True
    if "." in value.split("/")[-1]:
        return True
    return value.count("/") >= 2


def _add_occurrences(
    text: str,
    pattern: re.Pattern,
    category: str,
    occurrences: list[dict],
    *,
    normaliser=None,
    filter_fn=None,
) -> str:
    spans = []
    for match in pattern.finditer(text):
        value = match.group(0).strip()
        if filter_fn is not None and not filter_fn(value):
            spans.append(match.span())
            continue
        normalised = normaliser(value) if normaliser else " ".join(value.split())
        if normalised:
            occurrences.append({"category": category, "text": normalised, "start": match.start(), "end": match.end()})
        spans.append(match.span())
    return _lint.mask_spans(text, spans)


def extract_occurrences(raw: str, level: int, domain: str, protected_terms=None) -> tuple[str, list[dict]]:
    """Return (plain text, filtered and extended locked occurrences)."""
    masked_raw = _mask_placeholders(raw)
    plain, base = _lint.extract_locked_occurrences(masked_raw)
    allowed = _allowed_categories(level, domain)
    occurrences: list[dict] = []
    base_quote_occurrences: list[dict] = []
    # Quotes, URLs, and code are masked before extra scans so DOI, paths, and legal
    # terms are not double-counted. DOI spans are also masked for numeric locks
    # because the DOI itself is already locked as one token.
    masked_spans = []
    for item in base:
        if item["category"] in {"quote", "url", "code"} and item["start"] >= 0 and item["end"] > item["start"]:
            masked_spans.append((item["start"], item["end"]))
    masked = _lint.mask_spans(plain, masked_spans)
    doi_spans = [match.span() for match in DOI_RE.finditer(masked)] if "doi" in allowed else []
    for item in base:
        category = item["category"]
        start, end = item["start"], item["end"]
        if category in {"number", "date", "unit", "statistic", "reporting_period"} and start >= 0:
            if any(not (end <= doi_start or start >= doi_end) for doi_start, doi_end in doi_spans):
                continue
        if category == "quote" and start >= 0 and end > start:
            inner = _normalise_quote_text(item.get("text", ""))
            base_quote_occurrences.append({**item, "text": inner})
            if "quote" in allowed:
                occurrences.append({**item, "category": "quote", "text": inner})
            continue
        if category not in allowed:
            continue
        occurrences.append(dict(item))

    literal_work = masked
    if "doi" in allowed:
        literal_work = _add_occurrences(
            literal_work, DOI_RE, "doi", occurrences,
            normaliser=lambda s: s.rstrip(".,;:"),
        )
    if "cli_flag" in allowed:
        literal_work = _add_occurrences(literal_work, CLI_FLAG_RE, "cli_flag", occurrences)
    if "file_path" in allowed:
        literal_work = _add_occurrences(
            literal_work, FILE_PATH_RE, "file_path", occurrences,
            filter_fn=_is_probable_path,
        )
    if "cross_reference" in allowed:
        literal_work = _add_occurrences(
            literal_work, CROSS_REFERENCE_RE, "cross_reference", occurrences,
            normaliser=lambda s: " ".join(s.split()),
        )

    if "number" in allowed or "date" in allowed or "unit" in allowed or "statistic" in allowed:
        stats_work = masked
        if "reporting_period" in allowed:
            stats_work = _add_occurrences(stats_work, REPORTING_PERIOD_RE, "reporting_period", occurrences)
        if "statistic" in allowed:
            for pattern in (SAMPLE_SIZE_RE, P_VALUE_RE, CI_RE, EFFECT_SIZE_RE):
                stats_work = _add_occurrences(stats_work, pattern, "statistic", occurrences)

    if level >= 3 and domain == "legal":
        legal_work = masked
        legal_work = _add_occurrences(
            legal_work, LEGAL_RE, "legal_term", occurrences,
            normaliser=lambda s: " ".join(s.lower().split()),
        )
        legal_work = _add_unquoted_defined_terms(legal_work, occurrences)
        for item in base_quote_occurrences:
            inner = _normalise_quote_text(item["text"]).strip()
            if inner and DEFINED_TERM_RE.fullmatch(inner):
                occurrences.append(
                    {
                        "category": "defined_term",
                        "text": inner,
                        "start": item["start"],
                        "end": item["end"],
                    }
                )
    if level >= 3 and domain == "finance":
        finance_work = masked
        finance_work = _add_occurrences(
            finance_work, FINANCE_BASIS_RE, "finance_basis", occurrences,
            normaliser=lambda s: " ".join(s.lower().split()),
        )
        _add_occurrences(
            finance_work, FINANCE_FORECAST_RE, "finance_qualifier", occurrences,
            normaliser=lambda s: " ".join(s.lower().split()),
        )

    if protected_terms:
        term_spans = []
        for term in protected_terms:
            term = str(term).strip()
            if not term:
                continue
            pattern = re.compile(
                r"(?<![A-Za-z0-9_])" + re.escape(term).replace(r"\ ", r"\s+") + r"(?![A-Za-z0-9_])",
                re.IGNORECASE,
            )
            for match in pattern.finditer(masked):
                occurrences.append({
                    "category": "plugin_defined_term",
                    "text": term,
                    "start": match.start(),
                    "end": match.end(),
                })
                term_spans.append(match.span())
        if term_spans:
            masked = _lint.mask_spans(masked, term_spans)

    for item in occurrences:
        start_offset = item.get("start", -1)
        if start_offset < 0 and item["category"] == "code" and item["text"]:
            start_offset = raw.find(item["text"])
        item["line"], item["snippet"] = _line_snippet(raw, start_offset)
        if not item["snippet"] and item["category"] == "code":
            item["snippet"] = item["text"].splitlines()[0][:160] if item["text"] else ""
    return plain, occurrences


def _pop_occurrence(pool: dict[tuple[str, str], list[dict]], category: str, text: str) -> dict:
    items = pool.get((category, text))
    if items:
        return items.pop(0)
    return {"category": category, "text": text, "line": None, "snippet": ""}


def _pool(occurrences: list[dict]) -> dict[tuple[str, str], list[dict]]:
    pool: dict[tuple[str, str], list[dict]] = {}
    for item in occurrences:
        pool.setdefault((item["category"], item["text"]), []).append(item)
    return pool


def compare_meaning(
    before_raw: str,
    after_raw: str,
    *,
    level: int = 2,
    domain: str = "general",
    before_name: str = "before",
    after_name: str = "after",
    protected_terms=None,
) -> dict:
    """Compare two texts and return deterministic lock violations with locations."""
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    if domain not in DOMAINS:
        raise ValueError(f"domain must be one of {DOMAINS}")
    before_plain, before_occ = extract_occurrences(before_raw, level, domain, protected_terms=protected_terms)
    after_plain, after_occ = extract_occurrences(after_raw, level, domain, protected_terms=protected_terms)

    categories = sorted({item["category"] for item in before_occ + after_occ})
    added: list[dict] = []
    removed: list[dict] = []
    unchanged = 0
    after_pool = _pool(after_occ)
    before_pool = _pool(before_occ)
    for category in categories:
        before_counts = {}
        for item in before_occ:
            if item["category"] == category:
                before_counts[item["text"]] = before_counts.get(item["text"], 0) + 1
        after_counts = {}
        for item in after_occ:
            if item["category"] == category:
                after_counts[item["text"]] = after_counts.get(item["text"], 0) + 1
        for token in sorted(set(before_counts) | set(after_counts)):
            delta = after_counts.get(token, 0) - before_counts.get(token, 0)
            if delta > 0:
                for _ in range(delta):
                    found = _pop_occurrence(after_pool, category, token)
                    added.append(
                        {
                            "category": category,
                            "text": token,
                            "line": found.get("line"),
                            "snippet": found.get("snippet", ""),
                        }
                    )
            elif delta < 0:
                for _ in range(-delta):
                    found = _pop_occurrence(before_pool, category, token)
                    removed.append(
                        {
                            "category": category,
                            "text": token,
                            "line": found.get("line"),
                            "snippet": found.get("snippet", ""),
                        }
                    )
            else:
                unchanged += before_counts.get(token, 0)

    context_changes = []
    for item in _lint.compare_contexts(before_plain, before_occ, after_plain, after_occ):
        after_match = next(
            (
                occ for occ in after_occ
                if occ["category"] == item["category"] and occ["text"] == item["text"]
            ),
            None,
        )
        before_match = next(
            (
                occ for occ in before_occ
                if occ["category"] == item["category"] and occ["text"] == item["text"]
            ),
            None,
        )
        context_changes.append(
            {
                **item,
                "line": after_match.get("line") if after_match else None,
                "snippet": after_match.get("snippet", "") if after_match else "",
                "before_line": before_match.get("line") if before_match else None,
            }
        )

    violations = len(added) + len(removed) + len(context_changes)
    return {
        "before": before_name,
        "after": after_name,
        "level": level,
        "domain": domain,
        "added": added,
        "removed": removed,
        "unchanged": unchanged,
        "context_changes": context_changes,
        "violations": violations,
        "passed": violations == 0,
    }


def render_text(result: dict) -> str:
    out = [
        f"=== humanise meaning diff: {result['before']} -> {result['after']} ===",
        f"Level: {result['level']} | Domain: {result['domain']} | Lock violations: {result['violations']}",
    ]
    if result["added"]:
        out.append("Added:")
        for item in result["added"]:
            loc = f"line {item['line']}: " if item.get("line") else ""
            snippet = f" | {item['snippet']}" if item.get("snippet") else ""
            out.append(f"  {loc}{item['category']}: {item['text']}{snippet}")
    if result["removed"]:
        out.append("Removed:")
        for item in result["removed"]:
            loc = f"line {item['line']}: " if item.get("line") else ""
            snippet = f" | {item['snippet']}" if item.get("snippet") else ""
            out.append(f"  {loc}{item['category']}: {item['text']}{snippet}")
    if result["context_changes"]:
        out.append(f"Context changes ({len(result['context_changes'])}):")
        for item in result["context_changes"]:
            loc = f"line {item['line']}: " if item.get("line") else ""
            before_ctx = " ".join(item["before_context"]["left"] + ["|"] + item["before_context"]["right"])
            after_ctx = " ".join(item["after_context"]["left"] + ["|"] + item["after_context"]["right"])
            out.append(
                f"  {loc}{item['category']}: {item['text'][:80]} "
                f"(before: {before_ctx}; after: {after_ctx})"
            )
            out.append(f"    {item['reason']}; review before accepting the edit.")
    if not result["violations"]:
        out.append("No lock violations.")
    out.append("Deterministic heuristic check, not a proof of meaning.")
    return "\n".join(out)


def to_sarif(result: dict) -> dict:
    rules = {}
    results = []

    def add_result(rule_id: str, message: str, uri: str, line: int | None, snippet: str) -> None:
        rules.setdefault(
            rule_id,
            {
                "id": rule_id,
                "name": rule_id.rsplit(".", 1)[-1].replace("_", " ").title(),
                "shortDescription": {"text": f"Humanise meaning lock: {rule_id.rsplit('.', 1)[-1]}"},
            },
        )
        entry: dict = {
            "ruleId": rule_id,
            "level": "error",
            "message": {"text": message},
            "locations": [],
        }
        if uri:
            physical = {"artifactLocation": {"uri": uri.replace("\\", "/")}}
            if line:
                physical["region"] = {"startLine": line}
            entry["locations"].append({"physicalLocation": physical})
        if snippet:
            entry["properties"] = {"snippet": snippet}
        results.append(entry)

    for change, uri in (("added", result["after"]), ("removed", result["before"])):
        for item in result[change]:
            add_result(
                f"humanise.meaning_lock.{change}.{item['category']}",
                f"Locked token {change}: {item['category']} {item['text']!r}",
                uri,
                item.get("line"),
                item.get("snippet", ""),
            )
    for item in result["context_changes"]:
        add_result(
            f"humanise.meaning_lock.context.{item['category']}",
            f"Locked token changed context: {item['category']} {item['text']!r}. {item['reason']}",
            result["after"],
            item.get("line"),
            item.get("snippet", ""),
        )
    return {
        "$schema": "https://docs.oasis-open.org/sarif/sarif/v2.1.0/cs01/schemas/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Humanise Meaning Lock",
                        "version": "0.1.6",
                        "informationUri": "https://github.com/withkeshav/humanise",
                        "rules": [rules[key] for key in sorted(rules)],
                    }
                },
                "results": results,
            }
        ],
    }


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1252", errors="replace")


def main(argv: list[str] | None = None, host=None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic Humanise meaning-lock verifier.")
    parser.add_argument("--before", required=True, metavar="BEFORE", help="Original text file")
    parser.add_argument("--after", required=True, metavar="AFTER", help="Edited text file")
    parser.add_argument("--level", type=int, choices=LEVELS, default=2, help="Meaning-lock level (0 to 3)")
    parser.add_argument("--domain", choices=DOMAINS, default="general", help="Writing domain")
    parser.add_argument("--format", choices=FORMATS, default="text", help="Output format")
    args = parser.parse_args(argv)

    before_path = Path(args.before)
    after_path = Path(args.after)
    if not before_path.is_file():
        print(f"meaning_diff.py: file not found: {args.before}", file=sys.stderr)
        return 2
    if not after_path.is_file():
        print(f"meaning_diff.py: file not found: {args.after}", file=sys.stderr)
        return 2
    protected = host.protected_terms() if host is not None and hasattr(host, "protected_terms") else None
    result = compare_meaning(
        _read_text(before_path),
        _read_text(after_path),
        level=args.level,
        domain=args.domain,
        before_name=args.before,
        after_name=args.after,
        protected_terms=protected,
    )
    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(result), indent=2, ensure_ascii=False))
    else:
        print(render_text(result))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
