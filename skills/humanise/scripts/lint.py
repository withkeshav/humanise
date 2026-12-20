#!/usr/bin/env python3
"""Countable prose checks for the humanise skill.

Usage:
    python lint.py FILE [FILE ...] [--json] [--fail-on-findings]

This is NOT an AI-detector score. It reports countable patterns worth a look:
em dashes, stock words, connectors, negative parallelism, trailing "-ing"
clauses, placeholders, sentence rhythm, paragraph rhythm, and repeated openers.

Skipped on purpose: fenced code, inline code, URLs, blockquote lines, tables,
bullet and numbered list items, headings (for rhythm), text after a
References/Bibliography/Works Cited heading, and text inside straight double
quotation marks (for word-level checks). No third-party packages required.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Word and phrase lists
# --------------------------------------------------------------------------

STOCK_WORDS = {
    "delve": "examine, look at",
    "delves": "examines, looks at",
    "delving": "examining, looking at",
    "pivotal": "key, central (or say why)",
    "crucial": "important (or show why)",
    "landscape": "field, area (or name what you mean)",
    "realm": "area, field",
    "tapestry": "mix, combination (or cut)",
    "underscore": "show, stress",
    "underscores": "shows, stresses",
    "underscoring": "showing, stressing",
    "leverage": "use",
    "leveraging": "using",
    "robust": "strong, reliable",
    "seamless": "smooth, easy",
    "holistic": "complete, whole",
    "multifaceted": "complex, many-sided",
    "navigate": "handle, work through",
    "foster": "build, encourage",
    "fostering": "building, encouraging",
    "testament": "sign, proof (or cut)",
    "intricate": "detailed, complex",
    "ever-evolving": "changing",
    "game-changer": "say what changed",
    "unlock": "enable (or say what it does)",
    "unlocking": "enabling",
    "harness": "use",
    "empower": "let, help",
    "empowering": "letting, helping",
    "streamline": "simplify",
    "elevate": "raise, improve",
    "vibrant": "lively, active",
    "meticulous": "careful",
    "showcase": "show",
    "comprehensive": "complete, thorough",
    "transformative": "far-reaching (or show the change)",
    "groundbreaking": "new (or say what is new)",
    "cutting-edge": "new, current (or name the capability)",
    "paradigm": "model, pattern",
    "synergy": "cooperation (or cut)",
    "myriad": "many",
    "plethora": "many, plenty",
    "utilize": "use",
    "utilizes": "uses",
    "utilizing": "using",
    "facilitate": "help, make easier",
    "embark": "start",
    "galvanize": "prompt, stir",
    "paramount": "most important",
    "indelible": "lasting (or cut)",
    "cornerstone": "basis, foundation",
}

STOCK_PHRASES = {
    "in today's rapidly evolving": "cut; start with the subject",
    "in today's fast-paced world": "cut; start with the subject",
    "in today's world": "cut; start with the subject",
    "in the realm of": "in, within",
    "it is important to note": "cut; state the point",
    "it is worth noting": "cut; state the point",
    "it's worth noting": "cut; state the point",
    "it is important to remember": "cut; state the point",
    "at its core": "cut; state the claim",
    "at the end of the day": "cut",
    "serves as a testament": "shows, is evidence of",
    "stands as a testament": "shows, is evidence of",
    "plays a vital role": "say what it does",
    "plays a crucial role": "say what it does",
    "pivotal role": "key part (or say what it does)",
    "critical importance": "importance (or show why)",
    "nestled in the heart of": "is in, is located in",
    "in the heart of": "in, in central",
    "must-visit": "say what the reader will find",
    "valuable insights": "what was learned",
    "a wide range of": "many, various (or be specific)",
    "a myriad of": "many",
    "a plethora of": "many",
}

CONNECTORS = {
    "firstly": "cut; let the order speak",
    "secondly": "cut; let the order speak",
    "thirdly": "cut; let the order speak",
    "moreover": "cut, or use also / and",
    "furthermore": "cut, or use also / and",
    "additionally": "cut, or use also / and",
    "in addition": "cut, or use also / and",
    "in conclusion": "cut; end on the last real point",
    "in summary": "cut; end on the last real point",
    "to summarize": "cut; end on the last real point",
    "to summarise": "cut; end on the last real point",
    "as previously mentioned": "cut; do not repeat it",
    "as mentioned earlier": "cut; do not repeat it",
    "let's dive in": "cut; just start",
    "let's explore": "cut; just start",
    "let's break this down": "cut; just start",
    "here's the thing": "cut; just say it",
    "it is clear that": "cut; assert directly",
    "notably": "cut (or keep once, if the sample uses it)",
    "interestingly": "cut (or keep once, if the sample uses it)",
}

TRAILING_ING = re.compile(
    r",\s+("
    r"highlighting|underscoring|reflecting|showcasing|emphasi[sz]ing|illustrating|"
    r"demonstrating|signall?ing|reinforcing|symboli[sz]ing|confirming|suggesting|"
    r"indicating|revealing|underlining|cementing|solidifying|ensuring|"
    r"positioning"
    r")\b[^.!?\n]{0,50}",
    re.IGNORECASE,
)

NEG_PATTERNS = [
    (
        "not just / not only ... but",
        re.compile(r"\bnot\s+(?:just|only)\b[^.!?\n]{0,80}\bbut\b", re.IGNORECASE),
    ),
    (
        "it's not X, it's Y",
        re.compile(
            r"\b(?:it'?s|it is|that'?s|this is)\s+not\s+(?:just\s+|only\s+|about\s+)?"
            r"[^.!?\n]{1,60}?(?:[.;,]\s*|\s+)(?:it'?s|it is|that'?s|they'?re|they are)\b",
            re.IGNORECASE,
        ),
    ),
    ("it's not about X", re.compile(r"\b(?:it'?s|that'?s|this is)\s+not\s+about\b", re.IGNORECASE)),
    ("rather than simply / just", re.compile(r"\brather\s+than\s+(?:simply|just|merely)\b", re.IGNORECASE)),
    ("less X, more Y", re.compile(r"\bless\s+\w+[^.!?\n]{0,25},\s*more\s+\w+", re.IGNORECASE)),
]

PLACEHOLDER_PATTERNS = [
    ("[CITATION NEEDED]", re.compile(r"\[CITATION NEEDED\b[^\]]*\]", re.IGNORECASE)),
    ("[UNVERIFIED]", re.compile(r"\[UNVERIFIED\b[^\]]*\]", re.IGNORECASE)),
]

# --------------------------------------------------------------------------
# Preprocessing
# --------------------------------------------------------------------------

FENCE_RE = re.compile(r"^\s*(```|~~~)")
REF_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(references|bibliography|works cited|reference list|works cited page)\s*:?\s*$",
    re.IGNORECASE,
)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s)>\]]+", re.IGNORECASE)
QUOTE_RE = re.compile(r'"[^"\n]*"')
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
HEADING_RE = re.compile(r"^\s*#{1,6}\s*")
HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
ABBREV_RE = re.compile(
    r"\b(e\.g|i\.e|et al|etc|vs|Dr|Mr|Mrs|Ms|Prof|St|Fig|No|Vol|pp|p|cf|approx|Inc|Ltd|Co|Jr|Sr)\.",
    re.IGNORECASE,
)
SENTENCE_END_RE = re.compile(r"[.!?]+[\"')\]]*(?=\s|$)")
WORD_RE = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*", re.UNICODE)


def _blank(text: str) -> str:
    return "".join("\n" if ch == "\n" else " " for ch in text)


def prepare_lines(raw: str):
    """Return (raw_lines, prose_lines, quoted_masked_lines).

    prose_lines: code, URLs, blockquote lines, and reference sections blanked.
    quoted_masked_lines: prose_lines with text inside straight double quotes
    blanked as well (for word-level checks).
    """
    raw_lines = raw.splitlines()
    prose_lines: list[str] = []
    qm_lines: list[str] = []
    in_fence = False
    in_refs = False

    for line in raw_lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            prose_lines.append("")
            qm_lines.append("")
            continue
        if in_fence:
            prose_lines.append("")
            qm_lines.append("")
            continue
        stripped = line.strip()
        if not in_refs and REF_HEADING_RE.match(stripped):
            in_refs = True
        if in_refs:
            prose_lines.append("")
            qm_lines.append("")
            continue
        if stripped.startswith(">"):
            prose_lines.append("")
            qm_lines.append("")
            continue
        masked = INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), line)
        masked = URL_RE.sub(lambda m: " " * len(m.group(0)), masked)
        prose_lines.append(masked)
        qm_lines.append(QUOTE_RE.sub(lambda m: " " * len(m.group(0)), masked))

    return raw_lines, prose_lines, qm_lines


def build_paragraphs(prose_lines: list[str]) -> list[str]:
    """Prose paragraphs only: no headings, tables, rules, list items."""
    paragraphs: list[str] = []
    cur: list[str] = []

    def flush() -> None:
        if cur:
            paragraphs.append(" ".join(cur))
            cur.clear()

    for line in prose_lines:
        s = line.strip()
        if not s or HEADING_RE.match(s) or s.startswith("|") or HR_RE.match(s):
            flush()
            continue
        if LIST_RE.match(s):
            flush()
            continue
        cur.append(s)
    flush()
    return [p for p in paragraphs if WORD_RE.search(p)]


def split_sentences(paragraph: str) -> list[str]:
    protected = ABBREV_RE.sub(lambda m: m.group(1) + "\x01", paragraph)
    protected = re.sub(r"(\d)\.(\d)", "\\1\x01\\2", protected)
    sentences: list[str] = []
    start = 0
    for m in SENTENCE_END_RE.finditer(protected):
        piece = protected[start : m.end()].strip()
        if piece:
            sentences.append(piece)
        start = m.end()
    tail = protected[start:].strip()
    if tail:
        sentences.append(tail)
    return [s.replace("\x01", ".") for s in sentences if WORD_RE.search(s)]


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------


def _iter_matches(lines: list[str], pattern: re.Pattern, word_boundary: bool = True):
    """Yield (line_no, matched_text) for a compiled pattern across lines."""
    for idx, line in enumerate(lines, 1):
        if not line.strip():
            continue
        for m in pattern.finditer(line):
            yield idx, m.group(0), m.start(), m.end()


def analyse(raw: str, source: str = "<text>") -> dict:
    raw_lines, prose_lines, qm_lines = prepare_lines(raw)
    paragraphs = build_paragraphs(prose_lines)
    sentences: list[dict] = []
    for p in paragraphs:
        for s in split_sentences(p):
            words = count_words(s)
            if words == 0:
                continue
            clean = re.sub(r"[*_`#]", "", s).strip()
            sentences.append(
                {
                    "text": clean,
                    "words": words,
                    "first_words": " ".join(WORD_RE.findall(clean)[:6]),
                }
            )

    result: dict = {
        "source": source,
        "words": sum(count_words(line) for line in prose_lines),
        "sentence_count": len(sentences),
        "paragraph_count": len(paragraphs),
        "em_dashes": [],
        "curly_quotes": 0,
        "stock_words": [],
        "stock_phrases": [],
        "connectors": [],
        "negative_parallelism": [],
        "trailing_ing": [],
        "placeholders": [],
        "sentence_stats": {},
        "paragraph_stats": {},
        "repeated_openers": [],
        "anaphora_runs": [],
        "uniform_sentence_runs": [],
        "uniform_paragraph_runs": [],
        "findings": [],
    }

    # --- em dashes and curly quotes (raw, outside code fences / references) ---
    in_fence = False
    for idx, (raw_line, qm_line) in enumerate(zip(raw_lines, qm_lines), 1):
        if FENCE_RE.match(raw_line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for ch in "—":
            count = qm_line.count(ch)
            if count:
                result["em_dashes"].append(
                    {"line": idx, "count": count, "text": raw_line.strip()[:120]}
                )
        for m in re.finditer(r"(?<=\s)--(?=\s)", qm_line):
            result["em_dashes"].append(
                {"line": idx, "count": 1, "text": raw_line.strip()[:120], "note": "spaced double hyphen"}
            )
        result["curly_quotes"] += sum(raw_line.count(c) for c in "“”‘’")

    # --- word-level scans on quote-masked lines, with span de-duplication ---
    used_spans: dict[int, list[tuple[int, int]]] = {}

    def overlaps(line_no: int, start: int, end: int) -> bool:
        for a, b in used_spans.get(line_no, []):
            if start < b and a < end:
                return True
        return False

    def claim(line_no: int, start: int, end: int) -> None:
        used_spans.setdefault(line_no, []).append((start, end))

    # connectors first
    conn_regex = {
        phrase: re.compile(r"(?<![A-Za-z])" + re.escape(phrase) + r"(?![A-Za-z])", re.IGNORECASE)
        for phrase in CONNECTORS
    }
    for phrase, pattern in conn_regex.items():
        for line_no, text, start, end in _iter_matches(qm_lines, pattern):
            if overlaps(line_no, start, end):
                continue
            claim(line_no, start, end)
            result["connectors"].append(
                {"line": line_no, "text": text, "hint": CONNECTORS[phrase]}
            )

    # multiword stock phrases
    phrase_regex = {
        phrase: re.compile(r"(?<![A-Za-z])" + re.escape(phrase) + r"(?![A-Za-z])", re.IGNORECASE)
        for phrase in STOCK_PHRASES
    }
    for phrase, pattern in phrase_regex.items():
        for line_no, text, start, end in _iter_matches(qm_lines, pattern):
            if overlaps(line_no, start, end):
                continue
            claim(line_no, start, end)
            result["stock_phrases"].append(
                {"line": line_no, "text": text, "hint": STOCK_PHRASES[phrase]}
            )

    # single-word stock vocabulary
    for word, hint in STOCK_WORDS.items():
        pattern = re.compile(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", re.IGNORECASE)
        for line_no, text, start, end in _iter_matches(qm_lines, pattern):
            if overlaps(line_no, start, end):
                continue
            claim(line_no, start, end)
            result["stock_words"].append({"line": line_no, "text": text, "hint": hint})

    # negative parallelism
    for label, pattern in NEG_PATTERNS:
        for line_no, text, start, end in _iter_matches(qm_lines, pattern):
            if overlaps(line_no, start, end):
                continue
            claim(line_no, start, end)
            result["negative_parallelism"].append(
                {"line": line_no, "text": text.strip(), "label": label}
            )

    # trailing -ing clauses (reported even when the participle is also a stock
    # word, because the clause and the word are two different problems)
    for line_no, text, start, end in _iter_matches(qm_lines, TRAILING_ING):
        result["trailing_ing"].append({"line": line_no, "text": text.strip()})

    # placeholders (raw text, outside code fences)
    in_fence = False
    for idx, raw_line in enumerate(raw_lines, 1):
        if FENCE_RE.match(raw_line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for label, pattern in PLACEHOLDER_PATTERNS:
            for m in pattern.finditer(raw_line):
                result["placeholders"].append({"line": idx, "label": label, "text": m.group(0)})

    # --- sentence rhythm statistics ---
    lengths = [s["words"] for s in sentences]
    if sentences:
        stats = {
            "min": min(lengths),
            "max": max(lengths),
            "mean": round(statistics.mean(lengths), 1),
            "median": statistics.median(lengths),
            "stdev": round(statistics.pstdev(lengths), 1) if len(lengths) > 1 else 0.0,
            "middle_band_pct": round(100 * sum(1 for n in lengths if 10 <= n <= 20) / len(lengths), 1),
            "lengths": lengths,
        }
        result["sentence_stats"] = stats

        # runs of 3+ consecutive sentences within 5 words of each other
        i = 0
        while i < len(lengths):
            j = i + 1
            lo = hi = lengths[i]
            while j < len(lengths) and max(hi, lengths[j]) - min(lo, lengths[j]) <= 5:
                lo = min(lo, lengths[j])
                hi = max(hi, lengths[j])
                j += 1
            # Short sentences naturally sit within a few words of each other
            # ("Few stayed. Cost was not the barrier. Confidence was."). Only
            # flag a run when the sentences are also long enough to sound even.
            window = lengths[i:j]
            if j - i >= 3 and sum(window) / len(window) >= 8:
                result["uniform_sentence_runs"].append(
                    {
                        "lengths": window,
                        "first_words": [sentences[k]["first_words"] for k in range(i, j)],
                    }
                )
                i = j
            else:
                i += 1

        # repeated openers: first two words, lowercased
        opener_counts: dict[str, int] = {}
        for s in sentences:
            key = " ".join(s["first_words"].lower().split()[:2])
            if key:
                opener_counts[key] = opener_counts.get(key, 0) + 1
        repeated = sorted(
            ((k, v) for k, v in opener_counts.items() if v >= 2),
            key=lambda kv: (-kv[1], kv[0]),
        )
        result["repeated_openers"] = [{"opener": k, "count": v} for k, v in repeated[:8]]

        # consecutive same two-word opener (accidental anaphora, e.g. "The tool ..." x3)
        openers = [" ".join(s["first_words"].lower().split()[:2]) for s in sentences]
        i = 0
        while i < len(openers):
            j = i + 1
            while j < len(openers) and openers[j] == openers[i] and openers[i]:
                j += 1
            if j - i >= 2:
                result["anaphora_runs"].append({"word": openers[i], "count": j - i})
            i = j

    # --- paragraph rhythm ---
    para_counts = [count_words(p) for p in paragraphs]
    if para_counts:
        result["paragraph_stats"] = {
            "lengths": para_counts,
            "min": min(para_counts),
            "max": max(para_counts),
            "median": statistics.median(para_counts),
        }
        for i in range(len(para_counts) - 2):
            window = para_counts[i : i + 3]
            mean = sum(window) / 3
            if max(window) - min(window) <= max(5, 0.2 * mean):
                result["uniform_paragraph_runs"].append(
                    {"start_paragraph": i + 1, "lengths": window}
                )

    # --- findings summary ---
    f = result["findings"]

    def add(level: str, message: str) -> None:
        f.append({"level": level, "message": message})

    if result["em_dashes"]:
        add("warn", f"Em dashes: {sum(d['count'] for d in result['em_dashes'])}. Replace with commas, colons, parentheses, or split the sentence.")
    if result["stock_words"] or result["stock_phrases"]:
        add("warn", f"Stock vocabulary: {len(result['stock_words']) + len(result['stock_phrases'])} hit(s).")
    if result["connectors"]:
        add("warn", f"Connectors and filler openers: {len(result['connectors'])} hit(s).")
    if result["negative_parallelism"]:
        add("warn", f"Negative parallelism: {len(result['negative_parallelism'])} hit(s).")
    if result["trailing_ing"]:
        add("warn", f"Trailing -ing clauses: {len(result['trailing_ing'])} hit(s).")
    if result["uniform_sentence_runs"]:
        add("warn", f"{len(result['uniform_sentence_runs'])} run(s) of 3+ consecutive sentences (8+ words on average) within 5 words of each other.")
    if result["uniform_paragraph_runs"]:
        add("warn", f"{len(result['uniform_paragraph_runs'])} run(s) of 3 consecutive paragraphs close in length.")
    if len(sentences) >= 6 and result["sentence_stats"].get("middle_band_pct", 0) >= 60:
        add("warn", f"{result['sentence_stats']['middle_band_pct']}% of sentences sit in the 10 to 20 word band.")
    if result["placeholders"]:
        add("info", f"Placeholders: {len(result['placeholders'])} to resolve before returning.")
    if result["curly_quotes"]:
        add("info", f"Curly quotes: {result['curly_quotes']}. Format convention only; not a fault on its own.")
    return result


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------


def render_text(r: dict) -> str:
    out: list[str] = []
    out.append(f"=== humanise lint: {r['source']} ===")
    out.append(
        f"Words (prose): {r['words']} | Sentences: {r['sentence_count']} | Paragraphs: {r['paragraph_count']}"
    )
    out.append("")
    out.append("RHYTHM (heuristic: similar-length runs need 3+ sentences, 8+ words on average)")
    ss = r["sentence_stats"]
    if ss:
        out.append(
            f"  Sentence lengths: min {ss['min']}, median {ss['median']}, max {ss['max']}, "
            f"mean {ss['mean']}, stdev {ss['stdev']}"
        )
        out.append(f"  In the 10 to 20 word band: {ss['middle_band_pct']}% of sentences")
        if r["uniform_sentence_runs"]:
            for run in r["uniform_sentence_runs"]:
                lens = ", ".join(str(x) for x in run["lengths"])
                opener = run["first_words"][0]
                tail = "..." if len(opener) > 46 else ""
                out.append(f"  [!] {len(run['lengths'])} similar-length sentences in a row ({lens}), starting \"{opener[:46]}{tail}\"")
    ps = r["paragraph_stats"]
    if ps:
        shown = ps["lengths"] if len(ps["lengths"]) <= 24 else ps["lengths"][:24] + ["..."]
        out.append(f"  Paragraph word counts: {', '.join(str(x) for x in shown)}")
        for run in r["uniform_paragraph_runs"]:
            lens = ", ".join(str(x) for x in run["lengths"])
            out.append(f"  [!] Paragraphs {run['start_paragraph']} to {run['start_paragraph'] + 2} are close in length ({lens})")
    if r["repeated_openers"]:
        items = ", ".join(f"\"{o['opener']}\" x{o['count']}" for o in r["repeated_openers"][:5])
        out.append(f"  Repeated two-word openers: {items}")
    if r["anaphora_runs"]:
        items = ", ".join(f"\"{a['word']}\" x{a['count']}" for a in r["anaphora_runs"][:5])
        out.append(f"  Consecutive sentences starting with the same word: {items}")

    out.append("")
    out.append("WORD CHOICE AND PUNCTUATION")
    dash_total = sum(d["count"] for d in r["em_dashes"])
    if r["em_dashes"]:
        lines = ", ".join(str(d["line"]) for d in r["em_dashes"])
        out.append(f"  [!] Em dashes: {dash_total} (line {lines}). Use commas, colons, parentheses, or split the sentence.")
    else:
        out.append("  Em dashes: 0")
    if r["stock_words"] or r["stock_phrases"]:
        out.append(f"  [!] Stock vocabulary: {len(r['stock_words']) + len(r['stock_phrases'])} hit(s)")
        for hit in r["stock_words"] + r["stock_phrases"]:
            out.append(f"      line {hit['line']}: {hit['text']} -> {hit['hint']}")
    else:
        out.append("  Stock vocabulary: 0")
    if r["connectors"]:
        out.append(f"  [!] Connectors and filler: {len(r['connectors'])} hit(s)")
        for hit in r["connectors"]:
            out.append(f"      line {hit['line']}: {hit['text']} -> {hit['hint']}")
    else:
        out.append("  Connectors and filler: 0")
    if r["negative_parallelism"]:
        out.append(f"  [!] Negative parallelism: {len(r['negative_parallelism'])} hit(s)")
        for hit in r["negative_parallelism"]:
            snippet = hit["text"] if len(hit["text"]) <= 90 else hit["text"][:90] + "..."
            out.append(f"      line {hit['line']}: \"{snippet}\"")
    else:
        out.append("  Negative parallelism: 0")
    if r["trailing_ing"]:
        out.append(f"  [!] Trailing -ing clauses: {len(r['trailing_ing'])} hit(s)")
        for hit in r["trailing_ing"]:
            snippet = hit["text"] if len(hit["text"]) <= 80 else hit["text"][:80] + "..."
            out.append(f"      line {hit['line']}: \"{snippet}\"")
    else:
        out.append("  Trailing -ing clauses: 0")
    out.append(f"  Curly quotes: {r['curly_quotes']} (format convention only)")

    out.append("")
    out.append("PLACEHOLDERS")
    if r["placeholders"]:
        for p in r["placeholders"]:
            out.append(f"  line {p['line']}: {p['text']}")
    else:
        out.append("  None")

    out.append("")
    if r["findings"]:
        out.append(
            f"Summary: {sum(1 for x in r['findings'] if x['level'] == 'warn')} type(s) of countable finding to review in context."
        )
    else:
        out.append("Summary: no countable findings.")
    out.append("This is not an AI-detector score. Review each hit in context; single hits are often fine.")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Countable prose checks for the humanise skill (not an AI-detector score)."
    )
    parser.add_argument("files", nargs="+", help="Text or Markdown file(s) to check")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of text")
    parser.add_argument(
        "--fail-on-findings",
        action="store_true",
        help="Exit with code 1 if any warning-level finding is present",
    )
    args = parser.parse_args(argv)

    exit_code = 0
    results = []
    for name in args.files:
        path = Path(name)
        if not path.is_file():
            print(f"lint.py: file not found: {name}", file=sys.stderr)
            return 2
        try:
            raw = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            raw = path.read_text(encoding="cp1252", errors="replace")
        r = analyse(raw, source=str(path))
        results.append(r)
        if args.fail_on_findings and any(f["level"] == "warn" for f in r["findings"]):
            exit_code = 1

    if args.json:
        print(json.dumps(results if len(results) > 1 else results[0], indent=2, ensure_ascii=False))
    else:
        for i, r in enumerate(results):
            if i:
                print()
            print(render_text(r))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
