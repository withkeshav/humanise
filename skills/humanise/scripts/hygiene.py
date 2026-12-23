#!/usr/bin/env python3
"""Deterministic Unicode and formatting hygiene for Humanise.

Detects invisible copy-paste artifacts, bidi controls, tag characters, stray
variation selectors, mixed-script homoglyphs, and PUA font-obfuscation
artifacts. Cleaning is opt-in and protects code, URLs, math, frontmatter,
direct quotations, emoji sequences, and Indic/Arabic joiners.
"""

from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import stat
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True

SCHEMA_VERSION = 1
TOOL_NAME = "humanise-hygiene"
VERSION = "0.1.7"
MAX_INPUT_BYTES = 4_000_000

BIDI_OVERRIDES = {0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067, 0x2068, 0x2069}
BIDI_MARKS = {0x200E, 0x200F, 0x061C}
TAG_RANGE = (0xE0000, 0xE007F)
PUA_RANGES = ((0xE000, 0xF8FF), (0xF0000, 0xFFFFD), (0x100000, 0x10FFFD))
SECURITY_RULES = {
    "security.bidi_override", "security.bidi_control", "security.bidi_mark",
    "security.tag_characters", "unicode.control", "unicode.zero_width",
    "security.mixed_script", "pua_or_font_obfuscation",
}
INDIC_RANGES = (
    (0x0900, 0x097F), (0x0980, 0x09FF), (0x0A00, 0x0A7F), (0x0A80, 0x0AFF),
    (0x0B00, 0x0B7F), (0x0B80, 0x0BFF), (0x0C00, 0x0C7F), (0x0C80, 0x0CFF),
    (0x0D00, 0x0D7F), (0x0D80, 0x0DFF), (0x1CD0, 0x1CFF), (0xA8E0, 0xA8FF),
)
ARABIC_RANGES = (
    (0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF),
)
EMOJI_RANGES = (
    (0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2300, 0x23FF), (0x2B00, 0x2BFF), (0x1F1E6, 0x1F1FF),
)
CYRILLIC_RANGES = ((0x0400, 0x052F), (0x1C80, 0x1C8F), (0x2DE0, 0x2DFF), (0xA640, 0xA69F))
GREEK_RANGES = ((0x0370, 0x03FF), (0x1F00, 0x1FFF))
LATIN_RANGES = ((0x0041, 0x005A), (0x0061, 0x007A), (0x00C0, 0x024F), (0x1E00, 0x1EFF), (0xA720, 0xA7FF))
CONFUSABLES = {
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0443": "y",
    "\u0445": "x", "\u0456": "i", "\u0458": "j", "\u0455": "s", "\u0501": "d", "\u04bb": "h",
    "\u0410": "a", "\u0412": "b", "\u0415": "e", "\u041a": "k", "\u041c": "m", "\u041d": "h",
    "\u041e": "o", "\u0420": "p", "\u0421": "c", "\u0422": "t", "\u0425": "x",
    "\u0391": "a", "\u0392": "b", "\u0395": "e", "\u0396": "z", "\u0397": "h", "\u0399": "i",
    "\u039a": "k", "\u039c": "m", "\u039d": "n", "\u039f": "o", "\u03a1": "p", "\u03a4": "t",
    "\u03a7": "x", "\u03b1": "a", "\u03bf": "o", "\u03c1": "p", "\u03bd": "v", "\u03b9": "i",
}

