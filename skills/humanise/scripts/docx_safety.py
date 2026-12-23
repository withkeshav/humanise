#!/usr/bin/env python3
"""Shared read-only safety checks for .docx ZIP and XML inputs.

Used by the metadata inspector and the Word redline exporter so both enforce
the same entry, decompression, path, and XML entity limits. Standard library
only, no network calls, and no writes to input files.
"""

from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
import xml.parsers.expat as expat

MAX_ENTRIES = 2000
MAX_PART_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024

BIDI_CONTROLS = {
    "\u061c", "\u200b", "\u200c", "\u200d", "\u200e", "\u200f",
    "\u202a", "\u202b", "\u202c", "\u202d", "\u202e", "\u2060",
    "\u2066", "\u2067", "\u2068", "\u2069", "\ufeff",
}


def _escape_control(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif code < 0x20 or 0x7F <= code <= 0x9F or ch in BIDI_CONTROLS or code in (0x2028, 0x2029):
            out.append("\\u%04x" % code if code <= 0xFFFF else "\\U%08x" % code)
        else:
            out.append(ch)
    return "".join(out)


def validate_zip_name(name: str) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError("docx contains an empty ZIP entry name")
    if "\\" in name or name.startswith("/") or re.match(r"^[A-Za-z]:", name) or "\x00" in name:
        raise ValueError("docx contains an unsafe ZIP entry path")
    if any(ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F or ch in BIDI_CONTROLS for ch in name):
        raise ValueError("docx contains a ZIP entry name with control or bidi characters")
    segments = name.split("/")
    check_segments = segments[:-1] if name.endswith("/") and segments[-1] == "" else segments
    if any(segment in ("", ".", "..") for segment in check_segments):
        raise ValueError("docx contains an unsafe ZIP entry path")


def validate_zip_info(info, seen: set, declared_total: int) -> int:
    name = info.filename
    validate_zip_name(name)
    if name in seen:
        raise ValueError("docx contains duplicate ZIP entry names")
    seen.add(name)
    if info.flag_bits & 0x1 or info.flag_bits & 0x40:
        raise ValueError("encrypted ZIP entries are not supported")
    if info.file_size > MAX_PART_BYTES:
        raise ValueError(f"docx ZIP entry exceeds the single-part limit: {_escape_control(name)}")
    declared_total += info.file_size
    if declared_total > MAX_TOTAL_BYTES:
        raise ValueError("docx ZIP contents exceed the total uncompressed limit")
    return declared_total


def validate_zip_infos(infos, *, max_entries: int = MAX_ENTRIES) -> None:
    if len(infos) > max_entries:
        raise ValueError(f"docx has too many ZIP entries (limit {max_entries})")
    seen = set()
    total = 0
    for info in infos:
        total = validate_zip_info(info, seen, total)


def read_zip_entry(archive: zipfile.ZipFile, info) -> bytes:
    try:
        with archive.open(info, "r") as handle:
            data = handle.read(MAX_PART_BYTES + 1)
    except (RuntimeError, NotImplementedError, zipfile.BadZipFile, EOFError, OSError, ValueError) as exc:
        raise ValueError(f"cannot read ZIP entry {_escape_control(info.filename)}: {exc}") from exc
    if len(data) > MAX_PART_BYTES:
        raise ValueError(f"docx ZIP entry exceeds the single-part limit: {_escape_control(info.filename)}")
    return data


def parse_xml(data: bytes, name: str):
    """Parse XML and reject any DOCTYPE or entity declaration, regardless of encoding."""
    parser = expat.ParserCreate()

    def reject(*_args):
        raise ValueError(f"XML in {_escape_control(name)} contains a DOCTYPE or ENTITY declaration")

    parser.StartDoctypeDeclHandler = reject
    parser.EntityDeclHandler = reject
    parser.UnparsedEntityDeclHandler = reject
    parser.ExternalEntityRefHandler = reject
    parser.NotationDeclHandler = reject
    try:
        parser.Parse(data, True)
    except ValueError:
        raise
    except expat.ExpatError as exc:
        raise ValueError(f"{_escape_control(name)} is not valid XML: {exc}") from exc
    try:
        return ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValueError(f"{_escape_control(name)} is not valid XML: {exc}") from exc


def ensure_xml_safe_text(text: str, label: str = "text") -> str:
    """Reject characters that are not legal in XML 1.0."""
    for ch in text:
        code = ord(ch)
        if code in (0x9, 0xA, 0xD):
            continue
        if code < 0x20 or 0xD800 <= code <= 0xDFFF or code in (0xFFFE, 0xFFFF):
            raise ValueError(f"{label} contains XML-illegal character U+{code:04X}")
    return text
