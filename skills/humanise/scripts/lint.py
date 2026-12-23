#!/usr/bin/env python3
"""Countable prose checks for the humanise skill.

Usage:
    python lint.py FILE [FILE ...] [--json] [--fail-on-findings]
    python lint.py AFTER --before BEFORE [--allow-term WORD ...]
    python lint.py AFTER --locked-diff BEFORE [--allow-term WORD ...]
    python lint.py --before BEFORE --after AFTER [--allow-term WORD ...]
    python lint.py FILE --format sarif
    python lint.py FILE --config .humaniserc.json

This is NOT an AI-detector score. It reports countable patterns worth a look:
em dashes, stock words, connectors, negative parallelism, trailing "-ing"
clauses, placeholders, sentence rhythm, paragraph rhythm, and repeated openers.

With --before (or the older --locked-diff alias), it also compares locked
tokens between BEFORE and AFTER: numbers, dates, units, citations, quotes,
URLs, code spans and blocks, negations, and modal verbs. A second comparison
binds each locked token to its nearby words, so a value that keeps its spelling
but moves next to a different claim, or a citation or quote that changes its
attachment, is reported for review. The check is deterministic and heuristic,
not a proof of meaning.

A project allowlist at .humanise-allow (one literal stock word or phrase per
line, # for comments) silences matching checks. The linter warns on stderr
when it loads one; --no-allowlist ignores it; --allowlist FILE selects another.
A project config at .humaniserc.json (or an optional VOICE.md rule) can set
em_dash to ban, cap, or allow; --config FILE and --no-config override discovery.

Skipped on purpose: fenced code, inline code, URLs, blockquote lines, tables,
bullet and numbered list items, headings (for rhythm), text after a
References/Bibliography/Works Cited heading, and text inside straight double
quotation marks (for word-level checks). No third-party packages required.
"""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter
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
    "delved": "examined, looked at",
    "delves": "examines, looks at",
    "leverages": "uses",
    "leveraged": "used",
    "underscored": "showed, stressed",
    "showcases": "shows",
    "showcased": "showed",
    "fosters": "builds, encourages",
    "fostered": "built, encouraged",
    "navigates": "handles, works through",
    "navigated": "handled, worked through",
    "harnessed": "used",
    "empowers": "lets, helps",
    "empowered": "enabled, helped",
    "streamlines": "simplifies",
    "streamlined": "simplified",
    "elevates": "raises, improves",
    "elevated": "raised, improved",
    "unlocks": "enables",
    "unlocked": "enabled",
    "utilized": "used",
    "utilised": "used",
    "utilises": "uses",
    "utilising": "using",
    "facilitated": "helped, made easier",
    "facilitates": "helps, makes easier",
    "embarked": "started",
    "embarks": "starts",
    "galvanized": "prompted, stirred",
    "galvanised": "prompted, stirred",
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
    ("[LEGAL REVIEW NEEDED]", re.compile(r"\[LEGAL REVIEW NEEDED\b[^\]]*\]", re.IGNORECASE)),
    ("[FINANCE REVIEW NEEDED]", re.compile(r"\[FINANCE REVIEW NEEDED\b[^\]]*\]", re.IGNORECASE)),
    ("[NAME TO CONFIRM]", re.compile(r"\[NAME TO CONFIRM\b[^\]]*\]", re.IGNORECASE)),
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
QUOTE_RE = re.compile(r'"[^"\n]*"|“[^”\n]*”|‘[^’\n]*’')
ZERO_WIDTH_RE = re.compile(r"[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")
EM_DASH_CHARS = "\u2014\u2015\u2e3a\u2e3b\ufe58\ufe31"
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
HEADING_RE = re.compile(r"^\s*#{1,6}\s*")
HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
ABBREV_RE = re.compile(
    r"\b(e\.g|i\.e|et al|etc|vs|Dr|Mr|Mrs|Ms|Prof|St|Fig|No|Vol|pp|p|cf|approx|Inc|Ltd|Co|Jr|Sr)\.",
    re.IGNORECASE,
)
SENTENCE_END_RE = re.compile(r"[.!?]+[\"')\]]*(?=\s|$)")
WORD_RE = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*", re.UNICODE)