TAG_SEQUENCE_RE = re.compile(
    r"\U0001F3F4(?:"
    r"\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067|"
    r"\U000E0067\U000E0062\U000E0073\U000E0063\U000E0074|"
    r"\U000E0067\U000E0062\U000E0077\U000E006C\U000E0073"
    r")\U000E007F"
)
WORD_RE = re.compile(r"[^\W\d_]+(?:['\u2019-][^\W\d_]+)*", re.UNICODE)
SI_UNIT_RE = re.compile(r"^[\u00b5\u03bc][A-Za-z]{1,5}$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
URL_RE = re.compile(r"(?:https?://|ftp://|www\.)[^\s<>()\[\]{}\"']+|mailto:[^\s<>()]+", re.IGNORECASE)
INLINE_CODE_RE = re.compile(r"(`+)([^`\n]*?)\1")
MATH_RE = re.compile(r"\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)", re.DOTALL)
HTML_CODE_RE = re.compile(r"<(code|pre|script|style)\b[^>]*>.*?</\1\s*>", re.IGNORECASE | re.DOTALL)
HTML_TAG_RE = re.compile(r"<[^>\n]+>")
NEWLINE_RE = re.compile(r"\r\n|\r|\n")


def _in_ranges(cp: int, ranges) -> bool:
    return any(lo <= cp <= hi for lo, hi in ranges)


def _is_indic_or_arabic(cp: int) -> bool:
    return _in_ranges(cp, INDIC_RANGES) or _in_ranges(cp, ARABIC_RANGES)


def _is_emoji_base(cp: int) -> bool:
    return _in_ranges(cp, EMOJI_RANGES) or cp in (0x2764, 0x20E3)


def _base_before(text: str, idx: int) -> int:
    """Return the base codepoint before idx, skipping variation selectors."""
    pos = idx - 1
    while pos >= 0 and (0xFE00 <= ord(text[pos]) <= 0xFE0F or 0xE0100 <= ord(text[pos]) <= 0xE01EF):
        pos -= 1
    return ord(text[pos]) if pos >= 0 else -1


def _is_rtl_letter(cp: int) -> bool:
    if not (0x0590 <= cp <= 0x08FF or 0xFB1D <= cp <= 0xFEFC):
        return False
    return unicodedata.category(chr(cp)).startswith("L")


def _is_pua(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in PUA_RANGES)


def _is_noncharacter(cp: int) -> bool:
    return 0xFDD0 <= cp <= 0xFDEF or (cp & 0xFFFF) in (0xFFFE, 0xFFFF)


def _line_starts(text: str) -> list[int]:
    starts = [0]
    starts.extend(match.end() for match in NEWLINE_RE.finditer(text))
    return starts


def _line_col(starts: list[int], offset: int) -> tuple[int, int]:
    idx = bisect.bisect_right(starts, offset) - 1
    return idx + 1, offset - starts[idx] + 1


def _line_end(text: str, starts: list[int], line_no: int) -> int:
    if line_no < len(starts):
        end = starts[line_no]
        while end > starts[line_no - 1] and text[end - 1] in "\r\n":
            end -= 1
        return end
    return len(text)


def _escape(text: str, limit: int = 80) -> str:
    out = []
    for ch in text:
        cp = ord(ch)
        if ch in "\n\r\t":
            out.append({"\\n": " ", "\\r": "", "\\t": " "}.get(repr(ch)[1:-1], " "))
        elif cp < 0x20 or cp == 0x7F or unicodedata.category(ch) in {"Cf", "Co", "Cs", "Cn", "Zl", "Zp"}:
            out.append(f"<U+{cp:04X}>")
        else:
            out.append(ch)
        if len("".join(out)) >= limit:
            break
    return "".join(out)[:limit]


def _snippet(text: str, offset: int, length: int) -> str:
    left = max(0, offset - 24)
    right = min(len(text), offset + max(length, 1) + 24)
    return _escape(text[left:right])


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


def _collect_intervals(text: str) -> list[tuple[int, int, str]]:
    intervals: list[tuple[int, int, str]] = []
    line_spans = []
    pos = 0
    for match in NEWLINE_RE.finditer(text):
        line_spans.append((pos, match.start(), match.group(0)))
        pos = match.end()
    line_spans.append((pos, len(text), ""))
    if line_spans and line_spans[0][0] == 0 and line_spans[0][1] == 3 and text.startswith("---"):
        for idx in range(1, len(line_spans)):
            start, end, _nl = line_spans[idx]
            stripped = text[start:end].strip()
            intervals.append((line_spans[0][0], end, "frontmatter"))
            if stripped in {"---", "..."}:
                break
    in_fence = False
    fence_char = ""
    fence_len = 3
    for idx, (start, end, _nl) in enumerate(line_spans):
        line = text[start:end]
        fence_match = FENCE_RE.match(line)
        if in_fence:
            intervals.append((start, end, "code"))
            if line.lstrip().startswith(fence_char * fence_len) and not line.lstrip()[fence_len:].strip(" \t~`"):
                in_fence = False
            continue
        if fence_match:
            marker = fence_match.group(1)
            in_fence = True
            fence_char = marker[0]
            fence_len = len(marker)
            intervals.append((start, end, "code"))
            continue
        if line.startswith("    ") or line.startswith("\t"):
            intervals.append((start, end, "code"))
            continue
        if re.match(r"^\s{0,3}>", line):
            intervals.append((start, end, "quote"))
            continue
    for regex, context in ((HTML_CODE_RE, "code"), (URL_RE, "url"), (MATH_RE, "math"), (INLINE_CODE_RE, "code")):
        for match in regex.finditer(text):
            intervals.append((match.start(), match.end(), context))
    for match in HTML_TAG_RE.finditer(text):
        intervals.append((match.start(), match.end(), "code"))
    # Paired quotes within one physical line.
    for start, end, _nl in line_spans:
        line = text[start:end]
        for opener, closer in (('"', '"'), ("\u201c", "\u201d"), ("\u00ab", "\u00bb"), ("\u2018", "\u2019")):
            i = 0
            while i < len(line):
                if line[i] == opener:
                    j = line.find(closer, i + 1)
                    if j != -1:
                        intervals.append((start + i, start + j + 1, "quote"))
                        i = j + 1
                        continue
                i += 1
    intervals.sort()
    merged: list[tuple[int, int, str]] = []
    for start, end, context in intervals:
        if merged and start <= merged[-1][1]:
            old_start, old_end, old_context = merged[-1]
            merged[-1] = (old_start, max(old_end, end), old_context)
        else:
            merged.append((start, end, context))
    return merged


def _context_at(intervals: list[tuple[int, int, str]], offset: int) -> tuple[str, bool]:
    idx = bisect.bisect_right(intervals, (offset, 10**9, "")) - 1
    if idx >= 0:
        start, end, context = intervals[idx]
        if start <= offset < end:
            return context, True
    return "prose", False


def _tag_sequence_spans(text: str) -> list[tuple[int, int]]:
    return [match.span() for match in TAG_SEQUENCE_RE.finditer(text)]


def _codepoint_name(cp: int) -> str:
    return unicodedata.name(chr(cp), "UNNAMED")


def _make_finding(
    rule: str, severity: str, message: str, text: str, starts: list[int], offset: int,
    length: int, context: str, protected: bool, fixable: bool, fix_action: str,
    codepoint: int | None = None, extra: dict | None = None,
) -> dict:
    line, column = _line_col(starts, offset)
    end_line, end_column = _line_col(starts, offset + max(length, 0))
    finding = {
        "rule": rule,
        "severity": severity,
        "message": message,
        "line": line,
        "column": column,
        "end_line": end_line,
        "end_column": end_column,
        "offset": offset,
        "length": length,
        "context": context,
        "protected": protected,
        "fixable": bool(fixable and not protected),
        "fix_action": fix_action if not protected else "none",
        "snippet": _snippet(text, offset, length),
    }
    if codepoint is not None:
        finding["codepoint"] = f"U+{codepoint:04X}"
        finding["name"] = _codepoint_name(codepoint)
        finding["category"] = unicodedata.category(chr(codepoint))
    if extra:
        finding.update(extra)
    return finding


def _analyse(text: str, source: str = "<text>", config: dict | None = None) -> dict:
    cfg = {
        "scan_protected": False,
        "normalize_spaces": False,
        "keep_bom": False,
        "keep_bidi": False,
    }
    if config:
        cfg.update(config)
    starts = _line_starts(text)
    intervals = _collect_intervals(text)
    tag_spans = _tag_sequence_spans(text)
    tag_positions = set()
    for start, end in tag_spans:
        tag_positions.update(range(start, end))
    findings: list[dict] = []
    pua_done: set[int] = set()
    for idx, ch in enumerate(text):
        cp = ord(ch)
        if idx in pua_done:
            continue
        if _is_pua(cp) or cp == 0xFFFD:
            j = idx
            codepoints = []
            while j < len(text) and (_is_pua(ord(text[j])) or ord(text[j]) == 0xFFFD):
                codepoints.append(f"U+{ord(text[j]):04X}")
                pua_done.add(j)
                j += 1
            context, protected = _context_at(intervals, idx)
            extra = {
                "count": len(codepoints),
                "codepoints": codepoints[:12],
                "note": "Remapped or private-use codepoints cannot be losslessly auto-stripped; recover the original source or inspect visually or with OCR.",
            }
            findings.append(_make_finding(
                "pua_or_font_obfuscation", "warn",
                f"Private-use or replacement character cluster ({len(codepoints)} codepoint(s)). "
                + "Cannot be losslessly auto-stripped; recover the original source or inspect visually/OCR.",
                text, starts, idx, j - idx, context, protected, False, "none",
                codepoint=cp, extra=extra,
            ))
            continue
        if ch in "\t\n\r":
            continue
        rule = None
        severity = "warn"
        message = ""
        fixable = True
        fix_action = "strip"
        if cp == 0xFEFF:
            if idx == 0:
                rule, severity = "encoding.bom", "info"
                message = "U+FEFF leading BOM; invisible at the start of the file."
                fix_action = "none" if cfg.get("keep_bom") else "strip"
            else:
                rule, message = "unicode.zero_width", "U+FEFF interior BOM or zero-width no-break space in text."
        elif cp == 0x200B:
            rule, message = "unicode.zero_width", "U+200B ZERO WIDTH SPACE in text."
        elif cp == 0x2060:
            rule, message = "unicode.zero_width", "U+2060 WORD JOINER in text."
        elif cp == 0x00AD:
            rule, message = "unicode.soft_hyphen", "U+00AD SOFT HYPHEN in text."
        elif cp == 0x202F:
            rule, message = "unicode.narrow_space", "U+202F NARROW NO-BREAK SPACE; review locale typography."
            fixable = bool(cfg.get("normalize_spaces"))
            fix_action = "space" if fixable else "none"
        elif cp in BIDI_OVERRIDES:
            rule = "security.bidi_override" if cp in (0x202D, 0x202E) else "security.bidi_control"
            message = f"U+{cp:04X} {_codepoint_name(cp)} bidi control in text."
            fix_action = "none" if cfg.get("keep_bidi") else "strip"
            fixable = not cfg.get("keep_bidi")
        elif cp in BIDI_MARKS:
            rule, severity, message = "security.bidi_mark", "info", f"U+{cp:04X} {_codepoint_name(cp)} bidi mark; review RTL context."
            fixable, fix_action = False, "none"
        elif cp in (0x2028, 0x2029):
            rule, message = "unicode.line_separator", f"U+{cp:04X} {_codepoint_name(cp)}."
            fix_action = "line"
        elif 0xE0000 <= cp <= 0xE007F and idx not in tag_positions:
            rule, message = "security.tag_characters", f"U+{cp:04X} tag character outside a valid emoji flag sequence."
        elif cp in (0x200C, 0x200D):
            prev_cp = _base_before(text, idx)
            next_cp = ord(text[idx + 1]) if idx + 1 < len(text) else -1
            protected_joiner = (
                _is_indic_or_arabic(prev_cp) or _is_indic_or_arabic(next_cp)
                or _is_emoji_base(prev_cp) or _is_emoji_base(next_cp)
            )
            if protected_joiner:
                continue
            rule, message = "unicode.zwj_zwnj", f"U+{cp:04X} join control outside a protected script or emoji context."
        elif 0xFE00 <= cp <= 0xFE0F or 0xE0100 <= cp <= 0xE01EF:
            prev_cp = _base_before(text, idx)
            previous_is_selector = idx > 0 and (
                0xFE00 <= ord(text[idx - 1]) <= 0xFE0F or 0xE0100 <= ord(text[idx - 1]) <= 0xE01EF
            )
            next_is_selector = idx + 1 < len(text) and (
                0xFE00 <= ord(text[idx + 1]) <= 0xFE0F or 0xE0100 <= ord(text[idx + 1]) <= 0xE01EF
            )
            keycap_selector = (
                cp == 0xFE0F
                and prev_cp >= 0
                and chr(prev_cp) in "0123456789#*"
                and idx + 1 < len(text)
                and ord(text[idx + 1]) == 0x20E3
            )
            valid_selector = (
                cp in (0xFE0E, 0xFE0F)
                and _is_emoji_base(prev_cp)
                and not previous_is_selector
                and not next_is_selector
            )
            if not (valid_selector or keycap_selector):
                rule, severity, message = "unicode.variation_selector", "warn", "Stray or excessive variation selector."
                fixable, fix_action = False, "none"
            else:
                continue
        elif cp < 0x20 or 0x7F <= cp <= 0x9F:
            rule, severity = "unicode.control", "error" if cp in (0x00, 0x1B) else "warn"
            message = f"U+{cp:04X} {_codepoint_name(cp)} control character in text."
        elif _is_noncharacter(cp):
            rule, severity, message = "unicode.noncharacter", "warn", f"U+{cp:04X} noncharacter in text."
            fixable, fix_action = False, "none"
        elif 0xFF01 <= cp <= 0xFF5E or 0x1D400 <= cp <= 0x1D7FF:
            rule, severity, message = "unicode.styled_letters", "info", f"U+{cp:04X} styled or fullwidth letter."
            fixable, fix_action = False, "none"
        if rule is None:
            continue
        context, protected = _context_at(intervals, idx)
        if cp in BIDI_OVERRIDES and not protected:
            nearby = [
                ord(text[k]) for k in range(max(0, idx - 2), min(len(text), idx + 3)) if k != idx
            ]
            if any(_is_rtl_letter(other) for other in nearby):
                protected = True
                context = "rtl"
        if protected and rule not in SECURITY_RULES and not cfg.get("scan_protected"):
            continue
        if protected:
            fixable = False
            fix_action = "none"
        findings.append(_make_finding(
            rule, severity, message, text, starts, idx, 1, context, protected, fixable, fix_action, codepoint=cp,
        ))

    # Mixed-script homoglyphs on prose tokens.
    for match in WORD_RE.finditer(text):
        token = match.group(0)
        if SI_UNIT_RE.fullmatch(token):
            continue
        context, protected = _context_at(intervals, match.start())
        if protected and not (cfg.get("scan_protected") or True):
            continue
        has_latin = any(_in_ranges(ord(c), LATIN_RANGES) for c in token)
        has_cyrillic = any(_in_ranges(ord(c), CYRILLIC_RANGES) for c in token)
        has_greek = any(_in_ranges(ord(c), GREEK_RANGES) for c in token)
        if not has_latin or not (has_cyrillic or has_greek):
            continue
        mapped = [CONFUSABLES.get(c) for c in token if ord(c) > 0x7F]
        if not any(mapped):
            continue
        skeleton = "".join(CONFUSABLES.get(c, unicodedata.normalize("NFKC", c).lower()) for c in token)
        findings.append(_make_finding(
            "security.mixed_script", "warn",
            f"Mixed-script token may contain homoglyphs; skeleton approx '{skeleton}'. Report only.",
            text, starts, match.start(), len(token), context, protected, False, "none",
            extra={"text_escaped": _escape(token), "skeleton": skeleton, "scripts": ["Latin", "Cyrillic" if has_cyrillic else "Greek"]},
        ))

    # Combining mark piles.
    idx = 0
    while idx < len(text):
        if unicodedata.category(text[idx]).startswith("M"):
            idx += 1
            continue
        if not unicodedata.category(text[idx]).startswith("L"):
            idx += 1
            continue
        j = idx + 1
        marks = []
        while j < len(text) and unicodedata.category(text[j]).startswith("M"):
            marks.append(text[j])
            j += 1
        if marks:
            base_cp = ord(text[idx])
            limit = 12 if _is_indic_or_arabic(base_cp) else 4
            repeated = any(marks.count(mark) > 2 for mark in set(marks))
            if len(marks) > limit or repeated:
                context, protected = _context_at(intervals, idx)
                findings.append(_make_finding(
                    "unicode.combining_mark", "warn",
                    f"Unusual combining mark stack ({len(marks)} marks).",
                    text, starts, idx, j - idx, context, protected, False, "none",
                ))
        idx = j

    # Newline summary and finding.
    crlf = text.count("\r\n")
    lf = text.count("\n") - crlf
    cr = text.count("\r") - crlf
    styles = [name for name, count in (("crlf", crlf), ("lf", lf), ("cr", cr)) if count]
    mixed = len(styles) > 1
    if mixed:
        findings.append(_make_finding(
            "newline.mixed", "warn", f"Mixed line endings ({', '.join(styles)}); clean writes LF.",
            text, starts, 0, 0, "file", False, True, "line",
        ))
    findings.sort(key=lambda item: (item["offset"], item["rule"], item["column"]))
    counts = {
        "errors": sum(1 for item in findings if item["severity"] == "error"),
        "warnings": sum(1 for item in findings if item["severity"] == "warn"),
        "infos": sum(1 for item in findings if item["severity"] == "info"),
        "fixable": sum(1 for item in findings if item["fixable"]),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "tool": TOOL_NAME,
        "source": source,
        "unicode_version": unicodedata.unidata_version,
        "encoding": {"name": "utf-8", "bom": text.startswith("\ufeff"), "valid": True},
        "newlines": {
            "style": "mixed" if mixed else (styles[0] if styles else "none"),
            "lf": lf, "crlf": crlf, "cr": cr, "mixed": mixed,
        },
        "summary": {
            "bytes": len(text.encode("utf-8")), "codepoints": len(text),
            "findings": len(findings), **counts,
        },
        "findings": findings,
    }


def analyse(text: str, source: str = "<text>", config: dict | None = None) -> dict:
    """Return a structured hygiene report without modifying text."""
    return _analyse(text, source=source, config=config)


def clean(text: str, config: dict | None = None) -> dict:
    """Return a cleaned copy of text and the findings driving the changes."""
    cfg = {"normalize_spaces": False, "keep_bom": False, "keep_bidi": False}
    if config:
        cfg.update(config)
    report = _analyse(text, source="<text>", config={**cfg, "scan_protected": True})
    remove_offsets = set()
    for finding in report["findings"]:
        if not finding["fixable"]:
            continue
        if finding["fix_action"] == "strip" and finding.get("codepoint"):
            remove_offsets.add(finding["offset"])
    chars = []
    intervals = _collect_intervals(text)
    for idx, ch in enumerate(text):
        if idx in remove_offsets:
            continue
        cp = ord(ch)
        if cp == 0x202F and cfg.get("normalize_spaces"):
            if not _context_at(intervals, idx)[1]:
                chars.append(" ")
                continue
        if cp == 0x2028 and not _context_at(intervals, idx)[1]:
            chars.append("\n")
            continue
        if cp == 0x2029 and not _context_at(intervals, idx)[1]:
            chars.append("\n\n")
            continue
        chars.append(ch)
    cleaned = "".join(chars)
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    if not cfg.get("keep_bom") and cleaned.startswith("\ufeff"):
        cleaned = cleaned[1:]
    changed = cleaned != text
    return {
        "text": cleaned,
        "changed": changed,
        "changed_spans": len(remove_offsets) + (1 if changed else 0),
        "findings": report["findings"],
        "bytes_before": len(text.encode("utf-8")),
        "bytes_after": len(cleaned.encode("utf-8")),
    }


SEVERITY_LABELS = {"error": "ERROR", "warn": "WARN", "info": "INFO"}


def render_text(report: dict) -> str:
    newlines = report["newlines"]
    lines = [
        f"=== humanise hygiene: {report['source']} ===",
        f"Encoding: UTF-8 | BOM: {'yes' if report['encoding']['bom'] else 'no'} | "
        f"Newlines: {newlines['style']} (LF {newlines['lf']}, CRLF {newlines['crlf']}, CR {newlines['cr']})",
    ]
    for finding in report["findings"]:
        location = f"line {finding['line']}:{finding['column']}"
        lines.append(
            f"[{SEVERITY_LABELS.get(finding['severity'], 'INFO')}] {location} {finding['rule']}: {finding['message']}"
        )
        if finding.get("snippet"):
            lines.append(f"        snippet: {finding['snippet']}")
    s = report["summary"]
    if s["findings"]:
        lines.append(
            f"Summary: {s['errors']} error, {s['warnings']} warning, {s['infos']} info finding(s) to review."
        )
    else:
        lines.append("Summary: no hygiene findings.")
    lines.append("Formatting and security hygiene only; not authorship, AI-use, or statistical watermark analysis.")
    return "\n".join(lines)


def render_sarif(report_or_reports) -> str:
    reports = report_or_reports if isinstance(report_or_reports, list) else [report_or_reports]
    rules: dict[str, dict] = {}
    results: list[dict] = []
    level_map = {"error": "error", "warn": "warning", "info": "note"}
    for report in reports:
        for finding in report.get("findings", []):
            rule_id = f"humanise.hygiene.{finding['rule']}"
            rules.setdefault(rule_id, {
                "id": rule_id,
                "name": finding["rule"].replace(".", " ").title(),
                "shortDescription": {"text": finding["rule"]},
            })
            entry = {
                "ruleId": rule_id,
                "level": level_map.get(finding["severity"], "note"),
                "message": {"text": finding["message"]},
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": {"uri": _sarif_uri(str(report.get("source", "<text>")))},
                        "region": {
                            "startLine": finding["line"],
                            "startColumn": finding["column"],
                            "endLine": finding["end_line"],
                            "endColumn": finding["end_column"],
                        },
                    }
                }],
                "properties": {"codepoint": finding.get("codepoint"), "context": finding.get("context"), "fixable": finding.get("fixable")},
            }
            results.append(entry)
    payload = {
        "$schema": "https://docs.oasis-open.org/sarif/sarif/v2.1.0/cs01/schemas/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": "Humanise Hygiene", "version": VERSION,
                "informationUri": "https://github.com/withkeshav/humanise",
                "rules": [rules[key] for key in sorted(rules)],
            }},
            "columnKind": "unicodeCodePoints",
            "results": results,
        }],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def _atomic_write(path: Path, text: str, mode: int | None = None) -> None:
    parent = path.parent
    parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name[-24:]}-", suffix=".tmp", dir=str(parent))
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(temp_path, stat.S_IMODE(mode))
        os.replace(str(temp_path), str(path))
    except Exception:
        try:
            temp_path.unlink()
        except OSError:
            pass
        raise


