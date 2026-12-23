#!/usr/bin/env python3
"""Deterministic offline similarity pre-check, query pack, and web finding ingest.

Usage:
    python similarity.py match --draft FILE --source FILE ... [--format text|json]
    python similarity.py query-pack --draft FILE [--format text|json]
    python similarity.py ingest --findings FILE [--format text|json]

All three layers are offline. The script imports no network libraries, opens no
links, and runs no searches. It compares a draft with user-supplied sources,
builds quoted phrase queries for an agent or writer to run elsewhere, and
formats search findings that a user or agent supplies.

This is a deterministic review aid, not a plagiarism detector and not proof of
originality. A missing match means only that the supplied sources did not
contain the checked wording.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, deque
from pathlib import Path

sys.dont_write_bytecode = True

TOOL_MATCH = "humanise_similarity"
TOOL_QUERY = "humanise_query_pack"
TOOL_INGEST = "humanise_web_ingest"
SCHEMA_VERSION = 1

MAX_INPUT_BYTES = 2_000_000
MAX_TOTAL_SOURCE_BYTES = 20_000_000
MAX_SOURCES = 200
MAX_TOTAL_TOKENS = 1_000_000
CANDIDATE_BUDGET = 1_000_000
MAX_FINDINGS = 200
MIN_CONTENT_WORDS = 3
MIN_DISTINCT_CONTENT_WORDS = 2

# --------------------------------------------------------------------------
# Constants and regular expressions
# --------------------------------------------------------------------------

DASH_CHARS = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
APOSTROPHE_CHARS = "\u2018\u2019\u02bc\uff07"
_APOSTROPHE_TRANS = str.maketrans({ch: "'" for ch in APOSTROPHE_CHARS})
_DASH_TRANS = str.maketrans({ch: "-" for ch in DASH_CHARS})

# Words, hyphenated or apostrophe words, and numbers (years, decimals, commas,
# percentages) stay whole as tokens. Combining marks join their base letter so
# decomposed accents stay one token before per-token NFKC normalisation.
_WORD_CHAR = (
    r"(?:[^\W_]|[\u0300-\u036f\u1ab0-\u1aff\u1dc0-\u1dff"
    r"\u20d0-\u20ff\ufe20-\ufe2f])"
)
TOKEN_RE = re.compile(
    r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?"
    r"(?:[-'\u2019\u2010-\u2015]" + _WORD_CHAR + r"+)*"
    r"|" + _WORD_CHAR + r"+(?:[-'\u2019\u2010-\u2015]" + _WORD_CHAR + r"+)*",
    re.UNICODE,
)

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
REF_HEADING_RE = re.compile(
    r"^\s{0,3}(?:#{1,6}\s*)?[*_]{0,2}"
    r"(references|bibliography|works cited|literature cited)"
    r"[*_]{0,2}\s*:?\s*#*\s*$",
    re.IGNORECASE,
)
BLOCKQUOTE_RE = re.compile(r"^\s{0,3}>")
INDENTED_RE = re.compile(r"^(?: {4}|\t)")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}(?:\s+|$)")
SETEXT_RE = re.compile(r"^\s*(?:=+|-+)\s*$")
HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
TABLE_RE = re.compile(r"^\s*\|.*\|\s*$|^\s*\|(?!=)|\s\|\s")

URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>()\[\]{}\"']+", re.IGNORECASE)
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", re.IGNORECASE)
APA_PAREN_RE = re.compile(
    r"\([^()\n]{0,500}\b(?:19|20)\d{2}[a-z]?\b[^()\n]{0,500}\)"
)
APA_NARRATIVE_RE = re.compile(
    r"\b[A-Z][A-Za-z'\u2019\-]+"
    r"(?:\s+(?:et\s+al\.?|(?:and|&)\s+[A-Z][A-Za-z'\u2019\-]+))?"
    r"\s*\((?:19|20)\d{2}[a-z]?"
    r"(?:,\s*(?:p|pp)\.\s*\d+(?:[-\u2013]\d+)?)?\)"
)
IEEE_RE = re.compile(r"\[\d+(?:\s*[,\-\u2013\u2014]\s*\d+)*\]")
BRACKET_YEAR_RE = re.compile(
    r"\[[^\]\n]{0,200}\b(?:19|20)\d{2}[a-z]?\b[^\]\n]{0,200}\]"
)
PLACEHOLDER_RE = re.compile(
    r"\[(?:CITATION NEEDED|UNVERIFIED|LEGAL REVIEW NEEDED|"
    r"FINANCE REVIEW NEEDED|NAME TO CONFIRM)[^\]]*\]",
    re.IGNORECASE,
)
ABBREV_RE = re.compile(
    r"\b(e\.g|i\.e|et al|etc|vs|Dr|Mr|Mrs|Ms|Prof|St|Fig|No|Vol|pp|p|cf|approx|"
    r"Inc|Ltd|Co|Jr|Sr)\.",
    re.IGNORECASE,
)
SENTENCE_END_RE = re.compile(r"[.!?]+[\"')\]]*(?=\s|$)")

STOPWORDS = frozenset(
    "a about above after again against all also am an and any are as at be because "
    "been before being below beside besides between both but by can cannot could did "
    "do does doing down during each every few for from further had has have having he "
    "her here hers "
    "herself him himself his how i if in into is it its itself just me more most my "
    "myself no nor not now of off on once only or other our ours ourselves out over "
    "own same shall she should so some such than that the their theirs them themselves "
    "then there these they this those through to too under until up very was we were "
    "what when where which while who whom why will with would you your yours yourself "
    "yourselves".split()
)

# Words common in generic summaries and method boilerplate. They are weak query
# anchors and weak evidence in similarity filtering.
GENERIC_WORDS = frozenset(
    "study studies research paper papers article articles analysis analyses data "
    "approach approaches method methods methodology result results conclusion "
    "conclusions finding findings significant significantly important importance "
    "various different based using used use uses show shows suggest suggests "
    "however therefore many much some such more most new recent recently well "
    "often may might can could would should one two three first second third".split()
)

# Table, numeric, and unit-header vocabulary that should not count as a match
# on its own.
NUMERIC_UNIT_HEADER_WORDS = frozenset(
    "inr usd eur gbp jpy aud cad chf cny crore crores lakh lakhs million billion "
    "trillion thousand bn mn percent pct percentage point points basis bps mg kg "
    "km cm mm ml hz khz mhz ghz kw mw gb mb kb tb revenue revenues income margin "
    "margins profit profits sales ebitda ebit gaap non adjusted unaudited projected "
    "estimated guidance forecast q1 q2 q3 q4 fy h1 h2 table figure appendix note "
    "notes source total gross net operating loss losses earnings quarter quarters "
    "year years half full fiscal annual quarterly monthly daily average per share "
    "shares m g l s h k".split()
)

CLAIM_CUE_VERBS = frozenset(
    "argue argues argued claim claims claimed show shows showed shown demonstrate "
    "demonstrates demonstrated find finds found report reports reported suggest "
    "suggests suggested conclude concludes concluded prove proves proved proven "
    "reveal reveals revealed indicate indicates indicated increase increases "
    "increased decrease decreases decreased reduce reduces reduced improve improves "
    "improved cause causes caused lead leads led require requires required predict "
    "predicts predicted estimate estimates estimated compare compares compared "
    "associate associates associated correlate correlates correlated determine "
    "determines determined confirm confirms confirmed challenge challenges challenged "
    "support supports supported refute refutes refuted".split()
)

WEB_CLASSIFICATIONS = (
    "verbatim_match",
    "paraphrase_suspicion",
    "common_phrase",
    "no_hit",
)
SHARED_RUN = 8


# --------------------------------------------------------------------------
# Shared helpers
# --------------------------------------------------------------------------


class LineIndex:
    """Map character offsets to 1-based line numbers from newline positions."""

    __slots__ = ("text", "starts")

    def __init__(self, text: str) -> None:
        self.text = text
        starts = [0]
        starts.extend(match.end() for match in re.finditer(r"\n", text))
        self.starts = starts

    def line_at(self, offset: int) -> int:
        if offset < 0:
            offset = 0
        return bisect.bisect_right(self.starts, offset)

    def line_bounds(self, line_no: int) -> tuple[int, int, int]:
        """Return (start, content_end, full_end) for 1-based line_no."""
        start = self.starts[line_no - 1]
        if line_no < len(self.starts):
            full_end = self.starts[line_no]
        else:
            full_end = len(self.text)
        content_end = full_end
        if content_end > start and self.text[content_end - 1 : content_end] == "\n":
            content_end -= 1
        if content_end > start and self.text[content_end - 1 : content_end] == "\r":
            content_end -= 1
        return start, content_end, full_end


class Token:
    __slots__ = (
        "raw",
        "key",
        "start",
        "end",
        "line",
        "segment",
        "pid",
        "pidx",
        "sentence_start",
    )

    def __init__(
        self,
        raw: str,
        key: str,
        start: int,
        end: int,
        line: int,
        segment: int,
    ) -> None:
        self.raw = raw
        self.key = key
        self.start = start
        self.end = end
        self.line = line
        self.segment = segment
        self.pid = None
        self.pidx = 0
        self.sentence_start = False


def normalize_token(raw: str) -> str:
    token = unicodedata.normalize("NFKC", raw)
    token = token.translate(_APOSTROPHE_TRANS).translate(_DASH_TRANS)
    token = token.casefold()
    if "," in token:
        token = token.replace(",", "")
    return token


def _validate_text(text, label: str) -> str:
    if not isinstance(text, str):
        raise ValueError(f"{label} must be a string")
    head = text.lstrip("\ufeff \t\r\n")[:5]
    if head == "%PDF-":
        raise ValueError(
            f"{label} looks like a PDF file (%PDF- header). Convert it to text "
            "or Markdown first; this script is offline and does not extract PDF "
            "content."
        )
    size = len(text.encode("utf-8"))
    if size > MAX_INPUT_BYTES:
        raise ValueError(
            f"{label} is {size} bytes, above the per-input limit of "
            f"{MAX_INPUT_BYTES} bytes"
        )
    return text


def _validate_int(value, name: str, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


def _collapse_ws(text: str) -> str:
    return " ".join(text.split())


def _snippet(text: str, limit: int = 200) -> str:
    clean = _collapse_ws(text)
    if len(clean) <= limit:
        return clean
    return clean[: max(0, limit - 3)].rstrip() + "..."


def _line_records(text: str, line_index: LineIndex) -> list[tuple[int, int, int, int, str]]:
    records = []
    for line_no in range(1, len(line_index.starts) + 1):
        start, content_end, full_end = line_index.line_bounds(line_no)
        records.append((line_no, start, content_end, full_end, text[start:content_end]))
    return records


def _merge_spans(spans, length: int) -> list[tuple[int, int]]:
    clipped = []
    for start, end in spans:
        start = max(0, min(length, int(start)))
        end = max(0, min(length, int(end)))
        if end > start:
            clipped.append((start, end))
    clipped.sort()
    merged: list[tuple[int, int]] = []
    for start, end in clipped:
        if merged and start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return merged


def _allowed_ranges(spans, length: int) -> list[tuple[int, int]]:
    ranges = []
    pos = 0
    for start, end in _merge_spans(spans, length):
        if start > pos:
            ranges.append((pos, start))
        if end > pos:
            pos = end
    if pos < length:
        ranges.append((pos, length))
    return ranges


def _mark_blocked(blocked: bytearray, spans, length: int) -> None:
    for start, end in spans:
        start = max(0, min(length, start))
        end = max(0, min(length, end))
        if end > start:
            blocked[start:end] = b"\x01" * (end - start)


# --------------------------------------------------------------------------
# Exclusion and segmentation
# --------------------------------------------------------------------------


def _line_exclusions(
    text: str,
    line_index: LineIndex,
    *,
    exclude_blockquotes: bool,
    exclude_headings_tables: bool,
):
    records = _line_records(text, line_index)
    spans: list[tuple[int, int]] = []
    fully = [False] * len(records)
    stats = {
        "blockquote_lines": 0,
        "reference_section": False,
        "code_blocks": 0,
    }
    in_fence = False
    fence_char = ""
    fence_len = 0
    in_refs = False
    in_indented = False
    prev_blank = True
    i = 0
    while i < len(records):
        line_no, start, content_end, full_end, line = records[i]
        stripped = line.strip()
        if in_refs:
            spans.append((start, len(text)))
            for j in range(i, len(records)):
                fully[j] = True
            break
        if in_fence:
            spans.append((start, full_end))
            fully[i] = True
            left = line.lstrip()
            marker = fence_char * fence_len
            if left.startswith(marker):
                rest = left[fence_len:].strip()
                if not rest or all(ch == fence_char for ch in rest):
                    in_fence = False
            prev_blank = False
            i += 1
            continue
        fence = FENCE_RE.match(line)
        if fence:
            marker = fence.group(1)
            in_fence = True
            fence_char = marker[0]
            fence_len = len(marker)
            spans.append((start, full_end))
            fully[i] = True
            stats["code_blocks"] += 1
            in_indented = False
            prev_blank = False
            i += 1
            continue
        if not stripped:
            spans.append((start, full_end))
            prev_blank = True
            i += 1
            continue
        if exclude_blockquotes and BLOCKQUOTE_RE.match(line):
            spans.append((start, full_end))
            fully[i] = True
            stats["blockquote_lines"] += 1
            in_indented = False
            prev_blank = False
            i += 1
            continue
        if INDENTED_RE.match(line) and (in_indented or prev_blank):
            spans.append((start, full_end))
            fully[i] = True
            if not in_indented:
                stats["code_blocks"] += 1
            in_indented = True
            prev_blank = False
            i += 1
            continue
        in_indented = False
        if REF_HEADING_RE.match(line):
            in_refs = True
            stats["reference_section"] = True
            spans.append((start, len(text)))
            for j in range(i, len(records)):
                fully[j] = True
            break
        if exclude_headings_tables:
            if HEADING_RE.match(line) or HR_RE.match(line) or TABLE_RE.search(line):
                spans.append((start, full_end))
                fully[i] = True
                prev_blank = False
                i += 1
                continue
            if i + 1 < len(records):
                next_line = records[i + 1][4]
                if SETEXT_RE.match(next_line) and stripped:
                    spans.append((start, full_end))
                    fully[i] = True
                    next_start = records[i + 1][1]
                    next_full_end = records[i + 1][3]
                    spans.append((next_start, next_full_end))
                    fully[i + 1] = True
                    prev_blank = False
                    i += 2
                    continue
        prev_blank = False
        i += 1
    return records, spans, fully, stats


def _inline_code_spans(
    text: str, line_index: LineIndex, fully_blocked: list[bool]
) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for idx in range(len(line_index.starts)):
        if fully_blocked[idx]:
            continue
        start, content_end, _full_end = line_index.line_bounds(idx + 1)
        line = text[start:content_end]
        pos = 0
        while pos < len(line):
            if line[pos] != "`":
                pos += 1
                continue
            run_end = pos
            while run_end < len(line) and line[run_end] == "`":
                run_end += 1
            run_len = run_end - pos
            search = run_end
            found = None
            while search < len(line):
                if line[search] != "`":
                    search += 1
                    continue
                close_end = search
                while close_end < len(line) and line[close_end] == "`":
                    close_end += 1
                if close_end - search == run_len:
                    found = (search, close_end)
                    break
                search = close_end
            if found is None:
                pos = run_end
            else:
                spans.append((start + pos, start + found[1]))
                pos = found[1]
    return spans


def _quote_spans(
    text: str,
    records,
    fully_blocked: list[bool],
    blocked: bytearray,
) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []

    def find_in_range(pstart: int, pend: int) -> list[tuple[int, int]]:
        found_spans: list[tuple[int, int]] = []

        def add_span(a: int, b: int) -> None:
            if text[a + 1 : b - 1].strip():
                found_spans.append((a, b + 1))

        def mark_found() -> None:
            for a, b in found_spans:
                blocked[a:b] = b"\x01" * (b - a)

        # Straight double quotes.
        i = pstart
        while i < pend:
            if blocked[i]:
                i += 1
                continue
            if text[i] == '"':
                j = i + 1
                while j < pend and (blocked[j] or text[j] != '"'):
                    j += 1
                if j >= pend:
                    break
                add_span(i, j)
                i = j + 1
                continue
            i += 1
        mark_found()

        # Curly double quotes.
        i = pstart
        while i < pend:
            if blocked[i]:
                i += 1
                continue
            if text[i] == "\u201c":
                j = i + 1
                while j < pend and (blocked[j] or text[j] != "\u201d"):
                    j += 1
                if j >= pend:
                    break
                add_span(i, j)
                i = j + 1
                continue
            i += 1
        mark_found()

        # Curly single quotes.
        i = pstart
        while i < pend:
            if blocked[i]:
                i += 1
                continue
            if text[i] == "\u2018":
                j = i + 1
                while j < pend and (blocked[j] or text[j] != "\u2019"):
                    j += 1
                if j >= pend:
                    break
                add_span(i, j)
                i = j + 1
                continue
            i += 1
        mark_found()

        # Straight single quotes, careful not to pair apostrophes.
        i = pstart
        while i < pend:
            if blocked[i]:
                i += 1
                continue
            if text[i] == "'":
                prev_ch = text[i - 1] if i > pstart else ""
                next_ch = text[i + 1] if i + 1 < pend else ""
                is_opener = (
                    not prev_ch.isalnum()
                    and bool(next_ch)
                    and not next_ch.isspace()
                    and next_ch != "'"
                )
                if is_opener:
                    j = i + 1
                    closer = None
                    while j < pend:
                        if blocked[j] or text[j] != "'":
                            j += 1
                            continue
                        before = text[j - 1]
                        after = text[j + 1] if j + 1 < pend else ""
                        if not before.isspace() and not after.isalnum():
                            closer = j
                            break
                        j += 1
                    if closer is None:
                        break
                    add_span(i, closer)
                    i = closer + 1
                    continue
            i += 1

        return found_spans

    paragraphs: list[tuple[int, int]] = []
    pstart = None
    pend = None
    for idx, record in enumerate(records):
        _line_no, start, content_end, _full_end, line = record
        if fully_blocked[idx] or not line.strip():
            if pstart is not None:
                paragraphs.append((pstart, pend))
                pstart = None
                pend = None
            continue
        if pstart is None:
            pstart = start
        pend = content_end
    if pstart is not None:
        paragraphs.append((pstart, pend))

    for pstart, pend in paragraphs:
        found = find_in_range(pstart, pend)
        for a, b in found:
            spans.append((a, b))
            blocked[a:b] = b"\x01" * (b - a)
    spans.sort()
    return spans


def _boundary_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for pattern in (
        URL_RE,
        DOI_RE,
        PLACEHOLDER_RE,
        APA_PAREN_RE,
        APA_NARRATIVE_RE,
        IEEE_RE,
        BRACKET_YEAR_RE,
    ):
        for match in pattern.finditer(text):
            if match.end() > match.start():
                spans.append((match.start(), match.end()))
    return spans


def _tokenize_ranges(
    text: str, ranges: list[tuple[int, int]], line_index: LineIndex
) -> list[Token]:
    tokens: list[Token] = []
    segment = 0
    for start, end in ranges:
        found = False
        for match in TOKEN_RE.finditer(text, start, end):
            raw = match.group(0)
            tokens.append(
                Token(
                    raw,
                    normalize_token(raw),
                    match.start(),
                    match.end(),
                    line_index.line_at(match.start()),
                    segment,
                )
            )
            found = True
        if found:
            segment += 1
    return tokens


def _prepare_match_tokens(text: str, *, is_draft: bool):
    line_index = LineIndex(text)
    records, line_spans, fully, stats = _line_exclusions(
        text,
        line_index,
        exclude_blockquotes=is_draft,
        exclude_headings_tables=False,
    )
    spans = list(line_spans)
    inline_spans = _inline_code_spans(text, line_index, fully)
    spans.extend(inline_spans)
    stats["code_blocks"] += len(inline_spans)
    stats["quote_spans"] = 0
    if is_draft:
        blocked = bytearray(len(text))
        _mark_blocked(blocked, spans, len(text))
        quote_spans = _quote_spans(text, records, fully, blocked)
        spans.extend(quote_spans)
        stats["quote_spans"] = len(quote_spans)
    spans.extend(_boundary_spans(text))
    ranges = _allowed_ranges(spans, len(text))
    tokens = _tokenize_ranges(text, ranges, line_index)
    return tokens, stats, line_index


# --------------------------------------------------------------------------
# Offline matching
# --------------------------------------------------------------------------


def _segment_groups(tokens: list[Token]) -> list[tuple[int, int]]:
    if not tokens:
        return []
    groups = []
    start = 0
    for idx in range(1, len(tokens) + 1):
        if idx == len(tokens) or tokens[idx].segment != tokens[start].segment:
            groups.append((start, idx))
            start = idx
    return groups


def _shingle_hash(keys) -> bytes:
    payload = "\x1f".join(keys).encode("utf-8")
    return hashlib.blake2b(payload, digest_size=8).digest()


def _winnow_segment(
    tokens: list[Token], group_start: int, group_end: int, k: int, w: int
) -> list[tuple[bytes, int]]:
    n = group_end - group_start
    if n < k:
        return []
    m = n - k + 1
    hashes = []
    for j in range(m):
        base = group_start + j
        keys = [tokens[base + offset].key for offset in range(k)]
        hashes.append(_shingle_hash(keys))
    selected: list[int] = []
    if m <= w:
        best = 0
        for idx in range(1, m):
            if hashes[idx] <= hashes[best]:
                best = idx
        selected.append(best)
    else:
        window: deque[int] = deque()
        seen = set()
        for idx in range(m):
            while window and hashes[window[-1]] >= hashes[idx]:
                window.pop()
            window.append(idx)
            if idx >= w - 1:
                oldest = idx - w + 1
                while window and window[0] < oldest:
                    window.popleft()
                chosen = window[0]
                if chosen not in seen:
                    seen.add(chosen)
                    selected.append(chosen)
    return [(hashes[idx], group_start + idx) for idx in selected]


def _all_fingerprints(
    tokens: list[Token], k: int, w: int
) -> list[tuple[bytes, int]]:
    fingerprints: list[tuple[bytes, int]] = []
    for group_start, group_end in _segment_groups(tokens):
        fingerprints.extend(_winnow_segment(tokens, group_start, group_end, k, w))
    return fingerprints


def _is_numeric_key(key: str) -> bool:
    return bool(key) and all(ch.isdigit() or ch in ".,%+-" for ch in key)


def _is_boilerplate_range(tokens: list[Token], start: int, end: int) -> bool:
    for idx in range(start, end):
        key = tokens[idx].key
        if not (
            _is_numeric_key(key)
            or key in STOPWORDS
            or key in NUMERIC_UNIT_HEADER_WORDS
        ):
            return False
    return True


def _span_details(
    tokens: list[Token], text: str, start: int, end: int
) -> dict:
    char_start = tokens[start].start
    char_end = tokens[end - 1].end
    raw_text = text[char_start:char_end]
    content_words = sum(
        1 for idx in range(start, end) if tokens[idx].key not in STOPWORDS
    )
    return {
        "line": tokens[start].line,
        "end_line": tokens[end - 1].line,
        "char_start": char_start,
        "char_end": char_end,
        "token_start": start,
        "token_end": end,
        "words": end - start,
        "content_words": content_words,
        "text": raw_text,
        "snippet": _snippet(raw_text),
    }


def _normalise_sources(sources) -> list[dict]:
    items: list[dict] = []
    if isinstance(sources, dict):
        for name, text in sources.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("source names in a dict must be non-empty strings")
            if not isinstance(text, str):
                raise ValueError(f"source '{name}' must contain text")
            items.append({"label": name.strip(), "text": text})
    else:
        if isinstance(sources, (str, bytes)) or sources is None:
            raise ValueError(
                "sources must be a dict mapping names to text or a list of "
                "{name, text} objects"
            )
        try:
            iterable = list(sources)
        except TypeError as exc:
            raise ValueError(
                "sources must be a dict mapping names to text or a list of "
                "{name, text} objects"
            ) from exc
        for idx, item in enumerate(iterable):
            if not isinstance(item, dict) or "name" not in item or "text" not in item:
                raise ValueError(
                    f"source {idx + 1} must be an object with name and text keys"
                )
            name = item.get("name")
            text = item.get("text")
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"source {idx + 1} must have a non-empty name")
            if not isinstance(text, str):
                raise ValueError(f"source '{name}' must contain text")
            items.append({"label": name.strip(), "text": text})
    if len(items) > MAX_SOURCES:
        raise ValueError(
            f"too many sources: {len(items)} supplied, maximum is {MAX_SOURCES}"
        )
    return items


def check_overlap(
    draft,
    sources,
    *,
    shingle_size: int = 5,
    window: int = 4,
    min_match: int = 8,
) -> dict:
    """Compare a draft with supplied sources using offline shingling/winnowing."""
    shingle_size = _validate_int(shingle_size, "shingle_size")
    window = _validate_int(window, "window")
    min_match = _validate_int(min_match, "min_match")
    _validate_text(draft, "draft")
    items = _normalise_sources(sources)
    total_source_bytes = 0
    for item in items:
        _validate_text(item["text"], f"source '{item['label']}'")
        item["bytes"] = len(item["text"].encode("utf-8"))
        total_source_bytes += item["bytes"]
    if total_source_bytes > MAX_TOTAL_SOURCE_BYTES:
        raise ValueError(
            f"total source size is {total_source_bytes} bytes, above the limit "
            f"of {MAX_TOTAL_SOURCE_BYTES} bytes"
        )

    draft_tokens, draft_stats, _draft_lines = _prepare_match_tokens(
        draft, is_draft=True
    )
    if len(draft_tokens) > MAX_TOTAL_TOKENS:
        raise ValueError(
            f"total token count is {len(draft_tokens)}, above the limit of "
            f"{MAX_TOTAL_TOKENS} tokens"
        )
    source_token_lists: list[list[Token]] = []
    total_tokens = len(draft_tokens)
    for item in items:
        tokens, _stats, _lines = _prepare_match_tokens(item["text"], is_draft=False)
        source_token_lists.append(tokens)
        total_tokens += len(tokens)
        if total_tokens > MAX_TOTAL_TOKENS:
            raise ValueError(
                f"total token count is {total_tokens}, above the limit of "
                f"{MAX_TOTAL_TOKENS} tokens"
            )

    draft_map: dict[bytes, list[int]] = {}
    for digest, token_index in _all_fingerprints(draft_tokens, shingle_size, window):
        draft_map.setdefault(digest, []).append(token_index)

    candidate_count = 0
    accepted: list[dict] = []

    for source_idx, item in enumerate(items):
        source_tokens = source_token_lists[source_idx]
        fingerprints = _all_fingerprints(source_tokens, shingle_size, window)
        seen_runs: list[tuple[int, int, int, int]] = []
        for digest, source_start in fingerprints:
            draft_starts = draft_map.get(digest)
            if not draft_starts:
                continue
            for draft_start in draft_starts:
                candidate_count += 1
                if candidate_count > CANDIDATE_BUDGET:
                    raise ValueError(
                        f"candidate comparison budget exceeded ({CANDIDATE_BUDGET}); "
                        "use smaller inputs or a larger shingle_size/window"
                    )
                covered = False
                for run_ds, run_de, run_ss, run_se in seen_runs:
                    if (
                        run_ds <= draft_start
                        and draft_start + shingle_size <= run_de
                        and run_ss <= source_start
                        and source_start + shingle_size <= run_se
                    ):
                        covered = True
                        break
                if covered:
                    continue
                collision = False
                for offset in range(shingle_size):
                    if (
                        draft_tokens[draft_start + offset].key
                        != source_tokens[source_start + offset].key
                    ):
                        collision = True
                        break
                if collision:
                    continue
                draft_segment = draft_tokens[draft_start].segment
                source_segment = source_tokens[source_start].segment
                ds = draft_start
                ss = source_start
                while (
                    ds > 0
                    and ss > 0
                    and draft_tokens[ds - 1].segment == draft_segment
                    and source_tokens[ss - 1].segment == source_segment
                    and draft_tokens[ds - 1].key == source_tokens[ss - 1].key
                ):
                    ds -= 1
                    ss -= 1
                de = draft_start + shingle_size
                se = source_start + shingle_size
                while (
                    de < len(draft_tokens)
                    and se < len(source_tokens)
                    and draft_tokens[de].segment == draft_segment
                    and source_tokens[se].segment == source_segment
                    and draft_tokens[de].key == source_tokens[se].key
                ):
                    de += 1
                    se += 1
                seen_runs.append((ds, de, ss, se))
                length = de - ds
                if length < min_match:
                    continue
                content_words = 0
                distinct_content = set()
                for idx in range(ds, de):
                    key = draft_tokens[idx].key
                    if key not in STOPWORDS:
                        content_words += 1
                        distinct_content.add(key)
                if content_words < MIN_CONTENT_WORDS:
                    continue
                if len(distinct_content) < MIN_DISTINCT_CONTENT_WORDS:
                    continue
                if _is_boilerplate_range(draft_tokens, ds, de):
                    continue
                accepted.append(
                    {
                        "ds": ds,
                        "de": de,
                        "ss": ss,
                        "se": se,
                        "source_index": source_idx,
                        "source_label": item["label"],
                    }
                )

    grouped: dict[tuple[int, int], list[dict]] = {}
    for run in accepted:
        source_tokens = source_token_lists[run["source_index"]]
        source_text = items[run["source_index"]]["text"]
        source_details = _span_details(
            source_tokens, source_text, run["ss"], run["se"]
        )
        entry = {
            "label": run["source_label"],
            "line": source_details["line"],
            "end_line": source_details["end_line"],
            "char_start": source_details["char_start"],
            "char_end": source_details["char_end"],
            "token_start": source_details["token_start"],
            "token_end": source_details["token_end"],
            "words": source_details["words"],
            "snippet": source_details["snippet"],
        }
        grouped.setdefault((run["ds"], run["de"]), []).append(
            {
                "entry": entry,
                "sort_key": (
                    run["source_label"],
                    source_details["char_start"],
                    source_details["char_end"],
                    run["source_index"],
                ),
                "dedupe_key": (
                    run["source_index"],
                    source_details["char_start"],
                    source_details["char_end"],
                ),
            }
        )

    # Merge spans contained in a longer draft span. Partial overlaps that
    # neither contain the other stay as separate findings.
    span_keys = sorted(
        grouped.keys(), key=lambda span: (-(span[1] - span[0]), span[0], span[1])
    )
    kept: list[list] = []
    for ds, de in span_keys:
        entries = grouped[(ds, de)]
        parent = None
        for item in kept:
            if item[0] <= ds and de <= item[1]:
                parent = item
                break
        if parent is None:
            kept.append([ds, de, list(entries)])
        else:
            parent[2].extend(entries)

    findings_with_span: list[tuple[dict, int, int]] = []
    for ds, de, entries in kept:
        seen_entries = set()
        source_entries = []
        for item in sorted(entries, key=lambda x: x["sort_key"]):
            if item["dedupe_key"] in seen_entries:
                continue
            seen_entries.add(item["dedupe_key"])
            source_entries.append(item["entry"])
        details = _span_details(draft_tokens, draft, ds, de)
        finding = {
            "line": details["line"],
            "end_line": details["end_line"],
            "char_start": details["char_start"],
            "char_end": details["char_end"],
            "token_start": details["token_start"],
            "token_end": details["token_end"],
            "words": details["words"],
            "content_words": details["content_words"],
            "text": details["text"],
            "snippet": details["snippet"],
            "sources": source_entries,
        }
        findings_with_span.append((finding, ds, de))

    findings_with_span.sort(
        key=lambda item: (
            item[0]["char_start"],
            item[0]["char_end"],
            item[0]["token_start"],
            item[0]["token_end"],
        )
    )
    warnings = [
        "Offline check: only the supplied sources were compared; no web search was performed.",
        "No match is not proof of originality: common phrases, unlisted sources, and paraphrases can be missed.",
    ]
    if not items:
        warnings.append("No sources were supplied, so no comparison was performed.")
    findings = [item[0] for item in findings_with_span]
    if len(findings) > MAX_FINDINGS:
        findings = findings[:MAX_FINDINGS]
        warnings.append(
            f"Match cap reached ({MAX_FINDINGS}); additional matches were omitted."
        )

    intervals = sorted(
        (finding["token_start"], finding["token_end"]) for finding in findings
    )
    matched_words = 0
    cur_start = None
    cur_end = None
    for start, end in intervals:
        if cur_start is None:
            cur_start, cur_end = start, end
        elif start <= cur_end:
            cur_end = max(cur_end, end)
        else:
            matched_words += cur_end - cur_start
            cur_start, cur_end = start, end
    if cur_start is not None:
        matched_words += cur_end - cur_start

    sources_matched = sorted(
        {
            source["label"]
            for finding in findings
            for source in finding["sources"]
        }
    )
    summary = {
        "sources_checked": len(items),
        "matches": len(findings),
        "matched_draft_words": matched_words,
        "sources_matched": len(sources_matched),
    }
    return {
        "tool": TOOL_MATCH,
        "schema_version": SCHEMA_VERSION,
        "draft": {
            "label": "draft",
            "bytes": len(draft.encode("utf-8")),
            "tokens": len(draft_tokens),
        },
        "sources": [
            {
                "label": item["label"],
                "bytes": item["bytes"],
                "tokens": len(source_token_lists[idx]),
            }
            for idx, item in enumerate(items)
        ],
        "params": {
            "shingle_size": shingle_size,
            "window": window,
            "min_match": min_match,
            "min_content_words": MIN_CONTENT_WORDS,
            "min_distinct_content_words": MIN_DISTINCT_CONTENT_WORDS,
        },
        "summary": summary,
        "matches": findings,
        "excluded": {
            "quote_spans": draft_stats.get("quote_spans", 0),
            "blockquote_lines": draft_stats.get("blockquote_lines", 0),
            "reference_section": bool(draft_stats.get("reference_section", False)),
            "code_blocks": draft_stats.get("code_blocks", 0),
        },
        "warnings": warnings,
        "count": len(findings),
        "passed": len(findings) == 0,
    }


# --------------------------------------------------------------------------
# Offline query pack
# --------------------------------------------------------------------------


def _sentence_ranges(text: str, start: int, end: int) -> list[tuple[int, int]]:
    segment = text[start:end]
    chars = list(segment)
    for match in ABBREV_RE.finditer(segment):
        pos = match.end() - 1
        if 0 <= pos < len(chars):
            chars[pos] = "\x01"
    for match in re.finditer(r"(\d)\.(\d)", segment):
        chars[match.start() + 1] = "\x01"
    protected = "".join(chars)
    ranges = []
    pos = 0
    for match in SENTENCE_END_RE.finditer(protected):
        stop = match.end()
        if segment[pos:stop].strip():
            ranges.append((start + pos, start + stop))
        pos = stop
    if pos < len(segment) and segment[pos:].strip():
        ranges.append((start + pos, start + len(segment)))
    return ranges


def _query_has_quote_marks(text: str) -> bool:
    if re.search(r'["\u201c\u201d]', text):
        return True
    for match in re.finditer(r"['\u2018\u2019]", text):
        pos = match.start()
        prev_ch = text[pos - 1] if pos > 0 else ""
        next_ch = text[pos + 1] if pos + 1 < len(text) else ""
        if not (prev_ch.isalnum() and next_ch.isalnum()):
            return True
    return False


def _is_rare_token(raw: str, sentence_start: bool) -> bool:
    if any(ch.isdigit() for ch in raw):
        return True
    if any(ch in "-" + DASH_CHARS for ch in raw):
        return True
    letters = [ch for ch in raw if ch.isalpha()]
    if len(letters) >= 8:
        return True
    if raw.isupper() and len(letters) >= 2:
        return True
    if any(ch.isupper() for ch in raw[1:]):
        return True
    if raw[:1].isupper() and not sentence_start:
        return True
    return False


def _queries_duplicate(keys_a: tuple, keys_b: tuple) -> bool:
    if keys_a == keys_b:
        return True
    if len(keys_a) >= SHARED_RUN and len(keys_b) >= SHARED_RUN:
        grams_b = {
            keys_b[idx : idx + SHARED_RUN]
            for idx in range(len(keys_b) - SHARED_RUN + 1)
        }
        for idx in range(len(keys_a) - SHARED_RUN + 1):
            if keys_a[idx : idx + SHARED_RUN] in grams_b:
                return True
    set_a = set(keys_a)
    set_b = set(keys_b)
    if set_a or set_b:
        union = len(set_a | set_b)
        if union and (len(set_a & set_b) / union) >= 0.80:
            return True
    shortest = min(len(keys_a), len(keys_b))
    if shortest:
        common = sum((Counter(keys_a) & Counter(keys_b)).values())
        if (common / shortest) > 0.50:
            return True
    return False


def build_query_pack(
    draft,
    *,
    limit: int = 12,
    min_words: int = 8,
    max_words: int = 12,
) -> dict:
    """Build deterministic quoted phrase queries from body prose only."""
    limit = _validate_int(limit, "limit", minimum=0)
    min_words = _validate_int(min_words, "min_words", minimum=1)
    max_words = _validate_int(max_words, "max_words", minimum=1)
    if min_words > max_words:
        raise ValueError("min_words must not be greater than max_words")
    _validate_text(draft, "draft")

    line_index = LineIndex(draft)
    records, line_spans, fully, _stats = _line_exclusions(
        draft,
        line_index,
        exclude_blockquotes=True,
        exclude_headings_tables=True,
    )
    spans = list(line_spans)
    inline_spans = _inline_code_spans(draft, line_index, fully)
    spans.extend(inline_spans)
    blocked = bytearray(len(draft))
    _mark_blocked(blocked, spans, len(draft))
    quote_spans = _quote_spans(draft, records, fully, blocked)
    spans.extend(quote_spans)
    spans.extend(_boundary_spans(draft))
    allowed = _allowed_ranges(spans, len(draft))

    line_para: list[int | None] = [None] * len(records)
    paragraphs: list[tuple[int, int, int]] = []
    current_start = None
    current_end = None
    current_lines: list[int] = []

    def flush_paragraph() -> None:
        nonlocal current_start, current_end, current_lines
        if current_start is not None:
            pid = len(paragraphs)
            paragraphs.append((current_start, current_end, pid))
            for line_no in current_lines:
                line_para[line_no - 1] = pid
        current_start = None
        current_end = None
        current_lines = []

    for idx, record in enumerate(records):
        line_no, start, content_end, _full_end, line = record
        if fully[idx] or not line.strip():
            flush_paragraph()
            continue
        if current_start is None:
            current_start = start
        current_end = content_end
        current_lines.append(line_no)
    flush_paragraph()

    candidates: list[dict] = []
    body_words = 0
    para_token_counts: dict[int, int] = {}

    for range_start, range_end in allowed:
        for sent_start, sent_end in _sentence_ranges(draft, range_start, range_end):
            sentence_tokens: list[Token] = []
            for match in TOKEN_RE.finditer(draft, sent_start, sent_end):
                raw = match.group(0)
                line_no = line_index.line_at(match.start())
                pid = line_para[line_no - 1] if 0 <= line_no - 1 < len(line_para) else None
                if pid is None:
                    continue
                token = Token(
                    raw,
                    normalize_token(raw),
                    match.start(),
                    match.end(),
                    line_no,
                    0,
                )
                token.pid = pid
                token.pidx = para_token_counts.get(pid, 0)
                token.sentence_start = len(sentence_tokens) == 0
                para_token_counts[pid] = token.pidx + 1
                sentence_tokens.append(token)
            body_words += len(sentence_tokens)
            if limit == 0 or len(sentence_tokens) < min_words:
                continue
            context = _snippet(draft[sent_start:sent_end], limit=240)
            count_tokens = len(sentence_tokens)
            for start_idx in range(count_tokens):
                max_len = min(max_words, count_tokens - start_idx)
                for word_len in range(min_words, max_len + 1):
                    window = sentence_tokens[start_idx : start_idx + word_len]
                    query_text = _collapse_ws(
                        draft[window[0].start : window[-1].end]
                    )
                    if not query_text or _query_has_quote_marks(query_text):
                        continue
                    keys = tuple(token.key for token in window)
                    distinctive = len(
                        {
                            key
                            for key in keys
                            if key not in STOPWORDS and key not in GENERIC_WORDS
                        }
                    )
                    rare_words = sum(
                        1
                        for token in window
                        if _is_rare_token(token.raw, token.sentence_start)
                    )
                    claim_cue = sum(
                        1 for key in keys if key in CLAIM_CUE_VERBS
                    )
                    paragraph_lead = window[0].pidx <= 1
                    generic_count = sum(
                        1
                        for key in keys
                        if key in STOPWORDS or key in GENERIC_WORDS
                    )
                    generic_ratio = generic_count / float(word_len)
                    base_score = (
                        2.5 * distinctive
                        + 1.5 * rare_words
                        + 0.35 * word_len
                        + 1.75 * claim_cue
                        + (1.25 if paragraph_lead else 0.0)
                    )
                    priority_score = round(
                        max(0.0, base_score * (1.0 - 0.45 * generic_ratio)), 4
                    )
                    candidates.append(
                        {
                            "query": query_text,
                            "keys": keys,
                            "words": word_len,
                            "line": window[0].line,
                            "end_line": window[-1].line,
                            "char_start": window[0].start,
                            "char_end": window[-1].end,
                            "context": context,
                            "priority_score": priority_score,
                            "signals": {
                                "distinctive_words": distinctive,
                                "rare_words": rare_words,
                                "claim_cue": claim_cue,
                                "paragraph_lead": paragraph_lead,
                            },
                        }
                    )

    candidates.sort(
        key=lambda item: (
            -item["priority_score"],
            -item["words"],
            item["char_start"],
            item["line"],
            item["query"].casefold(),
        )
    )
    selected: list[dict] = []
    for candidate in candidates:
        if len(selected) >= limit:
            break
        duplicate = False
        for kept_item in selected:
            if _queries_duplicate(candidate["keys"], kept_item["keys"]):
                duplicate = True
                break
        if not duplicate:
            selected.append(candidate)

    queries = []
    for rank, item in enumerate(selected, 1):
        queries.append(
            {
                "rank": rank,
                "query": item["query"],
                "quoted_query": '"' + item["query"] + '"',
                "words": item["words"],
                "line": item["line"],
                "end_line": item["end_line"],
                "char_start": item["char_start"],
                "char_end": item["char_end"],
                "context": item["context"],
                "priority_score": item["priority_score"],
                "signals": item["signals"],
            }
        )

    warnings = [
        "Offline query pack: this script makes no network calls. Run these queries in a search tool or browser yourself.",
        "Coverage is incomplete: only short body-prose windows are listed, and quoted, cited, code, heading, table, and reference text is excluded.",
        "A search hit may be a common phrase, a quotation, a paraphrase, or the writer's own earlier work. Review every hit in context; a hit is not proof of plagiarism.",
    ]
    return {
        "tool": TOOL_QUERY,
        "schema_version": SCHEMA_VERSION,
        "draft": {
            "label": "draft",
            "bytes": len(draft.encode("utf-8")),
            "words": body_words,
        },
        "params": {
            "min_words": min_words,
            "max_words": max_words,
            "limit": limit,
            "ranking": "heuristic_v1",
        },
        "count": len(queries),
        "queries": queries,
        "warnings": warnings,
    }


# --------------------------------------------------------------------------
# Open-web finding ingestion
# --------------------------------------------------------------------------


def _validate_url(url) -> str | None:
    if url is None:
        return None
    if not isinstance(url, str):
        raise ValueError("url must be a string or null")
    value = url.strip()
    if not value:
        return None
    if any(ch.isspace() or ord(ch) < 32 for ch in value):
        raise ValueError("url must not contain spaces or control characters")
    scheme, sep, rest = value.partition(":")
    if not sep or not rest.startswith("//"):
        raise ValueError("url must use the http or https scheme")
    if scheme.lower() not in ("http", "https"):
        raise ValueError("url must use the http or https scheme")
    authority = rest[2:].split("/", 1)[0]
    if not authority:
        raise ValueError("url must include a host name")
    return value


def _snippet_marked_quoted(snippet: str | None) -> bool:
    if not snippet:
        return False
    text = snippet.strip()
    if len(text) >= 2:
        pairs = (
            ('"', '"'),
            ("\u201c", "\u201d"),
            ("'", "'"),
            ("\u2018", "\u2019"),
        )
        for opener, closer in pairs:
            if text.startswith(opener) and text.endswith(closer):
                return True
    if re.search(r'"[^"]+"|\u201c[^\u201d]+\u201d', text):
        return True
    return False


def ingest_web_findings(findings, *, draft_name: str = "draft") -> dict:
    """Format user or agent supplied open-web search findings, offline."""
    if not isinstance(draft_name, str) or not draft_name.strip():
        raise ValueError("draft_name must be a non-empty string")
    if not isinstance(findings, list):
        raise ValueError("findings must be a list of objects")
    output_findings = []
    for index, item in enumerate(findings, 1):
        if not isinstance(item, dict):
            raise ValueError(f"finding {index} must be an object")
        classification = item.get("classification")
        if classification not in WEB_CLASSIFICATIONS:
            raise ValueError(
                f"finding {index}: classification must be one of "
                + ", ".join(WEB_CLASSIFICATIONS)
            )
        query = item.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ValueError(f"finding {index}: query must be a non-empty string")

        def optional_string(key: str):
            value = item.get(key)
            if value is None:
                return None
            if not isinstance(value, str):
                raise ValueError(f"finding {index}: {key} must be a string or null")
            value = value.strip()
            return value or None

        url = _validate_url(item.get("url"))
        title = optional_string("title")
        accessed = optional_string("accessed")
        snippet = optional_string("snippet")
        note = optional_string("note")
        line = item.get("line")
        if line is not None:
            if isinstance(line, bool) or not isinstance(line, int) or line < 1:
                raise ValueError(
                    f"finding {index}: line must be a positive integer or null"
                )

        if classification == "verbatim_match":
            if _snippet_marked_quoted(snippet):
                category = "F"
                message = (
                    "Agent-supplied verbatim web match. The snippet is marked as "
                    "quoted: verify the quotation marks, citation, and page or "
                    "locator, and check the wording against the source."
                )
            else:
                category = "G"
                message = (
                    "Agent-supplied verbatim web match. The snippet is not marked "
                    "as quoted: quote and cite it with a locator, or rewrite it "
                    "from understanding and cite the source."
                )
            kind = "finding"
            suggested_action = "quote+cite"
        elif classification == "paraphrase_suspicion":
            category = "G"
            kind = "finding"
            suggested_action = "rewrite+cite"
            message = (
                "Agent-supplied paraphrase suspicion: wording or structure may be "
                "too close to the source. Compare both passages and rewrite from "
                "understanding with a citation, or quote and cite if the wording "
                "is exact."
            )
        elif classification == "common_phrase":
            category = None
            kind = "info"
            suggested_action = "review"
            message = (
                "Agent-supplied web hit classified as a common phrase. No citation "
                "action is required; review only if the match matters for the "
                "claim or wording."
            )
        else:
            category = None
            kind = "info"
            suggested_action = None
            message = (
                "Agent-supplied query returned no hit in the search performed. No "
                "citation action; a missing hit does not show that the passage is "
                "original or sourced correctly."
            )

        output_findings.append(
            {
                "category": category,
                "kind": kind,
                "classification": classification,
                "query": query.strip(),
                "url": url,
                "title": title,
                "accessed": accessed,
                "snippet": snippet,
                "line": line,
                "message": message,
                "suggested_action": suggested_action,
                "note": note,
            }
        )
    warnings = [
        "Web findings are user or agent supplied and unverified. This script did not search the web, did not open any URL, and did not check the draft.",
        "Do not describe the draft as plagiarism-free or original on the strength of these findings. Review sources, quotes, and citations yourself.",
    ]
    return {
        "tool": TOOL_INGEST,
        "schema_version": SCHEMA_VERSION,
        "draft": draft_name.strip(),
        "findings": output_findings,
        "count": len(output_findings),
        "warnings": warnings,
    }


def render_ingest_text(result: dict) -> str:
    lines = [
        "Humanise web findings ingest (user or agent supplied, unverified)",
        f"Draft: {result.get('draft', 'draft')}",
        f"Findings: {result.get('count', len(result.get('findings', [])))}",
    ]
    findings = result.get("findings") or []
    if not findings:
        lines.append("No web findings were supplied.")
    for index, finding in enumerate(findings, 1):
        category = finding.get("category") or "info"
        header = f"{index}. Category {category} ({finding.get('classification', '')})"
        if finding.get("line") is not None:
            header += f" at line {finding.get('line')}"
        lines.append("")
        lines.append(header)
        lines.append(f"   Query: {finding.get('query', '')}")
        if finding.get("url"):
            lines.append(f"   URL: {finding.get('url')}")
        if finding.get("title"):
            lines.append(f"   Title: {finding.get('title')}")
        if finding.get("accessed"):
            lines.append(f"   Accessed: {finding.get('accessed')}")
        if finding.get("snippet"):
            lines.append(f"   Snippet: {finding.get('snippet')}")
        lines.append(f"   Message: {finding.get('message', '')}")
        if finding.get("note"):
            lines.append(f"   Supplied note: {finding.get('note')}")
        if finding.get("suggested_action"):
            lines.append(f"   Suggested action: {finding.get('suggested_action')}")
    warnings = result.get("warnings") or []
    if warnings:
        lines.append("")
        lines.append("Warnings:")
        for warning in warnings:
            lines.append(f"- {warning}")
    return "\n".join(lines)


def comments_for_docx(result: dict) -> list[dict]:
    """Return comment records for actionable F and G web findings."""
    if not isinstance(result, dict):
        raise ValueError("result must be an ingest result object")
    comments = []
    for finding in result.get("findings") or []:
        if finding.get("category") not in ("F", "G"):
            continue
        parts = [finding.get("message") or "Web finding for review."]
        if finding.get("query"):
            parts.append(f"Query: {finding['query']}.")
        if finding.get("url"):
            parts.append(f"Source: {finding['url']}.")
        if finding.get("title"):
            parts.append(f"Title: {finding['title']}.")
        if finding.get("accessed"):
            parts.append(f"Accessed: {finding['accessed']}.")
        if finding.get("snippet"):
            parts.append(f"Snippet: {finding['snippet']}.")
        if finding.get("suggested_action"):
            parts.append(f"Suggested action: {finding['suggested_action']}.")
        parts.append("Agent supplied and unverified.")
        line = finding.get("line")
        record = {
            "marker": f"[WEB {finding.get('category')}: {finding.get('classification')}]",
            "kind": f"web_{finding.get('classification')}",
            "text": " ".join(parts),
            "paragraph": line,
            "line": line,
            "category": finding.get("category"),
            "classification": finding.get("classification"),
            "suggested_action": finding.get("suggested_action"),
        }
        if line is not None:
            record["paragraph_index"] = line - 1
        comments.append(record)
    return comments


# --------------------------------------------------------------------------
# Text rendering
# --------------------------------------------------------------------------


def render_match_text(result: dict) -> str:
    lines = ["Humanise offline similarity pre-check"]
    draft = result.get("draft") or {}
    if isinstance(draft, dict):
        lines.append(
            f"Draft: {draft.get('label', 'draft')} "
            f"({draft.get('tokens', 0)} tokens, {draft.get('bytes', 0)} bytes)"
        )
    else:
        lines.append(f"Draft: {draft}")
    sources = result.get("sources") or []
    lines.append(f"Sources checked: {len(sources)} (offline supplied sources only)")
    summary = result.get("summary") or {}
    lines.append(
        f"Matches: {summary.get('matches', result.get('count', 0))}; "
        f"matched draft words: {summary.get('matched_draft_words', 0)}; "
        f"sources matched: {summary.get('sources_matched', 0)}"
    )
    params = result.get("params") or {}
    if params:
        rendered_params = ", ".join(f"{key}={params[key]}" for key in sorted(params))
        lines.append(f"Params: {rendered_params}")
    matches = result.get("matches") or []
    if not matches:
        lines.append(
            "No matches found in the supplied sources. This is not proof of originality."
        )
    for index, match in enumerate(matches, 1):
        lines.append("")
        lines.append(
            f"Match {index}: lines {match.get('line')}-{match.get('end_line')}, "
            f"chars {match.get('char_start')}-{match.get('char_end')}, "
            f"{match.get('words')} words, {match.get('content_words')} content words"
        )
        lines.append(f"  Draft: {match.get('snippet', '')}")
        for source in match.get("sources", []):
            lines.append(
                f"  Source {source.get('label')}: lines {source.get('line')}-"
                f"{source.get('end_line')}, chars {source.get('char_start')}-"
                f"{source.get('char_end')}, {source.get('words')} words: "
                f"{source.get('snippet', '')}"
            )
    excluded = result.get("excluded") or {}
    if excluded:
        lines.append("")
        lines.append(
            "Excluded from draft: "
            f"{excluded.get('quote_spans', 0)} quote spans, "
            f"{excluded.get('blockquote_lines', 0)} blockquote lines, "
            f"{excluded.get('code_blocks', 0)} code regions, references section: "
            f"{'yes' if excluded.get('reference_section') else 'no'}"
        )
    warnings = result.get("warnings") or []
    if warnings:
        lines.append("")
        lines.append("Warnings:")
        for warning in warnings:
            lines.append(f"- {warning}")
    return "\n".join(lines)


def render_query_text(result: dict) -> str:
    lines = ["Humanise offline search query pack"]
    draft = result.get("draft") or {}
    if isinstance(draft, dict):
        lines.append(
            f"Draft: {draft.get('label', 'draft')} "
            f"({draft.get('words', 0)} words, {draft.get('bytes', 0)} bytes)"
        )
    else:
        lines.append(f"Draft: {draft}")
    params = result.get("params") or {}
    queries = result.get("queries") or []
    lines.append(
        f"Queries: {result.get('count', len(queries))} "
        f"(words {params.get('min_words')}-{params.get('max_words')}, "
        f"limit {params.get('limit')}, ranking {params.get('ranking', 'heuristic_v1')})"
    )
    if not queries:
        lines.append(
            "No queries generated. The draft has no eligible body-prose windows "
            "at the current word bounds."
        )
    for query in queries:
        lines.append("")
        quoted = query.get("quoted_query") or ('"' + str(query.get("query", "")) + '"')
        lines.append(f"{query.get('rank')}. {quoted}")
        signals = query.get("signals") or {}
        lines.append(
            f"   score {query.get('priority_score')}; words {query.get('words')}; "
            f"lines {query.get('line')}-{query.get('end_line')}; "
            f"chars {query.get('char_start')}-{query.get('char_end')}"
        )
        lines.append(
            f"   signals: distinctive={signals.get('distinctive_words')}, "
            f"rare={signals.get('rare_words')}, "
            f"claim_cue={signals.get('claim_cue')}, "
            f"paragraph_lead={signals.get('paragraph_lead')}"
        )
        if query.get("context"):
            lines.append(f"   context: {query.get('context')}")
    warnings = result.get("warnings") or []
    if warnings:
        lines.append("")
        lines.append("Warnings:")
        for warning in warnings:
            lines.append(f"- {warning}")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def _load_text_file(path_text: str) -> str:
    path = Path(path_text)
    try:
        if not path.is_file():
            raise ValueError(f"file not found or not a regular file: {path_text}")
        size = path.stat().st_size
        if size > MAX_INPUT_BYTES:
            raise ValueError(
                f"{path_text} is {size} bytes, above the per-input limit of "
                f"{MAX_INPUT_BYTES} bytes"
            )
        data = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"cannot read {path_text}: {exc}") from exc
    if data.startswith(b"%PDF-"):
        raise ValueError(
            f"{path_text} looks like a PDF file (%PDF- header). Convert it to "
            "text or Markdown first; this script is offline and does not extract "
            "PDF content."
        )
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    _validate_text(text, path_text)
    return text


def _emit_json_or_text(result: dict, output_format: str, renderer) -> None:
    if output_format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(renderer(result))


def _run_match(args) -> int:
    if len(args.source) > MAX_SOURCES:
        raise ValueError(
            f"too many sources: {len(args.source)} supplied, maximum is {MAX_SOURCES}"
        )
    draft_text = _load_text_file(args.draft)
    sources = []
    for source_path in args.source:
        sources.append(
            {"name": Path(source_path).name, "text": _load_text_file(source_path)}
        )
    result = check_overlap(
        draft_text,
        sources,
        shingle_size=args.shingle_size,
        window=args.window,
        min_match=args.min_match,
    )
    result["draft"]["label"] = Path(args.draft).name
    _emit_json_or_text(result, args.format, render_match_text)
    if args.fail_on_matches and result["count"] > 0:
        return 1
    return 0


def _run_query_pack(args) -> int:
    draft_text = _load_text_file(args.draft)
    result = build_query_pack(
        draft_text,
        limit=args.limit,
        min_words=args.min_words,
        max_words=args.max_words,
    )
    result["draft"]["label"] = Path(args.draft).name
    _emit_json_or_text(result, args.format, render_query_text)
    if args.fail_on_empty and result["count"] == 0:
        return 1
    return 0


def _run_ingest(args) -> int:
    raw = _load_text_file(args.findings)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"findings file is not valid JSON: {exc}") from exc
    if isinstance(payload, dict) and isinstance(payload.get("findings"), list):
        findings = payload["findings"]
    elif isinstance(payload, list):
        findings = payload
    else:
        raise ValueError(
            "findings file must contain a JSON list of finding objects or an "
            "object with a findings list"
        )
    result = ingest_web_findings(findings, draft_name=args.draft_name)
    _emit_json_or_text(result, args.format, render_ingest_text)
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="similarity.py",
        description=(
            "Offline similarity pre-check, query pack, and web finding ingest "
            "for Humanise. No network access."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    match = sub.add_parser(
        "match",
        help="Compare a draft with supplied local source files, offline.",
    )
    match.add_argument("--draft", required=True, help="Draft file to check.")
    match.add_argument(
        "--source",
        action="extend",
        nargs="+",
        required=True,
        help="Source file (repeat the flag or list files after one flag).",
    )
    match.add_argument("--shingle-size", type=int, default=5)
    match.add_argument("--window", type=int, default=4)
    match.add_argument("--min-match", type=int, default=8)
    match.add_argument("--format", choices=("text", "json"), default="text")
    match.add_argument("--fail-on-matches", action="store_true")
    match.set_defaults(handler=_run_match)

    query = sub.add_parser(
        "query-pack",
        help="Build quoted body-prose queries to run elsewhere.",
    )
    query.add_argument("--draft", required=True, help="Draft file to inspect.")
    query.add_argument("--limit", type=int, default=12)
    query.add_argument("--min-words", type=int, default=8)
    query.add_argument("--max-words", type=int, default=12)
    query.add_argument("--format", choices=("text", "json"), default="text")
    query.add_argument("--fail-on-empty", action="store_true")
    query.set_defaults(handler=_run_query_pack)

    ingest = sub.add_parser(
        "ingest",
        help="Format user or agent supplied web findings.",
    )
    ingest.add_argument("--findings", required=True, help="JSON findings file.")
    ingest.add_argument("--draft-name", default="draft")
    ingest.add_argument("--format", choices=("text", "json"), default="text")
    ingest.set_defaults(handler=_run_ingest)
    return parser


def main(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (OSError, ValueError) as exc:
        print(f"similarity.py: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