LOCKED_TOKEN_CATEGORIES = (
    "code", "quote", "url", "citation", "date", "unit", "number", "negation", "modal",
)
INLINE_CODE_TOKEN_RE = re.compile(r"`([^`\n]+)`")
LOCKED_QUOTE_RE = re.compile(r'"([^"\n]+)"|“([^”\n]+)”|‘([^’\n]+)’')
CITATION_RE = re.compile(
    r"\([^()\n]*\b(?:19|20)\d{2}[a-z]?\b[^()\n]*\)"
    r"|\b[A-Z][A-Za-z'’\-]+(?:\s+et al\.)?\s+\((?:19|20)\d{2}[a-z]?\)"
    r"|\[\d+(?:\s*[-,]\s*\d+)*\]"
    r"|\[[^\]\n]*\b(?:19|20)\d{2}[a-z]?\b[^\]\n]*\]"
)
DATE_RE = re.compile(
    r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b"
    r"|\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b"
    r"|\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b"
    r"|\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}\b"
    r"|\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b",
    re.IGNORECASE,
)
UNIT_PATTERN = (
    r"(?:%|percent\b|percentage points?\b|per\s+cent\b|"
    r"kg\b|mg\b|µg\b|g\b|km\b|cm\b|mm\b|ml\b|l\b|litres?\b|liters?\b|"
    r"metres?\b|meters?\b|miles?\b|feet\b|foot\b|inches?\b|yards?\b|"
    r"acres?\b|hectares?\b|grams?\b|kilograms?\b|milligrams?\b|micrograms?\b|"
    r"ounces?\b|pounds?\b|tonnes?\b|tons?\b|degrees?\b|bytes?\b|"
    r"GB\b|MB\b|KB\b|TB\b|ms\b|mins?\b|minutes?\b|secs?\b|seconds?\b|"
    r"hrs?\b|hours?\b|days?\b|weeks?\b|months?\b|years?\b|"
    r"USD\b|EUR\b|GBP\b|INR\b|rupees?\b|dollars?\b|euros?\b|"
    r"million\b|billion\b|trillion\b|thousand\b|lakhs?\b|crores?\b|bn\b|mn\b|"
    r"m\b|s\b|h\b)"
)
NUMBER_WORD_PATTERN = (
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|"
    r"forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|trillion|dozen)"
)
UNIT_SUFFIX_RE = re.compile(r"(?<=\d)(?:\s*)" + UNIT_PATTERN, re.IGNORECASE)
UNIT_PREFIX_RE = re.compile(
    r"(?:\$|€|£|₹|Rs\.?|\b(?:USD|EUR|GBP|INR|CHF|JPY|AUD|CAD|CNY)\b)\s*(?=\d)",
    re.IGNORECASE,
)
WORD_UNIT_RE = re.compile(
    r"\b" + NUMBER_WORD_PATTERN + r"(?:[-\s]+" + NUMBER_WORD_PATTERN + r")*\s+" + UNIT_PATTERN,
    re.IGNORECASE,
)
NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_])[+-]?(?:\d{1,2}(?:,\d{2})*,\d{3}(?:,\d{3})*|\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)*(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_])[+-]?\.\d+(?![A-Za-z0-9_])"
)
NUMBER_WORD_RE = re.compile(
    r"(?<![A-Za-z0-9_])" + NUMBER_WORD_PATTERN + r"(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
# Meaning carriers that style edits must not silently add, drop, or move.
# Extracted after dates, URLs, citations, quotes, and code are masked.
NEGATION_RE = re.compile(
    r"(?<![A-Za-z’'])(?:"
    r"not|no|never|none|neither|nor|without|cannot|nobody|nothing|nowhere|unable|impossible|absent|invalid|void|"
    r"can['’]t|isn['’]t|aren['’]t|wasn['’]t|weren['’]t|"
    r"don['’]t|doesn['’]t|didn['’]t|won['’]t|wouldn['’]t|shouldn['’]t|couldn['’]t|mustn['’]t|needn['’]t|"
    r"oughtn['’]t|mightn['’]t|shan['’]t|ain['’]t|daren['’]t|haven['’]t|hasn['’]t|hadn['’]t|"
    r"fail(?:s|ed|ing)?\s+to|refus(?:e|es|ed|ing)\s+to|forbid(?:s|den|ding)?|"
    r"prohibit(?:s|ed|ing)?|den(?:y|ies|ied|ying)|disallow(?:s|ed|ing)?|"
    r"prevent(?:s|ed|ing)?|omit(?:s|ted|ting)?|exclud(?:e|es|ed|ing)|free\s+(?:from|of)|"
    r"hardly|barely|scarcely|only|unless|except|excepting|lack(?:s|ed|ing)?"
    r")(?![A-Za-z’'])",
    re.IGNORECASE,
)
MODAL_RE = re.compile(
    r"(?<![A-Za-z’'])(?:shall|should|must|may|might|can|could|will|would|ought)(?![A-Za-z’'])",
    re.IGNORECASE,
)

CONTEXT_BOUNDARY_CHARS = ".!?;:\n"
CONTEXT_STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "also", "am", "an", "and",
    "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being", "below",
    "between", "both", "but", "by", "can", "can't", "cannot", "could", "couldn't", "did",
    "didn't", "do", "does", "doesn't", "doing", "don't", "down", "during", "each", "few",
    "for", "from", "further", "had", "hadn't", "has", "hasn't", "have", "haven't", "having",
    "he", "her", "here", "hers", "herself", "him", "himself", "his", "how", "i", "if", "in",
    "into", "is", "isn't", "it", "its", "itself", "just", "may", "me", "might", "more",
    "most", "must", "my", "myself", "no", "nor", "not", "now", "of", "off", "on", "once",
    "only", "or", "other", "our", "ours", "ourselves", "out", "over", "own", "same", "shall",
    "she", "should", "shouldn't", "so", "some", "such", "than", "that", "the", "their",
    "theirs", "them", "themselves", "then", "there", "these", "they", "this", "those",
    "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "were",
    "weren't", "what", "when", "where", "which", "while", "who", "whom", "why", "will",
    "with", "won't", "would", "wouldn't", "you", "your", "yours", "yourself", "yourselves",
    # Reporting verbs are weak anchors: keep attribution bound to the named source.
    "say", "says", "said", "tell", "tells", "told", "ask", "asks", "asked", "write", "writes",
    "wrote", "written", "state", "states", "stated", "report", "reports", "reported",
    "note", "notes", "noted", "according", "describe", "describes", "described",
}
CONTEXT_WORD_RE = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", re.UNICODE)
ALLOWLIST_FILENAME = ".humanise-allow"
ALLOWLIST_MAX_BYTES = 256_000
RC_FILENAME = ".humaniserc.json"
VOICE_FILENAME = "VOICE.md"
EM_DASH_MODES = ("ban", "cap", "allow")
LINT_PROFILES = ("general", "academic", "methods", "social", "legal", "technical", "copywriting", "website")
COPY_PROFILES = ("copywriting", "website")
COPY_HYPE_TERMS = (
    "revolutionary", "game-changing", "game changer", "seamless", "seamlessly", "cutting-edge",
    "next-generation", "world-class", "best-in-class", "state-of-the-art", "disruptive", "innovative",
    "synergy", "synergies", "ecosystem", "solution", "solutions", "leverage", "robust", "holistic",
    "multifaceted", "transformative", "empower", "empowering", "unlock", "supercharge", "elevate",
    "streamline", "scalable", "paradigm", "turnkey", "frictionless", "unparalleled", "unmatched",
    "industry-leading", "market-leading", "all-in-one", "effortless", "effortlessly",
)
COPY_WORDY_WRAPPERS = (
    ("in order to", "to"), ("at this point in time", "now"), ("due to the fact that", "because"),
    ("in the event that", "if"), ("prior to", "before"), ("subsequent to", "after"),
    ("with regard to", "about"), ("in relation to", "about"), ("a number of", "some or many"),
    ("utilize", "use"), ("utilise", "use"), ("utilization", "use"), ("facilitate", "help"),
    ("commence", "start"), ("endeavour", "try"), ("endeavor", "try"), ("make a decision", "decide"),
    ("provide an overview of", "summarise"),
)
COPY_NOMINALISATIONS = (
    "implementation", "optimization", "optimisation", "enablement", "empowerment", "transformation",
    "streamlining", "utilisation", "facilitation", "leveraging", "innovation", "scalability",
    "alignment", "ideation", "operationalization", "operationalisation",
)
COPY_VAGUE_BENEFIT_PATTERNS = (
    re.compile(r"\bsav(?:e|es|ing)\s+(?:you\s+)?(?:time|money)\b", re.IGNORECASE),
    re.compile(r"\b(?:boost|boosts|supercharge|unlock|maximize|maximise|transform|elevate)\s+(?:your\s+)?(?:business|productivity|growth|sales|revenue|potential|workflow|results|experience)\b", re.IGNORECASE),
    re.compile(r"\btake\s+your\s+[\w'-]+\s+to\s+the\s+next\s+level\b", re.IGNORECASE),
    re.compile(r"\b(?:helps?|allows?|enables?)\s+you\s+to\s+(?:save|grow|boost|increase|improve|achieve|unlock|transform|streamline)\b", re.IGNORECASE),
)
COPY_TRIAD_RE = re.compile(r"^\s*(?:#{1,6}\s*)?(?:[\w'-]+(?:\s+[\w'-]+){0,2}[.!]\s*){2}[\w'-]+(?:\s+[\w'-]+){0,2}[.!]?\s*$")
DEFAULT_CONFIG = {"em_dash": "ban", "em_dash_cap": 1, "profile": "general"}


def _normal_space(text: str) -> str:
    return " ".join(text.split())


def sarif_artifact_uri(source: str) -> str:
    """Return a relative, URI-encoded SARIF path without leaking absolute local paths."""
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


def _mask_spans(text: str, spans) -> str:
    chars = list(text)
    for start, end in spans:
        for i in range(start, end):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def _take_match_occurrences(
    text: str,
    pattern: re.Pattern,
    occurrences: list[dict],
    category: str,
    normaliser=_normal_space,
) -> str:
    spans = []
    for match in pattern.finditer(text):
        value = normaliser(match.group(0))
        if value:
            occurrences.append(
                {"category": category, "text": value, "start": match.start(), "end": match.end()}
            )
        spans.append(match.span())
    return _mask_spans(text, spans)