def _read_file(path: Path) -> tuple[str, str]:
    data = path.read_bytes()
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError(f"{path} is too large ({len(data)} bytes; limit {MAX_INPUT_BYTES})")
    if data.startswith(b"%PDF-"):
        raise ValueError(f"{path} is a PDF; extract text first")
    enc = "utf-8"
    if data.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        enc = "utf-32"
    elif data.startswith((b"\xff\xfe", b"\xfe\xff")):
        enc = "utf-16"
    try:
        text = data.decode(enc)
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path} is not valid {enc}: {exc}") from exc
    if enc in ("utf-16", "utf-32") and not text.startswith("\ufeff"):
        text = "\ufeff" + text
    return text, enc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Detect and safely clean Unicode formatting artifacts and hidden controls.")
    parser.add_argument("files", nargs="*", help="Files to inspect")
    parser.add_argument("--report-only", action="store_true", help="Report findings without writing changes (default)")
    parser.add_argument("--clean", action="store_true", help="Print or write cleaned text")
    parser.add_argument("--in-place", action="store_true", help="Rewrite files atomically with --clean")
    parser.add_argument("--output", metavar="PATH", help="Write cleaned text to PATH with --clean")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    parser.add_argument("--sarif", action="store_true", help="Print SARIF 2.1.0 report")
    parser.add_argument("--fail-on-findings", action="store_true", help="Exit 1 when warn or error findings are present")
    parser.add_argument("--scan-protected", action="store_true", help="Include non-security findings inside protected regions")
    parser.add_argument("--normalize-spaces", action="store_true", help="Convert U+202F narrow no-break spaces in prose to spaces")
    parser.add_argument("--keep-bom", action="store_true", help="Keep a leading BOM when cleaning")
    parser.add_argument("--keep-bidi", action="store_true", help="Do not strip bidi controls when cleaning")
    parser.add_argument("--config", metavar="FILE", help="JSON config file with a hygiene object")
    args = parser.parse_args(argv)
    if not args.files:
        parser.error("at least one FILE is required")
    if args.json and args.sarif:
        parser.error("use either --json or --sarif, not both")
    if args.clean and args.in_place and args.output:
        parser.error("use either --in-place or --output, not both")
    if args.clean and (args.json or args.sarif) and not (args.in_place or args.output):
        parser.error("--clean with --json or --sarif needs --in-place or --output")
    if (args.in_place or args.output) and not args.clean:
        parser.error("--in-place and --output require --clean")
    if args.clean and len(args.files) != 1 and not args.in_place:
        parser.error("--clean without --in-place accepts one file")
    config = {"scan_protected": args.scan_protected, "normalize_spaces": args.normalize_spaces, "keep_bom": args.keep_bom, "keep_bidi": args.keep_bidi}
    if args.config:
        try:
            raw = json.loads(Path(args.config).read_text(encoding="utf-8"))
            section = raw.get("hygiene", raw) if isinstance(raw, dict) else raw
            if not isinstance(section, dict):
                raise ValueError("config must contain an object or a hygiene object")
            config.update(section)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"hygiene.py: config error: {exc}", file=sys.stderr)
            return 2
    reports = []
    exit_code = 0
    for name in args.files:
        path = Path(name)
        if not path.is_file():
            print(f"hygiene.py: file not found: {name}", file=sys.stderr)
            return 2
        try:
            text, _enc = _read_file(path)
        except (OSError, ValueError) as exc:
            print(f"hygiene.py: {exc}", file=sys.stderr)
            return 2
        if args.clean:
            if args.in_place and (_enc != "utf-8" or path.is_symlink()):
                reason = "non-UTF-8 input" if _enc != "utf-8" else "symlink input"
                print(f"hygiene.py: refusing --in-place on {reason}: {name}", file=sys.stderr)
                return 2
            if args.output and Path(args.output).is_symlink():
                print(f"hygiene.py: refusing to overwrite symlink output: {args.output}", file=sys.stderr)
                return 2
            cleaned = clean(text, config=config)
            out_text = cleaned["text"]
            if args.in_place:
                try:
                    mode = path.stat().st_mode
                    _atomic_write(path, out_text, mode)
                except OSError as exc:
                    print(f"hygiene.py: write error: {exc}", file=sys.stderr)
                    return 2
            elif args.output:
                try:
                    _atomic_write(Path(args.output), out_text)
                except OSError as exc:
                    print(f"hygiene.py: write error: {exc}", file=sys.stderr)
                    return 2
            else:
                sys.stdout.write(out_text)
                if out_text and not out_text.endswith("\n"):
                    pass
            if args.json or args.sarif:
                report = analyse(text, source=str(path), config=config)
                report["fix"] = {
                    "applied": True, "changed_spans": cleaned["changed_spans"],
                    "bytes_before": cleaned["bytes_before"], "bytes_after": cleaned["bytes_after"],
                }
                reports.append(report)
            else:
                report = analyse(text, source=str(path), config=config)
                if args.in_place or args.output:
                    print(render_text(report), file=sys.stderr)
                if args.fail_on_findings and any(item["severity"] in {"warn", "error"} for item in report["findings"]):
                    exit_code = 1
            continue
        report = analyse(text, source=str(path), config=config)
        reports.append(report)
        if args.fail_on_findings and any(item["severity"] in {"warn", "error"} for item in report["findings"]):
            exit_code = 1
    if args.json:
        payload = reports if len(reports) != 1 else reports[0]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    elif args.sarif:
        print(render_sarif(reports))
    elif not args.clean:
        for idx, report in enumerate(reports):
            if idx:
                print()
            print(render_text(report))
    return exit_code


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
