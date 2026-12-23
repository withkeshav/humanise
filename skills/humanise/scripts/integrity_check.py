#!/usr/bin/env python3
"""Deterministic Category G patchwriting and citation auditor for Humanise.

Usage:
    python integrity_check.py --draft DRAFT [--source SOURCE ...] [--verify-dois] [--format text|json|sarif]

Checks:
- copied runs of 6+ consecutive ordinary words and 3+ distinctive non-stopword
  n-grams outside direct quotations and Markdown blockquotes;
- APA and IEEE in-text citations against the References or Bibliography block;
- unresolved placeholders;
- citation formatting mechanics: literal References heading, straight double
  quotes, and 40+ word quotes set as blockquotes;
- optional DOI verification that stays offline in the public scripts; no DOI
  or draft prose leaves the machine.

This is a deterministic review aid, not a proof of authorship or a detector.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

FORMATS = ("text", "json", "sarif")
LEVELS = (0, 1, 2, 3)
DOMAINS = ("general", "academic", "legal", "finance", "technical")
USER_AGENT = "Humanise/0.1.7 (+https://github.com/withkeshav/humanise)"
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", re.IGNORECASE)
YEAR_RE = re.compile(r"\b((?:19|20)\d{2}[a-z]?)\b", re.IGNORECASE)
TOKEN_RE = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", re.UNICODE)
WORD_COUNT_RE = re.compile(r"\b[\w'’-]+\b", re.UNICODE)
REF_HEADING_RE = re.compile(r"^\s*(?:#{1,6}\s*)?(References|Bibliography|Works Cited)\s*:?\s*$", re.IGNORECASE)
EXACT_REF_HEADING_RE = re.compile(r"^\s*(?:#{1,6}\s*)?References\s*:?\s*$")
IEEE_ENTRY_RE = re.compile(r"^\s*\[(\d+)\]\s+(.*)$")
PAREN_RE = re.compile(r"\(([^()\n]{1,500})\)")
APA_NARRATIVE_RE = re.compile(
    r"\b([A-Z][A-Za-z'’-]+(?:\s+et\s+al\.|(?:\s*,\s*[A-Z][A-Za-z'’-]+)*\s*,?\s*(?:and|&)\s+[A-Z][A-Za-z'’-]+)?)\s*"
    r"\(((?:19|20)\d{2}[a-z]?)(?:,\s*p\.\s*\d+)?\)"
)
APA_SECONDARY_NARRATIVE_RE = re.compile(
    r"\b([A-Z][A-Za-z'’-]+(?:\s+et\s+al\.|(?:\s*,\s*[A-Z][A-Za-z'’-]+)*\s*,?\s*(?:and|&)\s+[A-Z][A-Za-z'’-]+)?)\s*"
    r"\(((?:19|20)\d{2}[a-z]?)(?:,\s*p\.\s*\d+)?\s*,\s*(?:as\s+)?cited\s+in\s+([^()\n]+?)\)",
    re.IGNORECASE,
)
SECONDARY_CITATION_RE = re.compile(
    r"^(?P<original>.+?),\s*(?:as\s+)?cited\s+in\s+(?P<secondary>.+)$",
    re.IGNORECASE,
)
IEEE_CITE_RE = re.compile(r"\[(\d+(?:\s*[-,]\s*\d+)*)\]")
PLACEHOLDER_RE = re.compile(
    r"\[(CITATION NEEDED|UNVERIFIED|LEGAL REVIEW NEEDED|FINANCE REVIEW NEEDED|NAME TO CONFIRM)\s*:[^\]]*\]",
    re.IGNORECASE,
)
CURLY_QUOTES_RE = re.compile(r"[“”]")
LONG_QUOTE_RE = re.compile(r'"([^"]{1,12000})"', re.DOTALL)
FENCE_LINE_RE = re.compile(r"^\s*(```|~~~)")

STOPWORDS = set(
    "a about above after again against all also am an and any are as at be because been before being below "
    "between both but by can cannot could did do does doing down during each few for from further had has "
    "have having he her here hers herself him himself his how i if in into is it its itself just me more most "
    "my myself no nor not now of off on once only or other our ours ourselves out over own same shall she should "
    "so some such than that the their theirs them themselves then there these they this those through to too "
    "under until up very was we were what when where which while who whom why will with would you your yours "
    "yourself yourselves".split()
)


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1252", errors="replace")


def _line_at(text: str, offset: int) -> int:
    return text.count("\n", 0, max(offset, 0)) + 1


def _sarif_uri(source: str) -> str:
    if not source or source == "<text>":
        return ""
    path = Path(source)
    try:
        if path.is_absolute():
            relative = os.path.relpath(str(path), str(Path.cwd()))
            if relative != "." and not relative.startswith(".."):
                path = Path(relative)
            else:
                path = Path(path.name)
    except (OSError, ValueError):
        path = Path(path.name)
    encoded = []
    for ch in path.as_posix():
        if ch.isalnum() or ch in "/._-~":
            encoded.append(ch)
        else:
            encoded.extend("%%%02X" % byte for byte in ch.encode("utf-8"))
    return "".join(encoded)


def _snippet_at(text: str, offset: int) -> str:
    line = _line_at(text, offset)
    lines = text.splitlines()
    if 1 <= line <= len(lines):
        return lines[line - 1].strip()[:200]
    return ""


def _mask_char_range(chars: list[str], start: int, end: int) -> None:
    for idx in range(max(0, start), min(len(chars), end)):
        if chars[idx] != "\n":
            chars[idx] = " "


def _mask_for_patchwriting(text: str) -> str:
    chars = list(text)
    offsets = []
    pos = 0
    in_fence = False
    for line in text.splitlines(keepends=True):
        offsets.append((pos, line))
        pos += len(line)
    for start, line in offsets:
        stripped = line.lstrip()
        if FENCE_LINE_RE.match(line):
            in_fence = not in_fence
            _mask_char_range(chars, start, start + len(line))
            continue
        if in_fence or stripped.startswith(">"):
            _mask_char_range(chars, start, start + len(line))
    for match in re.finditer(r'"[^"\n]*"|“[^”\n]*”', text):
        _mask_char_range(chars, match.start(), match.end())
    return "".join(chars)


def _tokens(text: str) -> list[dict]:
    return [
        {"word": match.group(0), "lower": match.group(0).lower(), "start": match.start(), "end": match.end()}
        for match in TOKEN_RE.finditer(text)
    ]


NUMERIC_UNIT_HEADER_WORDS = {
    "inr", "usd", "eur", "gbp", "jpy", "aud", "cad", "chf", "cny",
    "crore", "crores", "lakh", "lakhs", "million", "billion", "trillion", "thousand",
    "bn", "mn", "percent", "pct", "percentage", "point", "points", "basis", "bps",
    "mg", "kg", "km", "cm", "mm", "ml", "hz", "khz", "mhz", "ghz", "kw", "mw",
    "gb", "mb", "kb", "tb", "revenue", "revenues", "income", "margin", "margins",
    "profit", "profits", "sales", "ebitda", "ebit", "gaap", "non", "adjusted",
    "unaudited", "projected", "estimated", "guidance", "forecast", "q1", "q2", "q3",
    "q4", "fy", "h1", "h2", "table", "figure", "appendix", "note", "notes", "source",
    "total", "gross", "net", "operating", "loss", "losses", "earnings", "quarter",
    "quarters", "year", "years", "half", "full", "fiscal", "annual", "quarterly",
    "monthly", "daily", "average", "per", "share", "shares", "the", "of", "and", "to",
    "in", "for", "on", "at", "by", "from", "a", "an", "m", "g", "l", "s", "h", "k",
}
def _is_numeric_unit_header_fragment(text: str) -> bool:
    words = [match.group(0).lower() for match in TOKEN_RE.finditer(text)]
    return not words or all(word in NUMERIC_UNIT_HEADER_WORDS for word in words)


def _normalise_author(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _surnames_from_author_text(author_text: str) -> list[str]:
    text = author_text.strip().strip(",.")
    text = re.sub(r"\bet\s+al\.?", "", text, flags=re.IGNORECASE)
    chunks = re.split(r"\s*&\s*|\s+and\s+|;\s*", text, flags=re.IGNORECASE)
    surnames: list[str] = []
    for chunk in chunks:
        chunk = chunk.strip().strip(",.")
        if not chunk:
            continue
        if "," in chunk:
            candidate = chunk.split(",", 1)[0]
        else:
            words = TOKEN_RE.findall(chunk)
            candidate = words[-1] if words else ""
        normalised = _normalise_author(candidate)
        if normalised and normalised not in surnames:
            surnames.append(normalised)
    return surnames


def check_patchwriting(
    draft: str,
    sources: list[dict[str, str]] | dict[str, str],
    *,
    level: int | None = None,
    domain: str = "general",
) -> list[dict]:
    """Return copied-run and distinctive n-gram findings outside quotes and blockquotes."""
    if level is not None and level not in LEVELS:
        raise ValueError("level must be one of 0, 1, 2, 3")
    if domain not in DOMAINS:
        raise ValueError("domain must be general, academic, legal, finance, or technical")
    if isinstance(sources, dict):
        source_items = list(sources.items())
    else:
        source_items = [(item.get("name", f"source-{idx + 1}"), item.get("text", "")) for idx, item in enumerate(sources)]
    # Keep locked tokens visible to the patchwriting check: clause-wide masking
    # could hide ordinary verbatim copying that merely sat beside a legal term.
    masked_draft = _mask_for_patchwriting(draft)
    draft_tokens = _tokens(masked_draft)
    findings: list[dict] = []

    for source_name, source_text in source_items:
        masked_source = _mask_for_patchwriting(source_text)
        source_tokens = _tokens(masked_source)
        if len(draft_tokens) < 3 or len(source_tokens) < 3:
            continue

        covered_spans: list[tuple[int, int]] = []

        # 6+ consecutive ordinary words.
        source_index: dict[tuple[str, ...], list[int]] = {}
        for start in range(0, max(0, len(source_tokens) - 5)):
            key = tuple(token["lower"] for token in source_tokens[start : start + 6])
            if sum(1 for word in key if word not in STOPWORDS) >= 2:
                source_index.setdefault(key, []).append(start)
        index = 0
        copied_spans: list[tuple[int, int]] = []
        while index <= len(draft_tokens) - 6:
            key = tuple(token["lower"] for token in draft_tokens[index : index + 6])
            positions = source_index.get(key)
            if positions:
                best_len = 6
                for source_start in positions:
                    length = 6
                    while (
                        index + length < len(draft_tokens)
                        and source_start + length < len(source_tokens)
                        and draft_tokens[index + length]["lower"] == source_tokens[source_start + length]["lower"]
                    ):
                        length += 1
                    if length > best_len:
                        best_len = length
                char_start = draft_tokens[index]["start"]
                char_end = draft_tokens[index + best_len - 1]["end"]
                copied_spans.append((char_start, char_end))
                covered_spans.append((char_start, char_end))
                matched_text = " ".join(token["word"] for token in draft_tokens[index : index + best_len])
                if not _is_numeric_unit_header_fragment(matched_text):
                    findings.append(
                        {
                            "category": "G",
                            "type": "patchwriting",
                            "kind": "copied_run",
                            "source": source_name,
                            "words": best_len,
                            "text": matched_text,
                            "line": _line_at(draft, char_start),
                            "snippet": _snippet_at(draft, char_start),
                            "message": f"Copied run of {best_len} words matches {source_name}.",
                        }
                    )
                index += best_len
                continue
            index += 1

        # 3+ distinctive non-stopword n-grams.
        draft_nonstop = [token for token in draft_tokens if token["lower"] not in STOPWORDS]
        source_nonstop = [token for token in source_tokens if token["lower"] not in STOPWORDS]
        source_ngrams: dict[tuple[str, ...], list[int]] = {}
        for start in range(0, max(0, len(source_nonstop) - 2)):
            key = tuple(token["lower"] for token in source_nonstop[start : start + 3])
            source_ngrams.setdefault(key, []).append(start)
        index = 0
        while index <= len(draft_nonstop) - 3:
            key = tuple(token["lower"] for token in draft_nonstop[index : index + 3])
            positions = source_ngrams.get(key)
            if positions:
                best_len = 3
                for source_start in positions:
                    length = 3
                    while (
                        index + length < len(draft_nonstop)
                        and source_start + length < len(source_nonstop)
                        and draft_nonstop[index + length]["lower"] == source_nonstop[source_start + length]["lower"]
                    ):
                        length += 1
                    if length > best_len:
                        best_len = length
                char_start = draft_nonstop[index]["start"]
                char_end = draft_nonstop[index + best_len - 1]["end"]
                overlaps_run = any(char_start < end and start < char_end for start, end in copied_spans)
                if not overlaps_run and not any(char_start < end and start < char_end for start, end in covered_spans):
                    matched_text = " ".join(token["word"] for token in draft_nonstop[index : index + best_len])
                    if not _is_numeric_unit_header_fragment(matched_text):
                        findings.append(
                            {
                                "category": "G",
                                "type": "patchwriting",
                                "kind": "distinctive_ngram",
                                "source": source_name,
                                "words": best_len,
                                "text": matched_text,
                                "line": _line_at(draft, char_start),
                                "snippet": _snippet_at(draft, char_start),
                                "message": f"Distinctive {best_len}-word n-gram matches {source_name}.",
                            }
                        )
                    covered_spans.append((char_start, char_end))
                    index += best_len
                    continue
            index += 1

    findings.sort(key=lambda item: (item["line"], item["text"].lower(), item["source"], item["kind"]))
    return findings


def _parse_reference_entry(raw: str, line: int, ieee: int | None = None) -> dict:
    text = re.sub(r"^\s*\[\d+\]\s*", "", raw).strip()
    year_match = re.search(r"\(\s*((?:19|20)\d{2}[a-z]?)\s*\)", text, re.IGNORECASE) or YEAR_RE.search(text)
    year = year_match.group(1).lower() if year_match else None
    author_text = text[:year_match.start()] if year_match else text
    authors = _surnames_from_author_text(author_text)
    doi_match = DOI_RE.search(text)
    doi = doi_match.group(0).rstrip(".,;:") if doi_match else None
    first_author = authors[0] if authors else None
    first_author_last = first_author.split()[-1] if first_author else None
    return {
        "ieee": ieee,
        "authors": authors,
        "first_author": first_author,
        "first_author_last": first_author_last,
        "year": year,
        "doi": doi,
        "raw": raw,
        "line": line,
    }


def _reference_block(text: str) -> tuple[dict, list[dict]]:
    lines = text.splitlines()
    heading_idx = None
    heading_name = None
    for idx, line in enumerate(lines):
        match = REF_HEADING_RE.match(line)
        if match:
            heading_idx = idx
            heading_name = match.group(1)
            break
    if heading_idx is None:
        return {"found": False, "heading": None, "line": None, "literal_references": False}, []
    heading_raw = lines[heading_idx].strip()
    literal = bool(EXACT_REF_HEADING_RE.match(lines[heading_idx]))
    heading = {"found": True, "heading": heading_name, "line": heading_idx + 1, "literal_references": literal}
    block = lines[heading_idx + 1 :]
    entries: list[dict] = []
    if any(IEEE_ENTRY_RE.match(line) for line in block):
        current: list[str] | None = None
        current_line = 0
        current_number: int | None = None
        for idx, line in enumerate(block, start=heading_idx + 2):
            match = IEEE_ENTRY_RE.match(line)
            if match:
                if current is not None:
                    entries.append(_parse_reference_entry(" ".join(current).strip(), current_line, current_number))
                current_number = int(match.group(1))
                current = [line.strip()]
                current_line = idx
            elif line.strip() and current is not None:
                current.append(line.strip())
        if current is not None:
            entries.append(_parse_reference_entry(" ".join(current).strip(), current_line, current_number))
    else:
        current: list[str] = []
        current_line = 0
        for idx, line in enumerate(block, start=heading_idx + 2):
            year_style = bool(re.search(r"\((?:19|20)\d{2}[a-z]?\)", line))
            if line.strip():
                if current and year_style and YEAR_RE.search(line):
                    entries.append(_parse_reference_entry(" ".join(current).strip(), current_line))
                    current = []
                if not current:
                    current_line = idx
                current.append(line.strip())
            elif current:
                entries.append(_parse_reference_entry(" ".join(current).strip(), current_line))
                current = []
        if current:
            entries.append(_parse_reference_entry(" ".join(current).strip(), current_line))
    return heading, entries


def _expand_ieee(raw: str) -> list[int]:
    numbers: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if "-" in part:
            bounds = [piece.strip() for piece in part.split("-", 1)]
            if len(bounds) == 2 and bounds[0].isdigit() and bounds[1].isdigit():
                start, end = int(bounds[0]), int(bounds[1])
                if 0 < start <= end and end - start <= 200:
                    numbers.extend(range(start, end + 1))
        elif part.isdigit():
            numbers.append(int(part))
    return numbers


def _first_author_label(part: str) -> str:
    cleaned = part.strip().strip(",.;")
    cleaned = re.sub(r"^(?:e\.g\.|i\.e\.|see|cf\.)\s*,?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bet\s+al\.?", "", cleaned, flags=re.IGNORECASE)
    first = re.split(r"\s*&\s*|\s+and\s+|,", cleaned, maxsplit=1, flags=re.IGNORECASE)[0]
    return first.strip().strip(",.;")


def _apa_citation_from_part(part: str, raw: str, text: str, offset: int) -> dict | None:
    year_match = YEAR_RE.search(part)
    if not year_match:
        return None
    author_part = part[: year_match.start()].strip().strip(",")
    if not author_part:
        return None
    author = _first_author_label(author_part)
    if not author:
        return None
    return {
        "kind": "apa",
        "raw": raw,
        "author": _normalise_author(author),
        "authors": [_normalise_author(author)],
        "year": year_match.group(1).lower(),
        "line": _line_at(text, offset),
        "snippet": _snippet_at(text, offset),
    }


def _parse_in_text_citations(text: str, body_end: int) -> list[dict]:
    body = text[:body_end] if body_end >= 0 else text
    citations: list[dict] = []
    for match in PAREN_RE.finditer(body):
        content = match.group(1)
        for part in content.split(";"):
            if not YEAR_RE.search(part):
                continue
            secondary = SECONDARY_CITATION_RE.match(part.strip())
            if secondary:
                original = secondary.group("original").strip()
                if _apa_citation_from_part(original, "", text, 0) is None:
                    continue
                citation = _apa_citation_from_part(
                    secondary.group("secondary"),
                    f"({part.strip()})",
                    text,
                    match.start(),
                )
                if citation:
                    citation["secondary"] = True
                    citation["original"] = original
                    citations.append(citation)
                continue
            citation = _apa_citation_from_part(part, f"({part.strip()})", text, match.start())
            if citation:
                citations.append(citation)
    for match in APA_SECONDARY_NARRATIVE_RE.finditer(body):
        citation = _apa_citation_from_part(match.group(3), match.group(0), text, match.start())
        if citation:
            citation["secondary"] = True
            citation["original"] = f"{match.group(1).strip()} ({match.group(2)})"
            citations.append(citation)
    for match in APA_NARRATIVE_RE.finditer(body):
        if APA_SECONDARY_NARRATIVE_RE.match(match.group(0)):
            continue
        citation = _apa_citation_from_part(
            f"{match.group(1)}, {match.group(2)}",
            match.group(0),
            text,
            match.start(),
        )
        if citation:
            citations.append(citation)
    for match in IEEE_CITE_RE.finditer(body):
        for number in _expand_ieee(match.group(1)):
            citations.append(
                {
                    "kind": "ieee",
                    "raw": match.group(0),
                    "number": number,
                    "line": _line_at(text, match.start()),
                    "snippet": _snippet_at(text, match.start()),
                }
            )
    return citations


def _reference_matches_citation(ref: dict, citation: dict) -> bool:
    if ref.get("year") != citation.get("year"):
        return False
    author = citation.get("author", "")
    if not author:
        return False
    if author == ref.get("first_author") or author == ref.get("first_author_last"):
        return True
    author_tokens = set(author.split())
    last = ref.get("first_author_last")
    return bool(last and last in author_tokens)


def audit_citations(text: str) -> dict:
    heading, references = _reference_block(text)
    body_end = -1
    line_offset = 0
    for idx, line in enumerate(text.splitlines(keepends=True), start=1):
        if REF_HEADING_RE.match(line.rstrip("\r\n")):
            body_end = line_offset
            break
        line_offset += len(line)
    in_text = _parse_in_text_citations(text, body_end)
    missing: list[dict] = []
    uncited: list[dict] = []
    used_reference_indices: set[int] = set()
    for citation in in_text:
        matched = False
        for idx, ref in enumerate(references):
            if citation["kind"] == "ieee":
                if ref.get("ieee") == citation.get("number"):
                    matched = True
                    used_reference_indices.add(idx)
            elif _reference_matches_citation(ref, citation):
                matched = True
                used_reference_indices.add(idx)
        if not matched:
            missing.append({"citation": citation, "line": citation["line"], "snippet": citation["snippet"]})
    for idx, ref in enumerate(references):
        if idx not in used_reference_indices:
            uncited.append({"reference": ref["raw"], "line": ref["line"]})
    return {
        "references_heading": heading,
        "references": references,
        "in_text": in_text,
        "missing_references": missing,
        "uncited_references": uncited,
    }


def find_placeholders(text: str) -> list[dict]:
    found = []
    for match in PLACEHOLDER_RE.finditer(text):
        found.append(
            {
                "type": "placeholder",
                "label": re.sub(r"\s+", " ", match.group(1).upper()),
                "text": match.group(0),
                "line": _line_at(text, match.start()),
                "snippet": _snippet_at(text, match.start()),
            }
        )
    return found


def audit_formatting(text: str) -> list[dict]:
    findings: list[dict] = []
    heading, _ = _reference_block(text)
    if not heading.get("literal_references"):
        line = heading.get("line")
        findings.append(
            {
                "type": "formatting",
                "check": "references_heading",
                "line": line,
                "snippet": _snippet_at(text, 0) if line is None else text.splitlines()[line - 1].strip()[:200],
                "message": "Use a literal References heading.",
            }
        )
    for match in CURLY_QUOTES_RE.finditer(text):
        findings.append(
            {
                "type": "formatting",
                "check": "straight_double_quotes",
                "line": _line_at(text, match.start()),
                "snippet": _snippet_at(text, match.start()),
                "message": "Use straight double quotes instead of curly quotes.",
            }
        )
    for match in LONG_QUOTE_RE.finditer(text):
        inner = match.group(1)
        word_count = len(WORD_COUNT_RE.findall(inner))
        if word_count < 40:
            continue
        line_start = text.rfind("\n", 0, match.start()) + 1
        prefix = text[line_start : match.start()].lstrip()
        if prefix.startswith(">"):
            continue
        findings.append(
            {
                "type": "formatting",
                "check": "long_quote_blockquote",
                "line": _line_at(text, match.start()),
                "snippet": _snippet_at(text, match.start()),
                "words": word_count,
                "message": "Set quotes of 40 or more words as blockquotes.",
            }
        )
    return findings


def verify_doi(
    doi: str,
    expected_author: str | None = None,
    expected_year: str | None = None,
    *,
    timeout: float = 10.0,
    opener=None,
) -> dict:
    """Offline placeholder for DOI verification. Public scripts make no network calls."""
    return {
        "doi": doi,
        "exists": False,
        "matched_author": None,
        "matched_year": None,
        "expected_author": expected_author,
        "expected_year": expected_year,
        "error": "live DOI verification is disabled in offline public scripts; check the DOI with a web search or the open-web pre-check workflow",
    }


def _doi_checks(text: str, references: list[dict], *, opener=None, timeout: float = 10.0) -> list[dict]:
    expected_by_doi: dict[str, dict] = {}
    for ref in references:
        if ref.get("doi"):
            key = ref["doi"].lower().rstrip(".,;:")
            expected_by_doi.setdefault(
                key,
                {"author": ref.get("first_author_last") or ref.get("first_author"), "year": ref.get("year")},
            )
    seen = set()
    checks: list[dict] = []
    for match in DOI_RE.finditer(text):
        doi = match.group(0).rstrip(".,;:")
        key = doi.lower()
        if key in seen:
            continue
        seen.add(key)
        expected = expected_by_doi.get(key, {})
        check = verify_doi(
            doi,
            expected.get("author"),
            expected.get("year"),
            timeout=timeout,
            opener=opener,
        )
        check["line"] = _line_at(text, match.start())
        checks.append(check)
    return checks


def audit_integrity(
    draft: str,
    sources: list[dict[str, str]] | dict[str, str] | None = None,
    *,
    verify_dois: bool = False,
    opener=None,
    timeout: float = 10.0,
    level: int | None = None,
    domain: str = "general",
) -> dict:
    if level is not None and level not in LEVELS:
        raise ValueError("level must be one of 0, 1, 2, 3")
    if domain not in DOMAINS:
        raise ValueError("domain must be general, academic, legal, finance, or technical")
    source_value = sources or {}
    patchwriting = check_patchwriting(draft, source_value, level=level, domain=domain)
    citations = audit_citations(draft)
    placeholders = find_placeholders(draft)
    formatting = audit_formatting(draft)
    doi_checks = _doi_checks(draft, citations["references"], opener=opener, timeout=timeout) if verify_dois else []

    findings: list[dict] = []
    findings.extend(patchwriting)
    for item in citations["missing_references"]:
        findings.append(
            {
                "type": "citation_missing_reference",
                "line": item["line"],
                "snippet": item["snippet"],
                "message": f"In-text citation has no matching reference: {item['citation']['raw']}",
                "citation": item["citation"],
            }
        )
    for item in citations["uncited_references"]:
        findings.append(
            {
                "type": "reference_never_cited",
                "line": item["line"],
                "snippet": item["reference"][:200],
                "message": "Reference entry is never cited in the text.",
                "reference": item["reference"],
            }
        )
    for item in placeholders:
        findings.append(
            {
                "type": "placeholder",
                "line": item["line"],
                "snippet": item["snippet"],
                "message": f"Unresolved placeholder: {item['text']}",
            }
        )
    for item in formatting:
        findings.append(
            {
                "type": "formatting",
                "check": item["check"],
                "line": item["line"],
                "snippet": item["snippet"],
                "message": item["message"],
            }
        )
    if isinstance(source_value, dict):
        source_names = sorted(source_value)
    else:
        source_names = [item.get("name", "") for item in source_value]
    return {
        "draft": "<text>",
        "sources": source_names,
        "level": level,
        "domain": domain,
        "patchwriting": patchwriting,
        "citation_audit": citations,
        "placeholders": placeholders,
        "formatting": formatting,
        "doi_checks": doi_checks,
        "findings": findings,
        "passed": not findings,
    }


def render_text(result: dict) -> str:
    out = [
        "=== humanise integrity check ===",
        f"Finding types: {len(result['findings'])}",
    ]
    if result["patchwriting"]:
        out.append("Patchwriting (Category G):")
        for item in result["patchwriting"]:
            out.append(
                f"  line {item['line']}: {item['kind']} ({item['words']} words) from {item['source']}: "
                f"{item['text'][:120]}"
            )
    missing = result["citation_audit"]["missing_references"]
    if missing:
        out.append("In-text citations missing from References:")
        for item in missing:
            out.append(f"  line {item['line']}: {item['citation']['raw']}")
    uncited = result["citation_audit"]["uncited_references"]
    if uncited:
        out.append("References never cited in-text:")
        for item in uncited:
            out.append(f"  line {item['line']}: {item['reference'][:120]}")
    if result["placeholders"]:
        out.append("Placeholders:")
        for item in result["placeholders"]:
            out.append(f"  line {item['line']}: {item['text']}")
    if result["formatting"]:
        out.append("Formatting mechanics:")
        for item in result["formatting"]:
            out.append(f"  line {item['line']}: {item['message']}")
    if result.get("doi_checks"):
        out.append("DOI checks:")
        for item in result["doi_checks"]:
            status = "exists" if item["exists"] else "error"
            out.append(
                f"  line {item['line']}: {item['doi']} ({status}); "
                f"author match: {item['matched_author']}; year match: {item['matched_year']}"
            )
            if item.get("error"):
                out.append(f"    {item['error']}")
    if result.get("corpus_overlap"):
        overlap = result["corpus_overlap"]
        out.append(
            f"Offline corpus overlap: {overlap.get('count', len(overlap.get('matches', [])))} match(es) "
            "against supplied corpus."
        )
        for match in overlap.get("matches", [])[:10]:
            texts = "; ".join(item.get("label", "") for item in match.get("sources", []))
            out.append(f"  line {match.get('line', 1)}, {match.get('words', 0)} words ({texts}): {match.get('snippet', '')[:120]}")
    if result.get("query_pack"):
        pack = result["query_pack"]
        out.append(f"Open-web query pack: {pack.get('count', 0)} phrase(s) for manual or agent search.")
        for item in pack.get("queries", [])[:8]:
            out.append(f"  {item.get('rank')}. {item.get('quoted_query')} (line {item.get('line')})")
    if result.get("web_findings"):
        web = result["web_findings"]
        out.append(f"Supplied web findings: {web.get('count', 0)} (unverified; review sources).")
        for item in web.get("findings", [])[:10]:
            out.append(f"  {item.get('classification')} category {item.get('category') or 'info'}: {item.get('query')} -> {item.get('url') or 'no URL'}")
    if not result["findings"]:
        out.append("No integrity findings.")
    out.append("Deterministic review aid, not a proof of authorship or a detector.")
    return "\n".join(out)


def to_sarif(result: dict, draft_name: str = "<text>") -> dict:
    rules = {}
    results = []
    for finding in result["findings"]:
        rule_id = f"humanise.integrity.{finding['type']}"
        if finding.get("check"):
            rule_id += f".{finding['check']}"
        rules.setdefault(
            rule_id,
            {"id": rule_id, "name": finding["type"].replace("_", " ").title(), "shortDescription": {"text": finding["message"]}},
        )
        entry = {
            "ruleId": rule_id,
            "level": "warning",
            "message": {"text": finding["message"]},
            "locations": [],
        }
        safe_uri = _sarif_uri(draft_name)
        if safe_uri:
            physical = {"artifactLocation": {"uri": safe_uri}}
            if finding.get("line"):
                physical["region"] = {"startLine": finding["line"]}
            entry["locations"].append({"physicalLocation": physical})
        if finding.get("snippet"):
            entry["properties"] = {"snippet": finding["snippet"]}
        results.append(entry)
    return {
        "$schema": "https://docs.oasis-open.org/sarif/sarif/v2.1.0/cs01/schemas/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Humanise Integrity Check",
                        "version": "0.1.7",
                        "informationUri": "https://github.com/withkeshav/humanise",
                        "rules": [rules[key] for key in sorted(rules)],
                    }
                },
                "results": results,
            }
        ],
    }


def _load_corpus_sources(paths: list[str]) -> dict[str, str]:
    sources: dict[str, str] = {}
    text_suffixes = {".md", ".markdown", ".txt", ".rst", ".tex", ".mdx"}
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file() and child.suffix.lower() in text_suffixes:
                    sources[str(child)] = _read_text(child)
        elif path.is_file():
            sources[str(path)] = _read_text(path)
        else:
            raise ValueError(f"corpus path not found: {raw}")
    return sources


def main(argv: list[str] | None = None, host=None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic Humanise patchwriting and citation auditor.")
    parser.add_argument("--draft", required=True, metavar="FILE", help="Draft file to audit")
    parser.add_argument("--source", action="append", default=[], metavar="FILE", help="Source file to compare; repeatable")
    parser.add_argument("--level", type=int, choices=LEVELS, default=None, help="Optional meaning-lock level for scoped patchwriting")
    parser.add_argument("--domain", choices=DOMAINS, default="general", help="Domain for meaning-lock scope (default: general)")
    parser.add_argument("--verify-dois", action="store_true", help="Deprecated; offline scripts report DOI checks as unavailable")
    parser.add_argument("--corpus", action="append", default=[], metavar="PATH", help="Local corpus file or directory for shingling pre-check; repeatable")
    parser.add_argument("--query-pack", action="store_true", help="Include an open-web pre-check query pack in the result")
    parser.add_argument("--web-findings", metavar="FILE", help="Ingest open-web findings JSON into Categories F/G/H")
    parser.add_argument("--format", choices=FORMATS, default="text", help="Output format")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of text")
    parser.add_argument("--fail-on-findings", action="store_true", help="Exit 1 when findings are present")
    args = parser.parse_args(argv)
    if args.json and args.format == "sarif":
        parser.error("use either --json or --format sarif, not both")
    draft_path = Path(args.draft)
    if not draft_path.is_file():
        print(f"integrity_check.py: file not found: {args.draft}", file=sys.stderr)
        return 2
    sources: dict[str, str] = {}
    for source_name in args.source:
        source_path = Path(source_name)
        if not source_path.is_file():
            print(f"integrity_check.py: file not found: {source_name}", file=sys.stderr)
            return 2
        sources[source_name] = _read_text(source_path)
    draft_text = _read_text(draft_path)
    result = audit_integrity(
        draft_text,
        sources,
        verify_dois=False,
        level=args.level,
        domain=args.domain,
    )
    result["draft"] = str(draft_path)
    if args.verify_dois:
        result["warnings"] = list(result.get("warnings", [])) + [
            "Live DOI verification is disabled in offline public scripts. Use web search or the open-web pre-check workflow."
        ]
    if args.corpus or args.query_pack or args.web_findings:
        try:
            import similarity  # noqa: PLC0415
        except ImportError:
            similarity = None
        if similarity is not None:
            if args.corpus:
                corpus_sources = _load_corpus_sources(args.corpus)
                overlap = similarity.check_overlap(draft_text, corpus_sources)
                result["corpus_overlap"] = overlap
                for match in overlap.get("matches", []):
                    result["findings"].append({
                        "category": "G",
                        "type": "corpus_overlap",
                        "kind": "shingling_match",
                        "source": "; ".join(item.get("label", "") for item in match.get("sources", [])),
                        "words": match.get("words", 0),
                        "text": match.get("text", ""),
                        "line": match.get("line", 1),
                        "snippet": match.get("snippet", ""),
                        "message": f"Offline corpus overlap of {match.get('words', 0)} words with supplied corpus.",
                    })
            if args.query_pack:
                result["query_pack"] = similarity.build_query_pack(draft_text)
            if args.web_findings:
                try:
                    raw_web = json.loads(Path(args.web_findings).read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    print(f"integrity_check.py: cannot read web findings: {exc}", file=sys.stderr)
                    return 2
                ingested = similarity.ingest_web_findings(
                    raw_web.get("findings", raw_web) if isinstance(raw_web, dict) else raw_web,
                    draft_name=str(draft_path),
                )
                result["web_findings"] = ingested
                for item in ingested.get("findings", []):
                    result["findings"].append({
                        "type": "web_finding",
                        "check": item.get("classification", "web"),
                        "category": item.get("category"),
                        "message": item.get("message", ""),
                        "line": item.get("line"),
                        "snippet": item.get("snippet", ""),
                        "url": item.get("url"),
                    })
            result["passed"] = not result["findings"]
    if host is not None and hasattr(host, "lint_findings"):
        for item in host.lint_findings(draft_text):
            result["findings"].append({
                "type": "plugin",
                "check": item.get("rule_id", "plugin"),
                "message": item.get("message", ""),
                "line": item.get("line"),
                "snippet": item.get("snippet", ""),
            })
        result["passed"] = not result["findings"]
    output_format = "json" if args.json else args.format
    if output_format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif output_format == "sarif":
        print(json.dumps(to_sarif(result, str(draft_path)), indent=2, ensure_ascii=False))
    else:
        print(render_text(result))
    return 1 if args.fail_on_findings and result["findings"] else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