def _extract_locked_occurrences(raw: str, protected_terms=None) -> tuple[str, list[dict]]:
    """Return (plain text used for spans, locked token occurrences with start/end offsets)."""
    occurrences: list[dict] = []
    lines = raw.splitlines()
    non_code_lines: list[str] = []
    in_fence = False
    fence_marker = ""
    fence_buffer: list[str] = []
    plain_lines: list[str] = []

    for line in lines:
        if not in_fence:
            fence = FENCE_RE.match(line)
            if fence:
                in_fence = True
                fence_marker = fence.group(1)
                fence_buffer = []
                non_code_lines.append("")
                plain_lines.append("")
                continue
            line_start = len("\n".join(non_code_lines)) + (1 if non_code_lines else 0)
            masked_chars = list(line)
            for match in INLINE_CODE_TOKEN_RE.finditer(line):
                value = match.group(1)
                if value:
                    occurrences.append(
                        {
                            "category": "code",
                            "text": value,
                            "start": line_start + match.start(),
                            "end": line_start + match.end(),
                        }
                    )
                for i in range(match.start(), match.end()):
                    masked_chars[i] = " "
            masked_line = "".join(masked_chars)
            non_code_lines.append(masked_line)
            plain_lines.append(masked_line)
        else:
            non_code_lines.append("")
            plain_lines.append("")
            if line.strip().startswith(fence_marker):
                in_fence = False
                block = "\n".join(fence_buffer).strip("\n")
                if block:
                    occurrences.append({"category": "code", "text": block, "start": -1, "end": -1})
                fence_buffer = []
            else:
                fence_buffer.append(line)
    if in_fence and fence_buffer:
        block = "\n".join(fence_buffer).strip("\n")
        if block:
            occurrences.append({"category": "code", "text": block, "start": -1, "end": -1})

    text = "\n".join(non_code_lines)
    plain = "\n".join(plain_lines)

    # Quotes first so a quoted number or URL is kept as one locked quote, not counted twice.
    quote_spans = []
    for match in LOCKED_QUOTE_RE.finditer(plain):
        inner = next(group for group in match.groups() if group is not None)
        value = _normal_space(inner)
        if value:
            occurrences.append(
                {"category": "quote", "text": value, "start": match.start(), "end": match.end()}
            )
        quote_spans.append(match.span())
    text = _mask_spans(plain, quote_spans)

    text = _take_match_occurrences(text, URL_RE, occurrences, "url", lambda s: s.rstrip(".,;:"))
    text = _take_match_occurrences(text, CITATION_RE, occurrences, "citation")
    text = _take_match_occurrences(text, DATE_RE, occurrences, "date")
    text = _take_match_occurrences(text, UNIT_SUFFIX_RE, occurrences, "unit", lambda s: s.strip())
    text = _take_match_occurrences(text, UNIT_PREFIX_RE, occurrences, "unit", lambda s: s.strip())
    text = _take_match_occurrences(text, WORD_UNIT_RE, occurrences, "unit", lambda s: " ".join(s.lower().split()))
    text = _take_match_occurrences(text, NUMBER_RE, occurrences, "number")
    text = _take_match_occurrences(text, NUMBER_WORD_RE, occurrences, "number", lambda s: s.lower())
    text = _take_match_occurrences(text, NEGATION_RE, occurrences, "negation", lambda s: " ".join(s.lower().split()))
    _take_match_occurrences(text, MODAL_RE, occurrences, "modal", lambda s: s.lower())
    if protected_terms:
        spans = []
        for term in protected_terms:
            term = term.strip()
            if not term:
                continue
            pattern = re.compile(
                r"(?<![A-Za-z0-9_])" + re.escape(term).replace(r"\ ", r"\s+") + r"(?![A-Za-z0-9_])",
                re.IGNORECASE,
            )
            for match in pattern.finditer(text):
                occurrences.append({
                    "category": "plugin_defined_term",
                    "text": term,
                    "start": match.start(),
                    "end": match.end(),
                })
                spans.append(match.span())
        if spans:
            text = _mask_spans(text, spans)
    return plain, occurrences


def extract_locked_tokens(raw: str, protected_terms=None) -> dict:
    """Extract tokens that edits must not silently change: code, quotes, URLs, citations, dates, units, numbers, negations, modals."""
    _, occurrences = _extract_locked_occurrences(raw, protected_terms=protected_terms)
    tokens = {category: [] for category in LOCKED_TOKEN_CATEGORIES}
    if protected_terms:
        tokens["plugin_defined_term"] = []
    for occ in occurrences:
        tokens.setdefault(occ["category"], []).append(occ["text"])
    return tokens


MEANING_SHIFT_TERMS = {
    "not": "negation:not",
    "no": "negation:no",
    "never": "negation:never",
    "without": "negation:without",
    "neither": "negation:neither",
    "nor": "negation:nor",
    "cannot": "negation:cannot",
    "can't": "negation:cannot",
    "shall": "modal:shall",
    "must": "modal:must",
    "may": "modal:may",
    "will": "modal:will",
    "should": "modal:should",
    "only": "scope:only",
    "unless": "scope:unless",
    "except": "scope:except",
    "provided": "scope:provided",
    "within": "scope:within",
    "approximately": "qualifier:approximately",
    "about": "qualifier:about",
    "nearly": "qualifier:nearly",
    "over": "qualifier:over",
    "under": "qualifier:under",
    "net": "qualifier:net",
    "gross": "qualifier:gross",
    "adjusted": "qualifier:adjusted",
    "unaudited": "qualifier:unaudited",
    "projected": "qualifier:projected",
}
CLAIM_WEAK_TERMS = {"suggest", "suggests", "suggested", "indicate", "indicates", "indicated"}
CLAIM_STRONG_TERMS = {
    "show", "shows", "showed", "shown", "prove", "proves", "proved", "proven",
    "demonstrate", "demonstrates", "demonstrated", "confirm", "confirms", "confirmed",
    "report", "reports", "reported",
}
MEANING_SHIFT_PHRASES = (
    ("at least", "scope:at least"),
    ("no more than", "scope:no more than"),
    ("up to", "scope:up to"),
    ("less than", "scope:less than"),
    ("more than", "scope:more than"),
)


def _meaning_markers(words: list[str]) -> list[str]:
    lowered = [word.lower() for word in words]
    markers: set[str] = set()
    for word in lowered:
        if word in CLAIM_WEAK_TERMS:
            markers.add("claim:weak")
        elif word in CLAIM_STRONG_TERMS:
            markers.add("claim:strong")
        elif word in MEANING_SHIFT_TERMS:
            markers.add(MEANING_SHIFT_TERMS[word])
    joined = " " + " ".join(lowered) + " "
    for phrase, marker in MEANING_SHIFT_PHRASES:
        if " " + phrase + " " in joined:
            markers.add(marker)
    return sorted(markers)


def _linked_bounds(plain: str, occ: dict, all_occurrences: list[dict]) -> tuple[int, int]:
    start, end = occ["start"], occ["end"]
    if start < 0 or end < 0:
        return start, end
    if occ["category"] == "unit":
        for other in all_occurrences:
            if other["category"] != "number" or other["start"] < 0:
                continue
            between_after = plain[other["end"]:occ["start"]]
            if occ["start"] >= other["end"] and len(between_after) <= 3 and not between_after.strip():
                return _linked_bounds(plain, other, all_occurrences)
            between_before = plain[occ["end"]:other["start"]]
            if occ["end"] <= other["start"] and len(between_before) <= 3 and not between_before.strip():
                return _linked_bounds(plain, other, all_occurrences)
    if occ["category"] == "number":
        for other in all_occurrences:
            if other["category"] != "unit" or other["start"] < 0:
                continue
            between_after = plain[occ["end"]:other["start"]]
            if other["start"] >= occ["end"] and len(between_after) <= 3 and not between_after.strip():
                end = other["end"]
                break
            between_before = plain[other["end"]:occ["start"]]
            if other["end"] <= occ["start"] and len(between_before) <= 3 and not between_before.strip():
                start = other["start"]
                break
    return start, end


def _context_segments(plain: str, masked: str, occ: dict, all_occurrences: list[dict]) -> tuple[str, str]:
    left_pos, right_pos = _linked_bounds(plain, occ, all_occurrences)
    if left_pos < 0 or right_pos < 0:
        return "", ""
    i = left_pos
    while i > 0 and left_pos - i < 240:
        ch = masked[i - 1]
        if ch == "\x02" or ch in CONTEXT_BOUNDARY_CHARS:
            break
        i -= 1
    left_segment = masked[i:left_pos]
    i = right_pos
    while i < len(masked) and i - right_pos < 240:
        ch = masked[i]
        if ch == "\x02" or ch in CONTEXT_BOUNDARY_CHARS:
            break
        i += 1
    return left_segment, masked[right_pos:i]


def _plain_context_segments(plain: str, left_pos: int, right_pos: int) -> tuple[str, str]:
    i = left_pos
    while i > 0 and left_pos - i < 240:
        if plain[i - 1] in CONTEXT_BOUNDARY_CHARS:
            break
        i -= 1
    left_segment = plain[i:left_pos]
    i = right_pos
    while i < len(plain) and i - right_pos < 240:
        if plain[i] in CONTEXT_BOUNDARY_CHARS:
            break
        i += 1
    return left_segment, plain[right_pos:i]


def _context_signature(plain: str, masked: str, occ: dict, all_occurrences: list[dict]) -> dict:
    if occ["start"] < 0 or occ["end"] < 0:
        return {"left": [], "right": []}
    left_pos, right_pos = _linked_bounds(plain, occ, all_occurrences)
    if occ["category"] in ("negation", "modal"):
        left_segment, right_segment = _context_segments(plain, masked, occ, all_occurrences)
        left = [w.lower() for w in CONTEXT_WORD_RE.findall(left_segment)]
        right = [w.lower() for w in CONTEXT_WORD_RE.findall(right_segment)]
        return {
            "left": [w for w in left if w not in CONTEXT_STOPWORDS][-2:],
            "right": [w for w in right if w not in CONTEXT_STOPWORDS][:2],
        }
    left_plain, right_plain = _plain_context_segments(plain, left_pos, right_pos)
    left_plain_words = CONTEXT_WORD_RE.findall(left_plain)
    right_plain_words = CONTEXT_WORD_RE.findall(right_plain)
    left_words = [w.lower() for w in left_plain_words[-5:]]
    right_words = [w.lower() for w in right_plain_words[:5]]
    left_markers = _meaning_markers(left_words)
    right_markers = _meaning_markers(right_words)
    if occ["category"] == "quote":
        quote_name_ignore = CONTEXT_STOPWORDS | {
            "section", "sections", "clause", "clauses", "schedule", "schedules", "article",
            "articles", "appendix", "figure", "figures", "table", "tables", "exhibit",
            "annex", "chapter", "part", "paragraph", "act", "regulation", "directive",
            "policy", "contract", "agreement", "january", "february", "march", "april",
            "may", "june", "july", "august", "september", "october", "november", "december",
        }
        left_names = sorted({
            f"name:{w.lower()}"
            for w in left_plain_words[-5:]
            if w[:1].isupper() and w.lower() not in quote_name_ignore
        })
        right_names = sorted({
            f"name:{w.lower()}"
            for w in right_plain_words[:5]
            if w[:1].isupper() and w.lower() not in quote_name_ignore
        })
        left_markers = sorted(set(left_markers) | set(left_names))
        right_markers = sorted(set(right_markers) | set(right_names))
    return {"left": left_markers, "right": right_markers}


def _full_context_set(plain: str, masked: str, occ: dict, all_occurrences: list[dict]) -> frozenset[str]:
    chars = list(plain)
    for other in all_occurrences:
        if other["category"] != occ["category"] or other["start"] < 0 or other["end"] < 0:
            continue
        for index in range(other["start"], other["end"]):
            if chars[index] != "\n":
                chars[index] = "\x02"
    category_masked = "".join(chars)
    left_segment, right_segment = _context_segments(plain, category_masked, occ, all_occurrences)
    words = [w.lower() for w in CONTEXT_WORD_RE.findall(left_segment + " " + right_segment)]
    return frozenset(w for w in words if w not in CONTEXT_STOPWORDS)


def _contexts_match(a: dict, b: dict) -> bool:
    a_words = set(a["left"]) | set(a["right"])
    b_words = set(b["left"]) | set(b["right"])
    if not a_words and not b_words:
        return True
    if not a_words or not b_words:
        return False
    combined_overlap = len(a_words & b_words)
    if combined_overlap == 0:
        return False
    conflict = False
    for side in ("left", "right"):
        if a[side] and b[side]:
            shared = len(set(a[side]) & set(b[side]))
            if shared < min(len(a[side]), len(b[side])):
                conflict = True
    return not conflict or combined_overlap >= 2


def _max_bipartite_match(edges: list[list[int]], right_count: int) -> tuple[list[int], list[int]]:
    """Maximum matching for a small bipartite graph. Returns (left->right, right->left)."""
    left_match = [-1] * len(edges)
    right_match = [-1] * right_count

    def augment(left: int, seen: set[int]) -> bool:
        for right in edges[left]:
            if right in seen:
                continue
            seen.add(right)
            if right_match[right] == -1 or augment(right_match[right], seen):
                right_match[right] = left
                left_match[left] = right
                return True
        return False

    for left in range(len(edges)):
        augment(left, set())
    return left_match, right_match


def _compare_contexts(before_plain: str, before_occ: list[dict], after_plain: str, after_occ: list[dict]) -> list[dict]:
    def masked_text(plain: str, occurrences: list[dict]) -> str:
        chars = list(plain)
        for occ in occurrences:
            if occ["start"] < 0 or occ["end"] < 0:
                continue
            for i in range(occ["start"], occ["end"]):
                if chars[i] != "\n":
                    chars[i] = "\x02"
        return "".join(chars)

    before_masked = masked_text(before_plain, before_occ)
    after_masked = masked_text(after_plain, after_occ)
    changes: list[dict] = []
    reported: set[tuple[str, str]] = set()

    def reason(category: str) -> str:
        if category == "citation":
            return "citation kept its value but its attached claim or position changed"
        if category == "quote":
            return "quotation kept its wording but its attribution or position changed"
        if category in ("negation", "modal"):
            return "meaning word kept its spelling but its scope or position changed"
        return "locked value kept its spelling but its nearby context changed"

    grouped_before: dict[tuple[str, str], list[dict]] = {}
    grouped_after: dict[tuple[str, str], list[dict]] = {}
    for occ in before_occ:
        grouped_before.setdefault((occ["category"], occ["text"]), []).append(occ)
    for occ in after_occ:
        grouped_after.setdefault((occ["category"], occ["text"]), []).append(occ)

    for key, b_list in grouped_before.items():
        a_list = grouped_after.get(key, [])
        if len(a_list) != len(b_list) or not a_list:
            continue  # count changes are already reported in added/removed
        category, text = key
        b_ctx = [_context_signature(before_plain, before_masked, occ, before_occ) for occ in b_list]
        a_ctx = [_context_signature(after_plain, after_masked, occ, after_occ) for occ in a_list]
        edges = [
            [j for j in range(len(a_ctx)) if _contexts_match(b_ctx[i], a_ctx[j])]
            for i in range(len(b_ctx))
        ]
        left_match, right_match = _max_bipartite_match(edges, len(a_ctx))
        unmatched_before = [i for i, match in enumerate(left_match) if match == -1]
        if not unmatched_before:
            continue
        unmatched_after = [j for j, match in enumerate(right_match) if match == -1]
        used_after: set[int] = set()
        for i in unmatched_before:
            best_j = None
            best_score = -1
            for j in unmatched_after:
                if j in used_after:
                    continue
                score = len((set(b_ctx[i]["left"]) | set(b_ctx[i]["right"]))
                            & (set(a_ctx[j]["left"]) | set(a_ctx[j]["right"])))
                if score > best_score:
                    best_score = score
                    best_j = j
            if best_j is not None:
                used_after.add(best_j)
                after_context = a_ctx[best_j]
            else:
                after_context = {"left": [], "right": []}
            changes.append(
                {
                    "category": category,
                    "text": text,
                    "before_context": b_ctx[i],
                    "after_context": after_context,
                    "reason": reason(category),
                }
            )
            reported.add((category, text))

    # Same kind of locked values can be swapped while every value keeps its
    # spelling and has no meaning-shift marker nearby. Detect a clean swap of
    # full neighbor contexts between two unchanged values, without treating a
    # single neutral synonym swap as a meaning change.
    by_category_before: dict[str, dict[str, list[frozenset[str]]]] = {}
    by_category_after: dict[str, dict[str, list[frozenset[str]]]] = {}
    for occ in before_occ:
        if occ["category"] in ("negation", "modal", "quote") or occ["start"] < 0:
            continue
        context = _full_context_set(before_plain, before_masked, occ, before_occ)
        by_category_before.setdefault(occ["category"], {}).setdefault(occ["text"], []).append(context)
    for occ in after_occ:
        if occ["category"] in ("negation", "modal", "quote") or occ["start"] < 0:
            continue
        context = _full_context_set(after_plain, after_masked, occ, after_occ)
        by_category_after.setdefault(occ["category"], {}).setdefault(occ["text"], []).append(context)
    for category in sorted(set(by_category_before) & set(by_category_after)):
        before_texts = by_category_before[category]
        after_texts = by_category_after[category]
        if sorted((text, len(items)) for text, items in before_texts.items()) != sorted(
            (text, len(items)) for text, items in after_texts.items()
        ):
            continue
        candidates = [
            text for text, items in before_texts.items()
            if len(items) == 1 and len(after_texts.get(text, [])) == 1 and items[0] != after_texts[text][0]
        ]
        for left_index in range(len(candidates)):
            for right_index in range(left_index + 1, len(candidates)):
                first = candidates[left_index]
                second = candidates[right_index]
                before_first = before_texts[first][0]
                before_second = before_texts[second][0]
                after_first = after_texts[first][0]
                after_second = after_texts[second][0]
                if before_first == before_second:
                    continue
                if before_first == after_second and before_second == after_first:
                    for token_text, before_set, after_set in (
                        (first, before_first, after_first),
                        (second, before_second, after_second),
                    ):
                        if (category, token_text) in reported:
                            continue
                        changes.append(
                            {
                                "category": category,
                                "text": token_text,
                                "before_context": {"left": sorted(before_set), "right": []},
                                "after_context": {"left": sorted(after_set), "right": []},
                                "reason": reason(category),
                            }
                        )
                        reported.add((category, token_text))
    return changes


def compare_locked_tokens(before_raw: str, after_raw: str, protected_terms=None) -> dict:
    """Compare locked tokens between two texts and check nearby context for values that stayed the same."""
    before_plain, before_occ = _extract_locked_occurrences(before_raw, protected_terms=protected_terms)
    after_plain, after_occ = _extract_locked_occurrences(after_raw, protected_terms=protected_terms)
    categories = list(LOCKED_TOKEN_CATEGORIES)
    if protected_terms:
        categories.append("plugin_defined_term")
    before = {category: [] for category in categories}
    after = {category: [] for category in categories}
    for occ in before_occ:
        before.setdefault(occ["category"], []).append(occ["text"])
    for occ in after_occ:
        after.setdefault(occ["category"], []).append(occ["text"])
    added = []
    removed = []
    unchanged = 0
    for category in categories:
        count_before = Counter(before.get(category, []))
        count_after = Counter(after.get(category, []))
        unchanged += sum((count_before & count_after).values())
        for token, count in sorted((count_after - count_before).items()):
            added.extend({"category": category, "text": token} for _ in range(count))
        for token, count in sorted((count_before - count_after).items()):
            removed.extend({"category": category, "text": token} for _ in range(count))
    context_changes = _compare_contexts(before_plain, before_occ, after_plain, after_occ)
    return {"added": added, "removed": removed, "unchanged": unchanged, "context_changes": context_changes}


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
        masked = ZERO_WIDTH_RE.sub("", masked)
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


def rhythm_suppression(result: dict, config: dict | None = None) -> tuple[bool, bool]:
    """Return (suppress_uniform_runs, suppress_middle_band) for the active profile."""
    cfg = dict(DEFAULT_CONFIG)
    if config:
        cfg.update(config)
    profile = cfg.get("profile", "general")
    if profile in ("methods", "technical", "legal"):
        return True, True
    if profile == "social" and int(result.get("words", 0)) < 120:
        return True, True
    return False, False


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------


def _stock_word_allowed(word: str, allowed: set[str]) -> bool:
    lower = word.lower()
    if lower in allowed:
        return True
    for suffix in ("s", "es", "d", "ed", "ing"):
        if lower.endswith(suffix):
            stem = lower[:-len(suffix)]
            if stem in allowed or (suffix == "ing" and stem + "e" in allowed):
                return True
    return False


def _iter_matches(lines: list[str], pattern: re.Pattern, word_boundary: bool = True):
    """Yield (line_no, matched_text) for a compiled pattern across lines."""
    for idx, line in enumerate(lines, 1):
        if not line.strip():
            continue
        for m in pattern.finditer(line):
            yield idx, m.group(0), m.start(), m.end()


def _copy_profile_checks(profile: str, raw_lines, qm_lines, sentences) -> dict:
    """Deterministic copywriting and website friction checks."""
    checks = {
        "profile": profile,
        "hype_terms": [],
        "wordy_wrappers": [],
        "abstract_nominalisations": [],
        "vague_benefit_claims": [],
        "rhetorical_headings": [],
        "triad_slogans": [],
        "long_sentences": [],
    }
    hype_patterns = [
        (term, re.compile(r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])", re.IGNORECASE))
        for term in COPY_HYPE_TERMS
    ]
    wrapper_patterns = [
        (phrase, replacement, re.compile(r"(?<![A-Za-z])" + re.escape(phrase) + r"(?![A-Za-z])", re.IGNORECASE))
        for phrase, replacement in COPY_WORDY_WRAPPERS
    ]
    nominal_patterns = [
        (term, re.compile(r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])", re.IGNORECASE))
        for term in COPY_NOMINALISATIONS
    ]
    for index, line in enumerate(qm_lines):
        raw_line = raw_lines[index] if index < len(raw_lines) else line
        for term, pattern in hype_patterns:
            for match in pattern.finditer(line):
                checks["hype_terms"].append({
                    "line": index + 1, "text": match.group(0), "term": term,
                    "message": f"Hype or buzzword '{match.group(0)}'; replace it with a concrete, verifiable claim.",
                })
        for phrase, replacement, pattern in wrapper_patterns:
            for match in pattern.finditer(line):
                checks["wordy_wrappers"].append({
                    "line": index + 1, "text": match.group(0), "replacement": replacement,
                    "message": f"Wordy wrapper '{match.group(0)}'; use '{replacement}'.",
                })
        for term, pattern in nominal_patterns:
            for match in pattern.finditer(line):
                checks["abstract_nominalisations"].append({
                    "line": index + 1, "text": match.group(0), "term": term,
                    "message": f"Abstract nominalisation '{match.group(0)}'; prefer a direct verb or name the actor and action.",
                })
        for pattern in COPY_VAGUE_BENEFIT_PATTERNS:
            for match in pattern.finditer(line):
                checks["vague_benefit_claims"].append({
                    "line": index + 1, "text": match.group(0),
                    "message": f"Vague benefit claim '{match.group(0)}'; tie it to a concrete outcome, number, or supplied proof.",
                })
        if line.strip():
            stripped = raw_line.strip()
            if COPY_TRIAD_RE.match(line) and len(stripped) <= 100:
                checks["triad_slogans"].append({
                    "line": index + 1, "text": stripped,
                    "message": "Triad slogan pattern; keep one concrete claim or the real count.",
                })
            heading_match = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", raw_line)
            heading_text = heading_match.group(1).strip() if heading_match else ""
            if heading_text and heading_text.endswith("?") and re.search(
                r"\b(?:tired|ready|struggling|wondering|why|what if|have you|want|need|looking)\b", heading_text, re.IGNORECASE
            ):
                checks["rhetorical_headings"].append({
                    "line": index + 1, "text": heading_text,
                    "message": "Rhetorical-question heading; state the product, problem, or outcome directly.",
                })
    limit = 25 if profile == "website" else 28
    for sentence in sentences:
        if sentence["words"] > limit:
            checks["long_sentences"].append({
                "words": sentence["words"], "text": sentence["text"][:160],
                "message": f"Long sentence ({sentence['words']} words) over the {limit}-word friction limit; split or tighten.",
            })
    return checks


def analyse(
    raw: str,
    source: str = "<text>",
    allowed_terms=None,
    locked_diff: dict | None = None,
    allowlist_info: dict | None = None,
    config: dict | None = None,
    profile: str | None = None,
) -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if config:
        cfg.update(config)
    if profile is not None:
        if profile not in LINT_PROFILES:
            raise ValueError(f"profile must be one of {', '.join(LINT_PROFILES)}")
        cfg["profile"] = profile
    if cfg.get("profile", "general") not in LINT_PROFILES:
        raise ValueError(f"profile must be one of {', '.join(LINT_PROFILES)}")
    em_dash_mode = cfg.get("em_dash", "ban")
    em_dash_cap = int(cfg.get("em_dash_cap", 1))
    allowed = {term.strip().lower() for term in (allowed_terms or []) if term and term.strip()}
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
    if locked_diff is not None:
        result["locked_diff"] = locked_diff
    if allowlist_info is not None:
        result["allowlist"] = allowlist_info

    # --- em dashes and curly quotes (raw, outside code fences / references) ---
    in_fence = False
    for idx, (raw_line, qm_line) in enumerate(zip(raw_lines, qm_lines), 1):
        if FENCE_RE.match(raw_line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for ch in EM_DASH_CHARS:
            count = qm_line.count(ch)
            if count:
                result["em_dashes"].append(
                    {"line": idx, "count": count, "text": raw_line.strip()[:120]}
                )
        for m in re.finditer(r"(?<=\s)--(?=\s)", qm_line):
            result["em_dashes"].append(
                {"line": idx, "count": 1, "text": raw_line.strip()[:120], "note": "spaced double hyphen"}
            )
        for m in re.finditer(r"(?<=\s)\u2013(?=\s)", qm_line):
            result["em_dashes"].append(
                {"line": idx, "count": 1, "text": raw_line.strip()[:120], "note": "spaced en dash"}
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
        if phrase.lower() in allowed:
            continue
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
        if phrase.lower() in allowed:
            continue
        for line_no, text, start, end in _iter_matches(qm_lines, pattern):
            if overlaps(line_no, start, end):
                continue
            claim(line_no, start, end)
            result["stock_phrases"].append(
                {"line": line_no, "text": text, "hint": STOCK_PHRASES[phrase]}
            )

    # single-word stock vocabulary
    for word, hint in STOCK_WORDS.items():
        if _stock_word_allowed(word, allowed):
            continue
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
    suppress_runs, suppress_band = rhythm_suppression(result, cfg)

    def add(level: str, message: str) -> None:
        f.append({"level": level, "message": message})

    em_dash_total = sum(d["count"] for d in result["em_dashes"])
    if em_dash_mode == "ban" and result["em_dashes"]:
        add("warn", f"Em dashes: {em_dash_total}. Replace with commas, colons, parentheses, or split the sentence.")
    elif em_dash_mode == "cap" and em_dash_total > em_dash_cap:
        add("warn", f"Em dashes: {em_dash_total}, over the configured cap of {em_dash_cap}.")
    if result["stock_words"] or result["stock_phrases"]:
        add("warn", f"Stock vocabulary: {len(result['stock_words']) + len(result['stock_phrases'])} hit(s).")
    if result["connectors"]:
        add("warn", f"Connectors and filler openers: {len(result['connectors'])} hit(s).")
    if result["negative_parallelism"]:
        add("warn", f"Negative parallelism: {len(result['negative_parallelism'])} hit(s).")
    if result["trailing_ing"]:
        add("warn", f"Trailing -ing clauses: {len(result['trailing_ing'])} hit(s).")
    if result["uniform_sentence_runs"] and not suppress_runs:
        add("warn", f"{len(result['uniform_sentence_runs'])} run(s) of 3+ consecutive sentences (8+ words on average) within 5 words of each other.")
    if result["uniform_paragraph_runs"]:
        add("warn", f"{len(result['uniform_paragraph_runs'])} run(s) of 3 consecutive paragraphs close in length.")
    if len(sentences) >= 6 and result["sentence_stats"].get("middle_band_pct", 0) >= 60 and not suppress_band:
        add("warn", f"{result['sentence_stats']['middle_band_pct']}% of sentences sit in the 10 to 20 word band.")
    if locked_diff and (locked_diff["added"] or locked_diff["removed"]):
        add("warn", f"Locked tokens changed: {len(locked_diff['added'])} added, {len(locked_diff['removed'])} removed.")
    if locked_diff and locked_diff.get("context_changes"):
        add(
            "warn",
            f"Locked context changed: {len(locked_diff['context_changes'])} token(s) kept the same wording "
            "next to different nearby words, attribution, or position.",
        )
    if result["placeholders"]:
        add("info", f"Placeholders: {len(result['placeholders'])} to resolve before returning.")
    if result["curly_quotes"]:
        add("info", f"Curly quotes: {result['curly_quotes']}. Format convention only; not a fault on its own.")
    if cfg.get("profile") in COPY_PROFILES:
        checks = _copy_profile_checks(cfg["profile"], raw_lines, qm_lines, sentences)
        result["copywriting_checks"] = checks
        if checks["hype_terms"]:
            add("warn", f"Hype or buzzword terms: {len(checks['hype_terms'])} hit(s). Replace with concrete claims.")
        if checks["wordy_wrappers"]:
            add("warn", f"Wordy wrappers: {len(checks['wordy_wrappers'])} hit(s). Prefer the direct word.")
        if checks["abstract_nominalisations"]:
            add("warn", f"Abstract nominalisations: {len(checks['abstract_nominalisations'])} hit(s). Name the action or actor.")
        if checks["vague_benefit_claims"]:
            add("warn", f"Vague benefit claims: {len(checks['vague_benefit_claims'])} hit(s). Tie them to concrete outcomes or proof.")
        if checks["rhetorical_headings"]:
            add("warn", f"Rhetorical-question headings: {len(checks['rhetorical_headings'])} hit(s). State the claim directly.")
        if checks["triad_slogans"]:
            add("warn", f"Triad slogans: {len(checks['triad_slogans'])} hit(s). Keep one concrete claim.")
        if checks["long_sentences"]:
            add("warn", f"Long sentences over {25 if cfg['profile'] == 'website' else 28} words: {len(checks['long_sentences'])} hit(s).")
    return result


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------


def render_text(r: dict, config: dict | None = None) -> str:
    cfg = dict(DEFAULT_CONFIG)
    if config:
        cfg.update(config)
    em_dash_mode = cfg.get("em_dash", "ban")
    em_dash_cap = int(cfg.get("em_dash_cap", 1))
    suppress_runs, suppress_band = rhythm_suppression(r, cfg)
    out: list[str] = []
    out.append(f"=== humanise lint: {r['source']} ===")
    out.append(
        f"Words (prose): {r['words']} | Sentences: {r['sentence_count']} | Paragraphs: {r['paragraph_count']}"
    )
    out.append("")
    out.append("RHYTHM (heuristic: similar-length runs need 3+ sentences, 8+ words on average; review, never chop prose to break one)")
    ss = r["sentence_stats"]
    if ss:
        out.append(
            f"  Sentence lengths: min {ss['min']}, median {ss['median']}, max {ss['max']}, "
            f"mean {ss['mean']}, stdev {ss['stdev']}"
        )
        if not suppress_band:
            out.append(f"  In the 10 to 20 word band: {ss['middle_band_pct']}% of sentences")
        if r["uniform_sentence_runs"] and not suppress_runs:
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

    out.append("WORD CHOICE AND PUNCTUATION")
    dash_total = sum(d["count"] for d in r["em_dashes"])
    if em_dash_mode == "ban" and r["em_dashes"]:
        lines = ", ".join(str(d["line"]) for d in r["em_dashes"])
        out.append(f"  [!] Em dashes: {dash_total} (line {lines}). Use commas, colons, parentheses, or split the sentence.")
    elif em_dash_mode == "cap" and dash_total > em_dash_cap:
        lines = ", ".join(str(d["line"]) for d in r["em_dashes"])
        out.append(f"  [!] Em dashes: {dash_total} (line {lines}), over the configured cap of {em_dash_cap}.")
    elif em_dash_mode == "cap":
        out.append(f"  Em dashes: {dash_total} (cap {em_dash_cap})")
    elif em_dash_mode == "allow":
        out.append(f"  Em dashes: {dash_total} (allowed by config)")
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

    checks = r.get("copywriting_checks")
    if checks:
        out.append("")
        out.append(f"COPYWRITING AND WEBSITE CHECKS ({checks['profile']})")
        for key, label in (
            ("hype_terms", "Hype and buzzwords"),
            ("wordy_wrappers", "Wordy wrappers"),
            ("abstract_nominalisations", "Abstract nominalisations"),
            ("vague_benefit_claims", "Vague benefit claims"),
            ("rhetorical_headings", "Rhetorical headings"),
            ("triad_slogans", "Triad slogans"),
        ):
            items = checks.get(key, [])
            if items:
                out.append(f"  [!] {label}: {len(items)}")
                for item in items[:8]:
                    location = f"line {item['line']}: " if item.get("line") else ""
                    out.append(f"      {location}{item['text'][:100]} -> {item['message']}")
        if checks.get("long_sentences"):
            out.append(f"  [!] Long sentences: {len(checks['long_sentences'])}")
            for item in checks["long_sentences"][:5]:
                out.append(f"      {item['words']} words: {item['text'][:100]}")

    out.append("")
    out.append("PLACEHOLDERS")
    if r["placeholders"]:
        for p in r["placeholders"]:
            out.append(f"  line {p['line']}: {p['text']}")
    else:
        out.append("  None")

    locked = r.get("locked_diff")
    if locked is not None:
        out.append("")
        out.append("LOCKED TOKENS (before -> after)")
        if not locked["added"] and not locked["removed"]:
            out.append("  No changes.")
        else:
            if locked["added"]:
                out.append(f"  Added ({len(locked['added'])}):")
                for item in locked["added"][:25]:
                    out.append(f"    {item['category']}: {item['text']}")
                if len(locked["added"]) > 25:
                    out.append(f"    ... and {len(locked['added']) - 25} more")
            if locked["removed"]:
                out.append(f"  Removed ({len(locked['removed'])}):")
                for item in locked["removed"][:25]:
                    out.append(f"    {item['category']}: {item['text']}")
                if len(locked["removed"]) > 25:
                    out.append(f"    ... and {len(locked['removed']) - 25} more")
        context_changes = locked.get("context_changes") or []
        if context_changes:
            out.append(f"  Context changes ({len(context_changes)}, same wording, different neighbours or attribution):")
            for item in context_changes[:10]:
                before_ctx = " ".join(item["before_context"]["left"] + ["|"] + item["before_context"]["right"])
                after_ctx = " ".join(item["after_context"]["left"] + ["|"] + item["after_context"]["right"])
                out.append(f"    {item['category']}: {item['text'][:60]} (before: {before_ctx}; after: {after_ctx})")
                out.append(f"      {item['reason']}; review before accepting the edit.")
            if len(context_changes) > 10:
                out.append(f"    ... and {len(context_changes) - 10} more")

    plugin_findings = [item for item in r.get("findings", []) if item.get("plugin")]
    if plugin_findings:
        out.append("")
        out.append("PLUGIN FINDINGS")
        for item in plugin_findings:
            location = f"line {item['line']}: " if item.get("line") else ""
            out.append(f"  [{item.get('level', 'warn')}] {location}{item.get('rule_id', 'plugin')}: {item.get('message', '')}")
    out.append("")
    if r["findings"]:
        out.append(
            f"Summary: {sum(1 for x in r['findings'] if x['level'] == 'warn')} type(s) of countable finding to review in context."
        )
    else:
        out.append("Summary: no countable findings.")
    out.append("This is not an AI-detector score. Review each hit in context; single hits are often fine, and clear parallel runs can stay.")
    return "\n".join(out)


def parse_allowlist(path: Path) -> list[str]:
    """Read one literal stock word or phrase per line. Blank lines and # comments are skipped."""
    size = path.stat().st_size
    if size > ALLOWLIST_MAX_BYTES:
        raise ValueError(f"allowlist is too large ({size} bytes; limit {ALLOWLIST_MAX_BYTES})")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = path.read_text(encoding="cp1252", errors="replace")
    terms = []
    seen = set()
    for raw_line in text.splitlines():
        term = raw_line.strip()
        if not term or term.startswith("#"):
            continue
        lowered = term.lower()
        if lowered not in seen:
            seen.add(lowered)
            terms.append(lowered)
    return terms


def find_project_allowlist(target: Path, cwd: Path | None = None) -> Path | None:
    """Find .humanise-allow beside the target, walking up to the repository root, then the working folder."""
    cwd = (cwd or Path.cwd()).resolve()
    folder = target.resolve().parent
    for candidate_dir in (folder, *folder.parents):
        candidate = candidate_dir / ALLOWLIST_FILENAME
        if candidate.is_file():
            return candidate
        if (candidate_dir / ".git").exists():
            break
    fallback = cwd / ALLOWLIST_FILENAME
    if fallback.is_file():
        return fallback
    return None


def find_project_file(target: Path, filename: str, cwd: Path | None = None) -> Path | None:
    cwd = (cwd or Path.cwd()).resolve()
    folder = target.resolve().parent
    for candidate_dir in (folder, *folder.parents):
        candidate = candidate_dir / filename
        if candidate.is_file():
            return candidate
        if (candidate_dir / ".git").exists():
            break
    fallback = cwd / filename
    if fallback.is_file():
        return fallback
    return None


def parse_voice_config(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = path.read_text(encoding="cp1252", errors="replace")
    cfg: dict = {}
    mode_match = re.search(r"^\s*(?:[-*]\s*)?em[ _-]?dash\s*:\s*(ban|cap|allow)\b", text, re.IGNORECASE | re.MULTILINE)
    if mode_match:
        cfg["em_dash"] = mode_match.group(1).lower()
    cap_match = re.search(r"^\s*(?:[-*]\s*)?em[ _-]?dash[ _-]?cap\s*:\s*(\d+)\b", text, re.IGNORECASE | re.MULTILINE)
    if cap_match:
        cfg["em_dash_cap"] = int(cap_match.group(1))
    profile_match = re.search(r"^\s*(?:[-*]\s*)?profile\s*:\s*(general|academic|methods|social|legal|technical|copywriting|website)\b", text, re.IGNORECASE | re.MULTILINE)
    if profile_match:
        cfg["profile"] = profile_match.group(1).lower()
    return cfg


def parse_lint_config(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError as exc:
        raise ValueError(f"config is not valid UTF-8: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("config must be a JSON object")
    cfg: dict = {}
    if "em_dash" in data:
        mode = data["em_dash"]
        if not isinstance(mode, str) or mode not in EM_DASH_MODES:
            raise ValueError("em_dash must be one of ban, cap, allow")
        cfg["em_dash"] = mode
    if "em_dash_cap" in data:
        cap = data["em_dash_cap"]
        if isinstance(cap, bool) or not isinstance(cap, int) or cap < 0:
            raise ValueError("em_dash_cap must be a non-negative integer")
        cfg["em_dash_cap"] = cap
    if "profile" in data:
        profile = data["profile"]
        if not isinstance(profile, str) or profile not in LINT_PROFILES:
            raise ValueError(f"profile must be one of {', '.join(LINT_PROFILES)}")
        cfg["profile"] = profile
    return cfg


def load_lint_config(
    target: Path,
    explicit_path: Path | None = None,
    no_config: bool = False,
    base_config: dict | None = None,
) -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if base_config:
        cfg.update({key: value for key, value in base_config.items() if key in ("em_dash", "em_dash_cap", "profile")})
    if no_config:
        return cfg
    voice_path = find_project_file(target, VOICE_FILENAME)
    if voice_path is not None:
        cfg.update(parse_voice_config(voice_path))
    rc_path = explicit_path
    if rc_path is None:
        rc_path = find_project_file(target, RC_FILENAME)
    if rc_path is not None:
        cfg.update(parse_lint_config(rc_path))
    return cfg


def _lint_sarif_rule_id(message: str) -> str:
    prefixes = (
        ("Em dashes", "humanise.lint.em_dashes"),
        ("Stock vocabulary", "humanise.lint.stock_vocabulary"),
        ("Connectors and filler", "humanise.lint.connectors"),
        ("Negative parallelism", "humanise.lint.negative_parallelism"),
        ("Trailing -ing", "humanise.lint.trailing_ing"),
        ("run(s) of 3+ consecutive sentences", "humanise.lint.sentence_rhythm"),
        ("run(s) of 3 consecutive paragraphs", "humanise.lint.paragraph_rhythm"),
        ("Locked tokens changed", "humanise.lint.locked_tokens"),
        ("Locked context changed", "humanise.lint.locked_context"),
        ("Placeholders", "humanise.lint.placeholders"),
        ("Curly quotes", "humanise.lint.curly_quotes"),
    )
    for prefix, rule_id in prefixes:
        if message.startswith(prefix):
            return rule_id
    if "% of sentences" in message:
        return "humanise.lint.middle_band"
    slug = re.sub(r"[^a-z0-9]+", "_", message.lower()).strip("_")[:40]
    return "humanise.lint." + (slug or "finding")


def render_sarif(results: list[dict]) -> str:
    rules: dict[str, dict] = {}
    sarif_results: list[dict] = []
    for result in results:
        for finding in result.get("findings", []):
            message = finding["message"]
            rule_id = finding.get("rule_id") or _lint_sarif_rule_id(message)
            rules.setdefault(
                rule_id,
                {
                    "id": rule_id,
                    "name": rule_id.rsplit(".", 1)[-1].replace("_", " ").title(),
                    "shortDescription": {"text": message},
                },
            )
            entry = {
                "ruleId": rule_id,
                "level": "warning" if finding.get("level") == "warn" else "note",
                "message": {"text": message},
                "locations": [],
            }
            source = result.get("source", "<text>")
            uri = sarif_artifact_uri(source)
            if uri:
                physical = {"artifactLocation": {"uri": uri}}
                if finding.get("line"):
                    physical["region"] = {"startLine": int(finding["line"])}
                entry["locations"].append({"physicalLocation": physical})
            sarif_results.append(entry)
    payload = {
        "$schema": "https://docs.oasis-open.org/sarif/sarif/v2.1.0/cs01/schemas/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Humanise Linter",
                        "version": "0.1.6",
                        "informationUri": "https://github.com/withkeshav/humanise",
                        "rules": [rules[key] for key in sorted(rules)],
                    }
                },
                "results": sarif_results,
            }
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def main(argv: list[str] | None = None, host=None) -> int:
    parser = argparse.ArgumentParser(
        description="Countable prose checks for the humanise skill (not an AI-detector score)."
    )
    parser.add_argument("files", nargs="*", help="Text or Markdown file(s) to check, or AFTER with --before")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of text")
    parser.add_argument(
        "--format",
        choices=("text", "json", "sarif"),
        default=None,
        help="Output format: text, json, or SARIF 2.1.0",
    )
    parser.add_argument(
        "--config",
        metavar="FILE",
        help=f"Use this lint config instead of discovering {RC_FILENAME}",
    )
    parser.add_argument(
        "--no-config",
        action="store_true",
        help=f"Ignore {RC_FILENAME} and {VOICE_FILENAME} rules",
    )
    parser.add_argument(
        "--profile",
        choices=LINT_PROFILES,
        default=None,
        help="Genre profile: general (default), academic, methods, social, legal, technical, copywriting, or website",
    )
    parser.add_argument(
        "--plugin-profile",
        metavar="PACK:MODE",
        default=None,
        help="Named declarative plugin lint profile, for example copywriting-website-audit:landing-hero",
    )
    parser.add_argument(
        "--fail-on-findings",
        action="store_true",
        help="Exit with code 1 if any warning-level finding is present",
    )
    before_group = parser.add_mutually_exclusive_group()
    before_group.add_argument(
        "--before",
        metavar="BEFORE",
        help="Compare locked tokens and nearby claim context from BEFORE to one AFTER file",
    )
    before_group.add_argument(
        "--locked-diff",
        metavar="BEFORE",
        help="Older name for --before; compare locked tokens from BEFORE to one target file",
    )
    parser.add_argument(
        "--after",
        metavar="AFTER",
        help="Compare BEFORE to AFTER; use instead of a positional target (explicit --before BEFORE --after AFTER)",
    )
    parser.add_argument(
        "--allow-term",
        action="append",
        default=[],
        metavar="WORD",
        help="Ignore a stock word or phrase in this run; repeatable",
    )
    allow_group = parser.add_mutually_exclusive_group()
    allow_group.add_argument(
        "--allowlist",
        metavar="FILE",
        help=f"Use this allowlist file instead of discovering {ALLOWLIST_FILENAME}",
    )
    allow_group.add_argument(
        "--no-allowlist",
        action="store_true",
        help=f"Ignore any project {ALLOWLIST_FILENAME} file",
    )
    args = parser.parse_args(argv)
    if args.json and args.format is not None and args.format != "json":
        parser.error("use either --json or --format, not both")
    output_format = "json" if args.json else (args.format or "text")

    before_arg = args.before or args.locked_diff
    if args.after and args.files:
        parser.error("use either positional AFTER or --after, not both")
    targets = [args.after] if args.after else list(args.files)
    if not targets:
        parser.error("the following arguments are required: AFTER")
    if args.after and not before_arg:
        parser.error("--after needs --before BEFORE")
    if before_arg and len(targets) != 1:
        parser.error("--before and --locked-diff require exactly one AFTER file")

    def read_text(path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            return path.read_text(encoding="cp1252", errors="replace")

    before_raw = None
    if before_arg:
        before_path = Path(before_arg)
        if not before_path.is_file():
            print(f"lint.py: file not found: {before_arg}", file=sys.stderr)
            return 2
        before_raw = read_text(before_path)

    explicit_allow_path = None
    if args.allowlist:
        explicit_allow_path = Path(args.allowlist)
        if not explicit_allow_path.is_file():
            print(f"lint.py: allowlist not found: {args.allowlist}", file=sys.stderr)
            return 2
    explicit_config_path = None
    if args.config:
        explicit_config_path = Path(args.config)
        if not explicit_config_path.is_file():
            print(f"lint.py: config not found: {args.config}", file=sys.stderr)
            return 2

    plugin_profile = None
    if args.plugin_profile:
        if host is None:
            try:
                import plugin_host  # noqa: PLC0415
                host = plugin_host.load_host()
            except Exception as exc:
                print(f"lint.py: cannot load plugin host: {exc}", file=sys.stderr)
                return 2
        found = host.find_profile(args.plugin_profile) if hasattr(host, "find_profile") else None
        if found is None:
            print(
                f"lint.py: plugin profile not found: {args.plugin_profile} "
                "(use PACK:MODE and check `humanise.py plugin list --json`)",
                file=sys.stderr,
            )
            return 2
        plugin_profile = found[1]

    warn_printed: set[str] = set()
    exit_code = 0
    results = []
    result_configs = []
    for name in targets:
        path = Path(name)
        if not path.is_file():
            print(f"lint.py: file not found: {name}", file=sys.stderr)
            return 2
        allow_files: list[str] = []
        file_terms: list[str] = []
        allow_path = explicit_allow_path
        if allow_path is None and not args.no_allowlist:
            allow_path = find_project_allowlist(path)
        if allow_path is not None:
            try:
                file_terms = parse_allowlist(allow_path)
            except ValueError as exc:
                print(f"lint.py: {allow_path}: {exc}", file=sys.stderr)
                return 2
            allow_files.append(str(allow_path))
            key = str(allow_path.resolve())
            if key not in warn_printed:
                warn_printed.add(key)
                print(
                    f"lint.py: warning: allowlist {allow_path} loaded with {len(file_terms)} term(s). "
                    "Allowlisting silences those literal stock-word checks; they will not be reported.",
                    file=sys.stderr,
                )
        plugin_config = dict(host.lint_config()) if host is not None and hasattr(host, "lint_config") else {}
        if plugin_profile and plugin_profile.get("lint_config"):
            if host is not None and hasattr(host, "merge_lint_config"):
                plugin_config = host.merge_lint_config(plugin_config, plugin_profile["lint_config"])
            else:
                plugin_config.update(plugin_profile["lint_config"])
        try:
            config = load_lint_config(
                path, explicit_config_path, no_config=args.no_config, base_config=plugin_config or None
            )
        except ValueError as exc:
            print(f"lint.py: config error: {exc}", file=sys.stderr)
            return 2
        if args.profile is not None:
            config["profile"] = args.profile
        elif plugin_profile is not None:
            config["profile"] = plugin_profile["extends"]
        allowed_terms = list(args.allow_term) + file_terms
        raw = read_text(path)
        protected_terms = host.protected_terms() if host is not None and hasattr(host, "protected_terms") else None
        locked = (
            compare_locked_tokens(before_raw, raw, protected_terms=protected_terms)
            if before_raw is not None
            else None
        )
        r = analyse(
            raw,
            source=str(path),
            allowed_terms=allowed_terms,
            locked_diff=locked,
            allowlist_info={"files": allow_files, "terms": sorted(set(t.lower() for t in file_terms))},
            config=config,
        )
        if host is not None and hasattr(host, "lint_findings"):
            plugin_findings = host.lint_findings(raw, allowed_terms=allowed_terms)
            if plugin_findings:
                r["findings"].extend(plugin_findings)
        if plugin_profile is not None and host is not None and hasattr(host, "profile_findings"):
            profile_findings = host.profile_findings(raw, args.plugin_profile, allowed_terms=allowed_terms)
            if profile_findings:
                r["findings"].extend(profile_findings)
        results.append(r)
        result_configs.append(config)
        if args.fail_on_findings and any(f["level"] == "warn" for f in r["findings"]):
            exit_code = 1

    if output_format == "json":
        print(json.dumps(results if len(results) > 1 else results[0], indent=2, ensure_ascii=False))
    elif output_format == "sarif":
        print(render_sarif(results))
    else:
        for i, r in enumerate(results):
            if i:
                print()
            print(render_text(r, result_configs[i]))
    return exit_code


# Stable public helper names for library and plugin composition.
normal_space = _normal_space
mask_spans = _mask_spans
compare_contexts = _compare_contexts
extract_locked_occurrences = _extract_locked_occurrences


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
