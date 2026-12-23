#!/usr/bin/env python3
"""Read-only metadata and export-provenance inspector for .docx and Markdown.

Usage:
    python metadata_check.py FILE [--json] [--redact] [--include-text] [--fail-on-findings]

The inspector reads a single file as bytes, never writes files, extracts
nothing to disk, makes no network calls, and starts no subprocesses. For .docx
it reads OOXML package parts through zipfile and xml.etree.ElementTree only.
For Markdown it parses a conservative subset of frontmatter and scans for HTML
comments outside fenced code blocks.

Metadata is not proof of authorship or AI use. It can be forged, incomplete,
or stale, and may contain private information.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import posixpath
import re
import sys
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True

SCHEMA_VERSION = 1

MAX_ENTRIES = 2000
MAX_PART_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_LIST_ITEMS = 200
MAX_TEXT_ITEMS = 200
MAX_VALUE_CHARS = 500

CFB_MAGIC = bytes.fromhex("D0CF11E0A1B11AE1")

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = "{" + W_NS + "}"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
R = "{" + R_NS + "}"
W15_NS = "http://schemas.microsoft.com/office/word/2012/wordml"
W15 = "{" + W15_NS + "}"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

CORE_FIELDS = (
    "title",
    "subject",
    "creator",
    "keywords",
    "description",
    "lastModifiedBy",
    "revision",
    "category",
    "contentStatus",
    "identifier",
    "language",
    "created",
    "modified",
    "lastPrinted",
    "version",
)

APP_FIELDS = (
    "Application",
    "AppVersion",
    "Company",
    "Manager",
    "Template",
    "TotalTime",
    "Pages",
    "Words",
    "Characters",
    "Lines",
    "Paragraphs",
)

REVISION_LOCALS = (
    "ins",
    "del",
    "moveFrom",
    "moveTo",
    "rPrChange",
    "pPrChange",
    "sectPrChange",
    "tblPrChange",
    "trPrChange",
    "tcPrChange",
    "tblGridChange",
    "numberingChange",
    "cellIns",
    "cellDel",
    "cellMerge",
)
REVISION_TAGS = tuple("w:" + name for name in REVISION_LOCALS)
REVISION_LOCAL_SET = set(REVISION_LOCALS)

PROVENANCE_KEYS = {
    "author",
    "authors",
    "creator",
    "owner",
    "maintainer",
    "contributor",
    "contributors",
    "editor",
    "last_modified_by",
    "lastmodifiedby",
    "company",
    "organization",
    "organisation",
    "manager",
    "publisher",
    "copyright",
    "provenance",
    "source",
    "sources",
    "origin",
    "draft_origin",
    "ai",
    "ai_use",
    "ai_used",
    "ai_model",
    "ai_tool",
    "model",
    "tool",
    "generator",
    "created",
    "modified",
    "date",
    "last_modified",
    "last_printed",
    "revision",
    "version",
    "status",
    "disclosure",
    "human_review",
    "reviewed",
    "review",
    "license",
    "licence",
    "identifier",
}

BIDI_CONTROLS = {
    "\u061c",
    "\u200b",
    "\u200c",
    "\u200d",
    "\u200e",
    "\u200f",
    "\u202a",
    "\u202b",
    "\u202c",
    "\u202d",
    "\u202e",
    "\u2060",
    "\u2066",
    "\u2067",
    "\u2068",
    "\u2069",
    "\ufeff",
}

TOP_KEY_RE = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_.-]*)\s*:(.*)$")
ANCHOR_TOKEN_RE = re.compile(r"(?:^|[\s\[,{])([&*][A-Za-z0-9_.-]+)")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
XML_DECLARATION_RE = re.compile(rb"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)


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


def _clip(text: str, limit: int = MAX_VALUE_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "... [truncated]"


def _redact_value(value) -> str:
    text = value if isinstance(value, str) else str(value)
    digest = hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:8]
    kind = "str" if isinstance(value, str) else type(value).__name__
    return f"[redacted {kind} len={len(text)} sha256={digest}]"


def _safe_value(value, redact: bool = False, limit: int = MAX_VALUE_CHARS):
    if value is None:
        return None
    if redact:
        return _redact_value(value)
    return _clip(_escape_control(str(value)), limit)


def _local(tag) -> str:
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _ns(tag) -> str:
    if isinstance(tag, str) and tag.startswith("{") and "}" in tag:
        return tag[1:].split("}", 1)[0]
    return ""


def _get_attr_local(element, name: str) -> str:
    for key, value in element.attrib.items():
        if _local(key) == name:
            return value
    return ""


def _type_tail(type_url: str) -> str:
    return type_url.rstrip("/").rsplit("/", 1)[-1]


def _read_file_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise ValueError(f"cannot read file: {exc}") from exc


def _finding(rule: str, message: str, details=None) -> dict:
    item = {"rule": rule, "severity": "warn", "message": message}
    if details:
        item["details"] = details
    return item


def _export_risks(kind: str) -> list:
    if kind == "docx":
        drops = ["document properties", "comments", "tracked changes", "RSID attributes"]
        return [
            {
                "target": "markdown",
                "likely_drops": list(drops),
                "message": "DOCX to Markdown likely drops document properties, comments, tracked changes, and RSID attributes.",
            },
            {
                "target": "plain_text",
                "likely_drops": list(drops),
                "message": "DOCX to plain text likely drops document properties, comments, tracked changes, and RSID attributes.",
            },
            {
                "target": "pdf",
                "likely_drops": list(drops),
                "message": "DOCX to PDF likely drops document properties, comments, tracked changes, and RSID attributes.",
            },
        ]
    drops = ["frontmatter", "HTML comments"]
    return [
        {
            "target": "pdf",
            "likely_drops": list(drops),
            "message": "Markdown to PDF likely drops frontmatter and HTML comments.",
        },
        {
            "target": "html",
            "likely_drops": list(drops),
            "message": "Markdown to HTML likely drops frontmatter and HTML comments.",
        },
        {
            "target": "plain_text",
            "likely_drops": list(drops),
            "message": "Markdown to plain text likely drops frontmatter and HTML comments.",
        },
    ]


class _DocxPackage:
    """Read-only validated view over a .docx ZIP package."""

    def __init__(self, raw: bytes):
        self._raw = raw
        self._archive = None
        self._infos = {}
        self._cache = {}
        self._validate()

    def _validate(self) -> None:
        try:
            archive = zipfile.ZipFile(io.BytesIO(self._raw), "r")
        except (zipfile.BadZipFile, OSError, ValueError) as exc:
            raise ValueError(f"not a valid .docx ZIP package: {exc}") from exc
        try:
            infos = archive.infolist()
            if len(infos) > MAX_ENTRIES:
                raise ValueError(f"docx has too many ZIP entries (limit {MAX_ENTRIES})")
            seen = set()
            total = 0
            for info in infos:
                name = info.filename
                if not isinstance(name, str) or not name:
                    raise ValueError("docx contains an empty ZIP entry name")
                if name in seen:
                    raise ValueError("docx contains duplicate ZIP entry names")
                seen.add(name)
                if "\\" in name or name.startswith("/") or re.match(r"^[A-Za-z]:", name) or "\x00" in name:
                    raise ValueError("docx contains an unsafe ZIP entry path")
                if any(ord(ch) < 0x20 or 0x7F <= ord(ch) <= 0x9F or ch in BIDI_CONTROLS for ch in name):
                    raise ValueError("docx contains a ZIP entry name with control or bidi characters")
                segments = name.split("/")
                check_segments = segments[:-1] if name.endswith("/") and segments[-1] == "" else segments
                if any(segment in ("", ".", "..") for segment in check_segments):
                    raise ValueError("docx contains an unsafe ZIP entry path")
                if info.flag_bits & 0x1 or info.flag_bits & 0x40:
                    raise ValueError("encrypted ZIP entries are not supported")
                if info.file_size > MAX_PART_BYTES:
                    raise ValueError(f"docx ZIP entry exceeds the single-part limit: {_escape_control(name)}")
                total += info.file_size
                if total > MAX_TOTAL_BYTES:
                    raise ValueError("docx ZIP contents exceed the total uncompressed limit")
                self._infos[name] = info
        except Exception:
            archive.close()
            raise
        self._archive = archive
        self.names = sorted(name for name in self._infos if not name.endswith("/"))

    def has(self, name: str) -> bool:
        if not name:
            return False
        return name in self._infos and not name.endswith("/")

    def read(self, name: str) -> bytes:
        if name in self._cache:
            return self._cache[name]
        info = self._infos.get(name)
        if info is None or name.endswith("/"):
            raise KeyError(name)
        try:
            with self._archive.open(info, "r") as handle:
                data = handle.read(MAX_PART_BYTES + 1)
        except (RuntimeError, NotImplementedError, zipfile.BadZipFile, EOFError, OSError, ValueError) as exc:
            raise ValueError(f"cannot read ZIP entry {_escape_control(name)}: {exc}") from exc
        if len(data) > MAX_PART_BYTES:
            raise ValueError(f"docx ZIP entry exceeds the single-part limit: {_escape_control(name)}")
        self._cache[name] = data
        return data

    def xml(self, name: str):
        key = ("xml", name)
        if key in self._cache:
            return self._cache[key]
        data = self.read(name)
        if XML_DECLARATION_RE.search(data):
            raise ValueError(f"XML in {_escape_control(name)} contains a DOCTYPE or ENTITY declaration")
        try:
            root = ET.fromstring(data)
        except ET.ParseError as exc:
            raise ValueError(f"{_escape_control(name)} is not valid XML: {exc}") from exc
        self._cache[key] = root
        return root


def _resolve_target(source_part: str, target: str):
    target = target.split("#", 1)[0]
    if not target:
        return source_part
    if "\\" in target:
        return None
    if target.startswith("/"):
        candidate = target.lstrip("/")
    else:
        base = posixpath.dirname(source_part)
        candidate = posixpath.join(base, target) if base else target
    normalized = posixpath.normpath(candidate)
    if normalized in ("", ".", "..") or normalized.startswith("../") or normalized.startswith("/"):
        return None
    return normalized


def _rels_path_for(part: str) -> str:
    directory, base = posixpath.split(part)
    if directory:
        return directory + "/_rels/" + base + ".rels"
    return "_rels/" + base + ".rels"


def _rels_source_part(rels_name: str) -> str:
    if rels_name == "_rels/.rels":
        return ""
    marker = "/_rels/"
    if marker in rels_name:
        prefix, rest = rels_name.split(marker, 1)
        if rest.endswith(".rels"):
            return prefix + "/" + rest[:-5]
    if rels_name.startswith("_rels/") and rels_name.endswith(".rels"):
        return rels_name[len("_rels/"):-5]
    return ""


def _parse_rels(package: _DocxPackage, rels_name: str) -> list:
    if not package.has(rels_name):
        return []
    root = package.xml(rels_name)
    items = []
    for element in list(root):
        if _local(element.tag) != "Relationship":
            continue
        items.append(
            {
                "id": element.attrib.get("Id", ""),
                "type": element.attrib.get("Type", ""),
                "target": element.attrib.get("Target", ""),
                "target_mode": element.attrib.get("TargetMode", ""),
            }
        )
    return items


def _rel_target(package: _DocxPackage, rels: list, source_part: str, tail: str, fallback: str):
    for rel in rels:
        if rel["target_mode"].lower() == "external":
            continue
        if _type_tail(rel["type"]) != tail:
            continue
        resolved = _resolve_target(source_part, rel["target"])
        if resolved and package.has(resolved):
            return resolved
    if fallback and package.has(fallback):
        return fallback
    return None


def _vector_items(element) -> list:
    vector = None
    for node in element.iter():
        if _local(node.tag) == "vector":
            vector = node
            break
    if vector is None:
        return []
    return ["".join(child.itertext()).strip() for child in list(vector)]


def _direct_child(root, name: str):
    for child in list(root):
        if _local(child.tag) == name:
            return child
    return None


def _inspect_core(package: _DocxPackage, core_path, redact: bool) -> dict:
    result = {"present": False, "path": core_path, "fields": {}, "fields_present": []}
    if not core_path or not package.has(core_path):
        return result
    root = package.xml(core_path)
    raw_fields = {}
    for child in list(root):
        name = _local(child.tag)
        if name in CORE_FIELDS and name not in raw_fields:
            raw_fields[name] = "".join(child.itertext()).strip()
    fields = {}
    for name in CORE_FIELDS:
        if name in raw_fields:
            value = _safe_value(raw_fields[name], redact)
            fields[name] = value
            result[name] = value
    result["present"] = True
    result["fields"] = fields
    result["fields_present"] = [name for name in CORE_FIELDS if name in fields]
    return result


def _inspect_app(package: _DocxPackage, app_path, redact: bool) -> dict:
    result = {
        "present": False,
        "path": app_path,
        "fields": {},
        "heading_pairs": [],
        "titles_of_parts": [],
        "titles_count": 0,
        "titles_truncated": False,
    }
    if not app_path or not package.has(app_path):
        return result
    root = package.xml(app_path)
    raw_fields = {}
    for child in list(root):
        name = _local(child.tag)
        if name in APP_FIELDS and name not in raw_fields:
            raw_fields[name] = "".join(child.itertext()).strip()
    fields = {}
    for name in APP_FIELDS:
        if name in raw_fields:
            value = _safe_value(raw_fields[name], redact)
            fields[name] = value
            result[name] = value
    result["present"] = True
    result["fields"] = fields
    heading = _direct_child(root, "HeadingPairs")
    if heading is not None:
        items = _vector_items(heading)
        for index in range(0, len(items) - 1, 2):
            label = _safe_value(items[index], redact)
            count_raw = items[index + 1]
            try:
                count = int(count_raw)
            except (TypeError, ValueError):
                count = _safe_value(count_raw, redact)
            result["heading_pairs"].append({"label": label, "count": count})
    titles = _direct_child(root, "TitlesOfParts")
    if titles is not None:
        items = _vector_items(titles)
        result["titles_count"] = len(items)
        capped = items[:MAX_LIST_ITEMS]
        result["titles_of_parts"] = [_safe_value(item, redact) for item in capped]
        result["titles_truncated"] = len(items) > len(capped)
    return result


def _inspect_custom(package: _DocxPackage, custom_path, redact: bool) -> dict:
    result = {"present": False, "path": custom_path, "properties": [], "count": 0, "truncated": False}
    if not custom_path or not package.has(custom_path):
        return result
    root = package.xml(custom_path)
    result["present"] = True
    total = 0
    for child in list(root):
        if _local(child.tag) != "property":
            continue
        total += 1
        if len(result["properties"]) >= MAX_ENTRIES:
            result["truncated"] = True
            continue
        name_raw = child.attrib.get("name", "")
        pid_raw = child.attrib.get("pid", "")
        type_name = "empty"
        texts = []
        first = True
        for sub in list(child):
            if first:
                type_name = _local(sub.tag)
                first = False
            texts.append("".join(sub.itertext()))
        value_raw = "".join(texts)
        result["properties"].append(
            {
                "name": _safe_value(name_raw, False),
                "pid": _safe_value(pid_raw, False),
                "type": _safe_value(type_name, False),
                "value": _safe_value(value_raw, redact),
            }
        )
    result["count"] = total
    return result


def _on_off(root, name: str) -> bool:
    element = root.find(W + name)
    if element is None:
        return False
    value = element.attrib.get(W + "val")
    if value is None:
        return True
    return value.strip().lower() not in ("0", "false", "off", "no")


def _inspect_settings(package: _DocxPackage, settings_path, doc_rels: list, document_path, redact: bool) -> dict:
    result = {
        "present": False,
        "path": settings_path,
        "rsid_root": None,
        "rsid_count": 0,
        "rsid_unique_count": 0,
        "document_protection": {"present": False},
        "document_protection_present": False,
        "track_revisions": False,
        "attached_template": {"present": False, "rel_id": None, "target": None},
        "mail_merge": {"present": False},
        "doc_vars": {"present": False, "count": 0, "items": [], "truncated": False},
        "remove_personal_information": False,
        "remove_date_and_time": False,
    }
    if not settings_path or not package.has(settings_path):
        return result
    root = package.xml(settings_path)
    result["present"] = True
    rsid_root = root.find(W + "rsidRoot")
    if rsid_root is not None:
        result["rsid_root"] = _safe_value(rsid_root.attrib.get(W + "val", ""), redact)
    rsid_values = []
    for element in root.findall(W + "rsid"):
        rsid_values.append(element.attrib.get(W + "val", ""))
    result["rsid_count"] = len(rsid_values)
    result["rsid_unique_count"] = len({value for value in rsid_values if value})
    protection = root.find(W + "documentProtection")
    if protection is not None:
        result["document_protection"] = {"present": True}
        result["document_protection_present"] = True
    result["track_revisions"] = _on_off(root, "trackRevisions")
    template = root.find(W + "attachedTemplate")
    if template is not None:
        rel_id = template.attrib.get(R + "id", "")
        target = None
        if rel_id:
            for rel in doc_rels:
                if rel["id"] == rel_id and rel["target_mode"].lower() != "external":
                    target = _resolve_target(document_path or "", rel["target"])
                    break
        result["attached_template"] = {
            "present": True,
            "rel_id": _safe_value(rel_id, False),
            "target": _safe_value(target, redact) if target is not None else None,
        }
    if root.find(W + "mailMerge") is not None:
        result["mail_merge"] = {"present": True}
    doc_vars = root.find(W + "docVars")
    if doc_vars is not None:
        items = []
        count = 0
        for var in doc_vars.findall(W + "docVar"):
            count += 1
            if len(items) < MAX_ENTRIES:
                items.append(
                    {
                        "name": _safe_value(var.attrib.get(W + "name", ""), False),
                        "value": _safe_value(var.attrib.get(W + "val", ""), redact),
                    }
                )
        result["doc_vars"] = {
            "present": True,
            "count": count,
            "items": items,
            "truncated": count > len(items),
        }
    result["remove_personal_information"] = _on_off(root, "removePersonalInformation")
    result["remove_date_and_time"] = _on_off(root, "removeDateAndTime")
    return result


def _rsid_stats(root) -> tuple:
    attributes = 0
    values = set()
    for element in root.iter():
        for key, value in element.attrib.items():
            if _local(key).lower().startswith("rsid"):
                attributes += 1
                if value:
                    values.add(value)
    return attributes, len(values), values


def _collect_tracked_text(element) -> str:
    parts = []
    for node in element.iter():
        if _ns(node.tag) == W_NS and _local(node.tag) in ("t", "delText") and node.text:
            parts.append(node.text)
    return "".join(parts)


def _collect_comment_text(element) -> str:
    parts = []
    for node in element.iter():
        if _ns(node.tag) == W_NS and _local(node.tag) == "t" and node.text:
            parts.append(node.text)
    return "".join(parts)


def _inspect_revisions(package: _DocxPackage, parts: list, include_text: bool, redact: bool) -> dict:
    counts = {tag: 0 for tag in REVISION_TAGS}
    total = 0
    authors_raw = set()
    by_author_raw = {}
    dates = []
    by_part = {}
    tracked_text = []
    tracked_text_truncated = False
    for part in parts:
        if not package.has(part):
            continue
        root = package.xml(part)
        part_counts = {}
        for element in root.iter():
            if _ns(element.tag) != W_NS:
                continue
            local = _local(element.tag)
            if local not in REVISION_LOCAL_SET:
                continue
            tag = "w:" + local
            counts[tag] += 1
            total += 1
            part_counts[tag] = part_counts.get(tag, 0) + 1
            author = element.attrib.get(W + "author")
            if author:
                authors_raw.add(author)
                by_author_raw[author] = by_author_raw.get(author, 0) + 1
            date = element.attrib.get(W + "date")
            if date:
                dates.append(date)
            if include_text and local in ("ins", "del", "moveFrom", "moveTo"):
                text = _collect_tracked_text(element)
                if text:
                    if len(tracked_text) < MAX_TEXT_ITEMS:
                        tracked_text.append({"part": part, "type": tag, "text": _safe_value(text, redact)})
                    else:
                        tracked_text_truncated = True
        if part_counts:
            by_part[part] = {tag: part_counts[tag] for tag in REVISION_TAGS if tag in part_counts}
    safe_authors = sorted({_safe_value(author, redact) for author in authors_raw})
    combined = {}
    for raw_author in sorted(authors_raw):
        key = _safe_value(raw_author, redact)
        combined[key] = combined.get(key, 0) + by_author_raw[raw_author]
    by_author = {key: combined[key] for key in sorted(combined)}
    earliest = _safe_value(min(dates), redact) if dates else None
    latest = _safe_value(max(dates), redact) if dates else None
    result = {
        "counts": counts,
        "total": total,
        "authors": safe_authors,
        "by_author": by_author,
        "earliest_date": earliest,
        "latest_date": latest,
        "dates": {"earliest": earliest, "latest": latest},
        "by_part": {part: by_part[part] for part in sorted(by_part)},
    }
    if include_text:
        result["tracked_text"] = tracked_text
        result["tracked_text_truncated"] = tracked_text_truncated
    return result


def _inspect_comments(package: _DocxPackage, comments_path, flags: dict, include_text: bool, redact: bool) -> dict:
    result = {
        "present": False,
        "path": comments_path,
        "count": 0,
        "authors": [],
        "by_author": {},
        "initials": [],
        "dates": {"earliest": None, "latest": None},
        "commentsExtended_present": flags["extended"],
        "commentsIds_present": flags["ids"],
        "commentsExtensible_present": flags["extensible"],
    }
    if not comments_path or not package.has(comments_path):
        return result
    root = package.xml(comments_path)
    result["present"] = True
    authors_raw = set()
    by_author_raw = {}
    initials_raw = set()
    dates = []
    items = []
    truncated = False
    count = 0
    for child in list(root):
        if _ns(child.tag) != W_NS or _local(child.tag) != "comment":
            continue
        count += 1
        author = child.attrib.get(W + "author", "")
        initials = child.attrib.get(W + "initials", "")
        date = child.attrib.get(W + "date", "")
        if author:
            authors_raw.add(author)
            by_author_raw[author] = by_author_raw.get(author, 0) + 1
        if initials:
            initials_raw.add(initials)
        if date:
            dates.append(date)
        if include_text:
            if len(items) < MAX_TEXT_ITEMS:
                items.append(
                    {
                        "id": _safe_value(child.attrib.get(W + "id", ""), False),
                        "author": _safe_value(author, redact),
                        "date": _safe_value(date, redact),
                        "text": _safe_value(_collect_comment_text(child), redact),
                    }
                )
            else:
                truncated = True
    result["count"] = count
    result["authors"] = sorted({_safe_value(author, redact) for author in authors_raw})
    combined = {}
    for raw_author in sorted(authors_raw):
        key = _safe_value(raw_author, redact)
        combined[key] = combined.get(key, 0) + by_author_raw[raw_author]
    result["by_author"] = {key: combined[key] for key in sorted(combined)}
    result["initials"] = sorted({_safe_value(initials, redact) for initials in initials_raw})
    result["dates"] = {
        "earliest": _safe_value(min(dates), redact) if dates else None,
        "latest": _safe_value(max(dates), redact) if dates else None,
    }
    if include_text:
        result["items"] = items
        result["items_truncated"] = truncated
    return result


def _inspect_people(package: _DocxPackage, people_path, redact: bool) -> dict:
    result = {"present": False, "path": people_path, "count": 0, "authors": [], "user_id_present": False}
    if not people_path or not package.has(people_path):
        return result
    root = package.xml(people_path)
    result["present"] = True
    authors_raw = set()
    count = 0
    user_id_present = False
    for element in root.iter():
        local = _local(element.tag)
        if local == "person":
            count += 1
            author = _get_attr_local(element, "author")
            if author:
                authors_raw.add(author)
        for key, value in element.attrib.items():
            if _local(key) == "userId" and value:
                user_id_present = True
    result["count"] = count
    result["authors"] = sorted({_safe_value(author, redact) for author in authors_raw})
    result["user_id_present"] = user_id_present
    return result


def _inspect_content_types(package: _DocxPackage) -> dict:
    result = {
        "present": False,
        "path": "[Content_Types].xml",
        "override_count": 0,
        "default_count": 0,
        "macro_content_types": [],
        "macro_enabled_content_type": False,
    }
    if not package.has("[Content_Types].xml"):
        return result
    root = package.xml("[Content_Types].xml")
    result["present"] = True
    overrides = []
    defaults = []
    for child in list(root):
        local = _local(child.tag)
        if local == "Override":
            overrides.append((child.attrib.get("PartName", ""), child.attrib.get("ContentType", "")))
        elif local == "Default":
            defaults.append((child.attrib.get("Extension", ""), child.attrib.get("ContentType", "")))
    result["override_count"] = len(overrides)
    result["default_count"] = len(defaults)
    macro_entries = []
    macro_enabled = False
    tokens = ("macroenabled", "vbaproject", "vbadata", "activex", "word.vba")
    for part, content_type in overrides:
        lowered = content_type.lower()
        if any(token in lowered for token in tokens):
            macro_entries.append(
                {
                    "part": _safe_value(part, False),
                    "content_type": _safe_value(content_type, False),
                }
            )
        if "macroenabled" in lowered:
            macro_enabled = True
    for extension, content_type in defaults:
        lowered = content_type.lower()
        if any(token in lowered for token in tokens):
            macro_entries.append(
                {
                    "part": "*." + _safe_value(extension, False),
                    "content_type": _safe_value(content_type, False),
                }
            )
        if "macroenabled" in lowered:
            macro_enabled = True
    result["macro_content_types"] = macro_entries
    result["macro_enabled_content_type"] = macro_enabled
    return result


def _inspect_relationships(package: _DocxPackage, redact: bool) -> dict:
    rels_parts = sorted(
        name
        for name in package.names
        if name == "_rels/.rels" or (name.endswith(".rels") and (name.startswith("_rels/") or "/_rels/" in name))
    )
    external = []
    dangling = []
    for rels_name in rels_parts:
        source_part = _rels_source_part(rels_name)
        for rel in _parse_rels(package, rels_name):
            type_text = _safe_value(rel["type"], False)
            if rel["target_mode"].lower() == "external":
                external.append(
                    {
                        "part": rels_name,
                        "source": source_part,
                        "id": _safe_value(rel["id"], False),
                        "type": type_text,
                        "target": _safe_value(rel["target"], redact),
                    }
                )
            else:
                resolved = _resolve_target(source_part, rel["target"])
                if resolved is None or not package.has(resolved):
                    dangling.append(
                        {
                            "part": rels_name,
                            "source": source_part,
                            "id": _safe_value(rel["id"], False),
                            "type": type_text,
                            "target": _safe_value(rel["target"], redact),
                        }
                    )
    return {"external": external, "dangling_internal": dangling, "rels_parts": rels_parts}


def _inspect_package_features(package: _DocxPackage, content_types: dict, relationships: dict) -> dict:
    names = package.names
    lowered = [(name, name.lower()) for name in names]
    custom_xml = sorted(
        name
        for name, low in lowered
        if low.startswith("customxml/") and "/_rels/" not in low and not low.endswith(".rels")
    )
    embedded = sorted(
        name
        for name, low in lowered
        if "/embeddings/" in "/" + low
        or "/objects/" in "/" + low
        or "oleobject" in posixpath.basename(low)
    )
    vba = sorted(
        name
        for name, low in lowered
        if "vbaproject" in low or "vbadata" in low or "/vba/" in "/" + low
    )
    active_x = sorted(name for name, low in lowered if "/activex/" in "/" + low)
    macro_parts = sorted(set(vba) | set(active_x))
    signatures = sorted(
        name
        for name, low in lowered
        if low.startswith("_xmlsignatures/") or "/_xmlsignatures/" in "/" + low or low.endswith(".sigs")
    )
    thumbnails = sorted(name for name, low in lowered if low.startswith("docprops/thumbnail"))
    macros_present = bool(macro_parts or content_types["macro_content_types"] or content_types["macro_enabled_content_type"])
    return {
        "entries": len(names),
        "external_relationships": relationships["external"],
        "external_relationship_count": len(relationships["external"]),
        "dangling_internal_relationships": relationships["dangling_internal"],
        "dangling_internal_relationship_count": len(relationships["dangling_internal"]),
        "custom_xml_parts": custom_xml,
        "custom_xml_count": len(custom_xml),
        "embedded_parts": embedded,
        "embedded_count": len(embedded),
        "vba_parts": vba,
        "active_x_parts": active_x,
        "macro_parts": macro_parts,
        "macros_present": macros_present,
        "signature_parts": signatures,
        "signatures_present": bool(signatures),
        "thumbnail_parts": thumbnails,
        "thumbnail_present": bool(thumbnails),
        "content_types": content_types,
    }


def _inspect_docx_parts(package: _DocxPackage, root_rels: list) -> dict:
    core_path = _rel_target(package, root_rels, "", "core-properties", "docProps/core.xml")
    app_path = _rel_target(package, root_rels, "", "extended-properties", "docProps/app.xml")
    custom_path = _rel_target(package, root_rels, "", "custom-properties", "docProps/custom.xml")
    document_path = _rel_target(package, root_rels, "", "officeDocument", "word/document.xml")
    if not document_path or not package.has(document_path):
        raise ValueError("not a valid .docx package: missing main document part")
    doc_rels = _parse_rels(package, _rels_path_for(document_path))
    settings_path = _rel_target(package, doc_rels, document_path, "settings", "word/settings.xml")
    comments_path = _rel_target(package, doc_rels, document_path, "comments", "word/comments.xml")
    people_path = _rel_target(package, doc_rels, document_path, "people", "word/people.xml")
    flags = {
        "extended": bool(
            _rel_target(package, doc_rels, document_path, "commentsExtended", "word/commentsExtended.xml")
        ),
        "ids": bool(_rel_target(package, doc_rels, document_path, "commentsIds", "word/commentsIds.xml")),
        "extensible": bool(
            _rel_target(package, doc_rels, document_path, "commentsExtensible", "word/commentsExtensible.xml")
        ),
    }
    revision_parts = set()
    if package.has(document_path):
        revision_parts.add(document_path)
    for name in package.names:
        if re.match(r"^word/(header\d*|footer\d*|footnotes|endnotes|comments)\.xml$", name):
            revision_parts.add(name)
    for rel in doc_rels:
        if rel["target_mode"].lower() == "external":
            continue
        if _type_tail(rel["type"]) in ("header", "footer", "footnotes", "endnotes", "comments"):
            resolved = _resolve_target(document_path, rel["target"])
            if resolved and package.has(resolved):
                revision_parts.add(resolved)
    return {
        "core_path": core_path,
        "app_path": app_path,
        "custom_path": custom_path,
        "document_path": document_path,
        "doc_rels": doc_rels,
        "settings_path": settings_path,
        "comments_path": comments_path,
        "people_path": people_path,
        "comments_flags": flags,
        "revision_parts": sorted(revision_parts),
    }


def inspect_docx(path, redact: bool = False, include_text: bool = False) -> dict:
    file_path = Path(path)
    raw = _read_file_bytes(file_path)
    if raw.startswith(CFB_MAGIC):
        raise ValueError(
            "encrypted or legacy Office file (CFB container) is not supported; save an unencrypted .docx"
        )
    package = _DocxPackage(raw)
    root_rels = _parse_rels(package, "_rels/.rels")
    resolved = _inspect_docx_parts(package, root_rels)
    document_path = resolved["document_path"]
    doc_rels = resolved["doc_rels"]

    core = _inspect_core(package, resolved["core_path"], redact)
    app = _inspect_app(package, resolved["app_path"], redact)
    custom = _inspect_custom(package, resolved["custom_path"], redact)
    settings = _inspect_settings(package, resolved["settings_path"], doc_rels, document_path, redact)

    document_root = package.xml(document_path)
    doc_attrs, doc_unique, doc_values = _rsid_stats(document_root)
    if settings["present"] and settings["path"]:
        settings_root = package.xml(settings["path"])
        settings_attrs, settings_unique, settings_values = _rsid_stats(settings_root)
    else:
        settings_attrs, settings_unique, settings_values = 0, 0, set()
    rsids = {
        "document": {"attributes": doc_attrs, "unique": doc_unique},
        "settings": {"attributes": settings_attrs, "unique": settings_unique},
        "total_attributes": doc_attrs + settings_attrs,
        "unique": len(doc_values | settings_values),
        "settings_rsid_list_count": settings["rsid_count"],
        "rsid_root_present": settings["rsid_root"] is not None,
    }

    revisions = _inspect_revisions(package, resolved["revision_parts"], include_text, redact)
    comments = _inspect_comments(package, resolved["comments_path"], resolved["comments_flags"], include_text, redact)
    people = _inspect_people(package, resolved["people_path"], redact)
    content_types = _inspect_content_types(package)
    relationships = _inspect_relationships(package, redact)
    features = _inspect_package_features(package, content_types, relationships)

    core_fields = core["fields"]
    app_fields = app["fields"]

    identity_signals = []
    if core_fields.get("creator"):
        identity_signals.append("creator")
    if core_fields.get("lastModifiedBy"):
        identity_signals.append("lastModifiedBy")
    if app_fields.get("Company"):
        identity_signals.append("company")
    if app_fields.get("Manager"):
        identity_signals.append("manager")
    if revisions["authors"]:
        identity_signals.append("revision_authors")
    if comments["authors"]:
        identity_signals.append("comment_authors")
    if comments["initials"]:
        identity_signals.append("comment_initials")
    if people["authors"]:
        identity_signals.append("people_authors")
    if people["user_id_present"]:
        identity_signals.append("people_user_id")

    export_signals = []
    if core["present"]:
        export_signals.append("core_properties")
    if app["present"]:
        export_signals.append("app_properties")
    if custom["count"] > 0:
        export_signals.append("custom_properties")
    if settings["present"] and (
        settings["rsid_root"] is not None
        or settings["rsid_count"] > 0
        or settings["document_protection_present"]
        or settings["track_revisions"]
        or settings["attached_template"]["present"]
        or settings["mail_merge"]["present"]
        or settings["doc_vars"]["present"]
        or settings["remove_personal_information"]
        or settings["remove_date_and_time"]
    ):
        export_signals.append("settings")
    if revisions["total"] > 0:
        export_signals.append("tracked_changes")
    if comments["present"] or comments["count"] > 0:
        export_signals.append("comments")
    if rsids["total_attributes"] > 0 or rsids["settings_rsid_list_count"] > 0 or rsids["rsid_root_present"]:
        export_signals.append("rsids")
    if relationships["external"]:
        export_signals.append("external_links")
    if features["embedded_count"]:
        export_signals.append("embedded_objects")
    if features["macros_present"]:
        export_signals.append("macros")
    if features["custom_xml_count"]:
        export_signals.append("custom_xml")
    if people["present"]:
        export_signals.append("people")
    if features["thumbnail_present"]:
        export_signals.append("thumbnail")
    if features["signatures_present"]:
        export_signals.append("signatures")

    findings = []
    if revisions["total"] > 0:
        findings.append(
            _finding(
                "docx.tracked_changes",
                f"Tracked changes present: {revisions['total']} revision marker(s).",
                {"total": revisions["total"], "authors": len(revisions["authors"])},
            )
        )
    if comments["count"] > 0 or comments["present"]:
        findings.append(
            _finding(
                "docx.comments",
                f"Comments or comment metadata present: {comments['count']} comment(s).",
                {"count": comments["count"]},
            )
        )
    if custom["count"] > 0:
        findings.append(
            _finding(
                "docx.custom_properties",
                f"Custom document properties present: {custom['count']}.",
                {"count": custom["count"]},
            )
        )
    if identity_signals:
        findings.append(
            _finding(
                "docx.reviewer_identity",
                "Reviewer or author identity fields present: " + ", ".join(identity_signals) + ".",
                {"signals": identity_signals},
            )
        )
    if relationships["external"]:
        findings.append(
            _finding(
                "docx.external_links",
                f"External relationships present: {len(relationships['external'])}.",
                {"count": len(relationships["external"])},
            )
        )
    if features["embedded_count"] > 0:
        findings.append(
            _finding(
                "docx.embedded_objects",
                f"Embedded objects present: {features['embedded_count']} part(s).",
                {"count": features["embedded_count"]},
            )
        )
    if features["macros_present"]:
        findings.append(
            _finding(
                "docx.macros",
                "Macro, VBA, or ActiveX content present.",
                {
                    "vba_parts": len(features["vba_parts"]),
                    "active_x_parts": len(features["active_x_parts"]),
                    "macro_content_type": content_types["macro_enabled_content_type"],
                },
            )
        )
    if rsids["total_attributes"] > 0 or rsids["settings_rsid_list_count"] > 0 or rsids["rsid_root_present"]:
        findings.append(
            _finding(
                "docx.rsids",
                (
                    f"RSID metadata present: {rsids['total_attributes']} attribute occurrence(s), "
                    f"{rsids['unique']} unique value(s), {rsids['settings_rsid_list_count']} settings rsid entry(ies)."
                ),
                {
                    "attributes": rsids["total_attributes"],
                    "unique": rsids["unique"],
                    "settings_rsid_list_count": rsids["settings_rsid_list_count"],
                },
            )
        )
    if relationships["dangling_internal"]:
        findings.append(
            _finding(
                "docx.dangling_relationships",
                f"Dangling internal relationships present: {len(relationships['dangling_internal'])}.",
                {"count": len(relationships["dangling_internal"])},
            )
        )
    if export_signals:
        findings.append(
            _finding(
                "export.provenance_loss",
                "Export to Markdown, plain text, or PDF may drop document properties, comments, tracked changes, or RSID attributes.",
                {"signals": export_signals, "targets": ["markdown", "plain_text", "pdf"]},
            )
        )

    metadata = {
        "core": core,
        "app": app,
        "custom": custom,
        "settings": settings,
        "revisions": revisions,
        "rsids": rsids,
        "comments": comments,
        "people": people,
        "package": features,
    }

    provenance = {
        "creator": core_fields.get("creator"),
        "last_modified_by": core_fields.get("lastModifiedBy"),
        "revision": core_fields.get("revision"),
        "created": core_fields.get("created"),
        "modified": core_fields.get("modified"),
        "last_printed": core_fields.get("lastPrinted"),
        "company": app_fields.get("Company"),
        "manager": app_fields.get("Manager"),
        "application": app_fields.get("Application"),
        "app_version": app_fields.get("AppVersion"),
        "template": app_fields.get("Template"),
        "revision_authors": revisions["authors"],
        "comment_authors": comments["authors"],
        "people": people["authors"],
        "custom_property_names": [prop["name"] for prop in custom["properties"]],
        "signals": export_signals,
        "identity_signals": identity_signals,
    }

    summary = {
        "findings": len(findings),
        "warnings": sum(1 for item in findings if item["severity"] == "warn"),
        "rules": sorted({item["rule"] for item in findings}),
        "redacted": bool(redact),
        "text_included": bool(include_text),
        "tracked_changes": revisions["total"],
        "comments": comments["count"],
        "custom_properties": custom["count"],
        "revision_authors": len(revisions["authors"]),
        "rsid_attributes": rsids["total_attributes"],
        "rsid_unique": rsids["unique"],
        "external_relationships": len(relationships["external"]),
        "dangling_relationships": len(relationships["dangling_internal"]),
        "embedded_objects": features["embedded_count"],
        "macros_present": features["macros_present"],
        "custom_xml_items": features["custom_xml_count"],
        "zip_entries": features["entries"],
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "docx",
        "source": _escape_control(str(file_path)),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "read_only": True,
        "network": False,
        "metadata": metadata,
        "provenance": provenance,
        "export_risks": _export_risks("docx"),
        "findings": findings,
        "summary": summary,
    }


def _normalise_key(key: str) -> str:
    return key.strip().lower().replace("-", "_").replace(" ", "_")


def _parse_frontmatter(text: str, redact: bool) -> tuple:
    lines = text.splitlines()
    result = {
        "present": False,
        "start_line": None,
        "end_line": None,
        "end_delimiter": None,
        "body_start_line": 1,
        "unclosed": False,
        "keys": [],
        "values": {},
        "entries": [],
        "duplicate_keys": [],
        "nested": [],
        "list_keys": [],
        "anchors": [],
        "provenance_keys": [],
        "truncated": False,
    }
    if not lines or lines[0].strip() != "---":
        return result, lines
    closing_index = None
    end_delimiter = None
    for index in range(1, len(lines)):
        stripped = lines[index].strip()
        if stripped in ("---", "..."):
            closing_index = index
            end_delimiter = stripped
            break
    if closing_index is None:
        result["unclosed"] = True
        return result, lines

    result["present"] = True
    result["start_line"] = 1
    result["end_line"] = closing_index + 1
    result["end_delimiter"] = end_delimiter
    result["body_start_line"] = closing_index + 2

    seen_keys = set()
    duplicate_order = []
    provenance_order = []
    list_key_order = []
    current_key = None

    for index in range(1, closing_index):
        line_no = index + 1
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            continue
        is_indented = line[:1].isspace()
        match = None if is_indented else TOP_KEY_RE.match(line)
        if match:
            key = match.group(1)
            raw_value = match.group(2).strip()
            duplicate = key in seen_keys
            if duplicate and key not in duplicate_order:
                duplicate_order.append(key)
            seen_keys.add(key)
            if len(result["entries"]) < MAX_ENTRIES:
                result["entries"].append(
                    {
                        "key": key,
                        "value": _safe_value(raw_value, redact),
                        "line": line_no,
                        "duplicate": duplicate,
                    }
                )
            else:
                result["truncated"] = True
            if len(result["values"]) < MAX_ENTRIES or key in result["values"]:
                result["values"][key] = _safe_value(raw_value, redact)
            else:
                result["truncated"] = True
            if key not in result["keys"]:
                result["keys"].append(key)
            normalised = _normalise_key(key)
            if normalised in PROVENANCE_KEYS and key not in provenance_order:
                provenance_order.append(key)
            current_key = key
            anchor_source = line
            anchor_key = key
        else:
            is_list = stripped.startswith("- ") or stripped == "-"
            if len(result["nested"]) < MAX_ENTRIES:
                result["nested"].append(
                    {
                        "key": current_key,
                        "line": line_no,
                        "raw": _safe_value(line, redact),
                        "list_item": is_list,
                    }
                )
            else:
                result["truncated"] = True
            if is_list and current_key and current_key not in list_key_order:
                list_key_order.append(current_key)
            anchor_source = line
            anchor_key = current_key
        for anchor_match in ANCHOR_TOKEN_RE.finditer(anchor_source):
            if len(result["anchors"]) < MAX_ENTRIES:
                result["anchors"].append(
                    {
                        "line": line_no,
                        "key": anchor_key,
                        "token": _safe_value(anchor_match.group(1), redact),
                        "raw": _safe_value(anchor_source, redact),
                    }
                )
            else:
                result["truncated"] = True

    result["duplicate_keys"] = duplicate_order
    result["provenance_keys"] = provenance_order
    result["list_keys"] = list_key_order
    return result, lines


def _inspect_html_comments(text: str, frontmatter: dict, include_text: bool, redact: bool) -> dict:
    lines = text.splitlines(keepends=True)
    starts = []
    offset = 0
    for line in lines:
        starts.append(offset)
        offset += len(line)
    masked = list(text)

    def mask_line(index: int) -> None:
        start = starts[index]
        end = start + len(lines[index])
        for pos in range(start, end):
            if masked[pos] not in ("\n", "\r"):
                masked[pos] = " "

    masked_until = frontmatter["end_line"] if frontmatter["present"] and frontmatter["end_line"] else 0
    for index in range(min(masked_until, len(lines))):
        mask_line(index)

    fence_char = None
    fence_len = 0
    for index, line in enumerate(lines):
        if index < masked_until:
            continue
        content = line.rstrip("\r\n")
        match = FENCE_RE.match(content)
        if fence_char is None:
            if match:
                run = match.group(1)
                fence_char = run[0]
                fence_len = len(run)
                mask_line(index)
        else:
            mask_line(index)
            if match and match.group(1)[0] == fence_char and len(match.group(1)) >= fence_len and not match.group(2).strip():
                fence_char = None
                fence_len = 0

    masked_text = "".join(masked)
    items = []
    count = 0
    unclosed_count = 0
    truncated = False
    position = 0
    while True:
        start = masked_text.find("<!--", position)
        if start == -1:
            break
        close = masked_text.find("-->", start + 4)
        if close == -1:
            end = len(text)
            inner = text[start + 4:end]
            unclosed = True
            next_position = len(text)
        else:
            end = close + 3
            inner = text[start + 4:close]
            unclosed = False
            next_position = end
        count += 1
        if unclosed:
            unclosed_count += 1
        if len(items) < MAX_ENTRIES:
            item = {
                "line": text.count("\n", 0, start) + 1,
                "end_line": text.count("\n", 0, max(start, end - 1)) + 1,
                "length": len(inner),
                "unclosed": unclosed,
            }
            if include_text:
                item["text"] = _safe_value(inner.strip(), redact)
            items.append(item)
        else:
            truncated = True
        position = next_position
        if unclosed:
            break
    return {
        "count": count,
        "unclosed_count": unclosed_count,
        "items": items,
        "truncated": truncated,
    }


def inspect_markdown(path, redact: bool = False, include_text: bool = False) -> dict:
    file_path = Path(path)
    raw = _read_file_bytes(file_path)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"markdown file is not valid UTF-8: {exc}") from exc
    frontmatter, lines = _parse_frontmatter(text, redact)
    html_comments = _inspect_html_comments(text, frontmatter, include_text, redact)

    provenance_signals = []
    if frontmatter["present"]:
        provenance_signals.append("frontmatter")
    if frontmatter["unclosed"]:
        provenance_signals.append("unclosed_frontmatter")
    if frontmatter["provenance_keys"]:
        provenance_signals.append("provenance_keys")
    if frontmatter["anchors"]:
        provenance_signals.append("anchors")
    if html_comments["count"] > 0:
        provenance_signals.append("html_comments")

    export_signals = []
    if frontmatter["present"]:
        export_signals.append("frontmatter")
    if frontmatter["unclosed"]:
        export_signals.append("unclosed_frontmatter")
    if html_comments["count"] > 0:
        export_signals.append("html_comments")

    findings = []
    if frontmatter["unclosed"]:
        findings.append(
            _finding(
                "markdown.frontmatter_unclosed",
                "Frontmatter starts with --- but has no closing --- or ... delimiter.",
                {"line": 1},
            )
        )
    if frontmatter["present"]:
        findings.append(
            _finding(
                "markdown.frontmatter",
                f"Frontmatter present with {len(frontmatter['values'])} top-level key(s); it may be dropped on export and may contain private or provenance details.",
                {"keys": len(frontmatter["values"])},
            )
        )
    if frontmatter["duplicate_keys"]:
        findings.append(
            _finding(
                "markdown.duplicate_keys",
                "Duplicate frontmatter keys: " + ", ".join(frontmatter["duplicate_keys"]) + ". Later values may override earlier ones.",
                {"keys": frontmatter["duplicate_keys"]},
            )
        )
    if frontmatter["anchors"]:
        findings.append(
            _finding(
                "markdown.anchors",
                f"Frontmatter anchors or aliases present: {len(frontmatter['anchors'])}; reported raw without resolution.",
                {"count": len(frontmatter["anchors"])},
            )
        )
    if frontmatter["provenance_keys"]:
        findings.append(
            _finding(
                "markdown.provenance_keys",
                "Provenance-related frontmatter keys present: " + ", ".join(frontmatter["provenance_keys"]) + ".",
                {"keys": frontmatter["provenance_keys"]},
            )
        )
    if html_comments["count"] > 0:
        findings.append(
            _finding(
                "markdown.html_comments",
                (
                    f"HTML comments present outside code fences: {html_comments['count']} "
                    f"({html_comments['unclosed_count']} unclosed); they may be dropped on export or contain hidden private information."
                ),
                {"count": html_comments["count"], "unclosed": html_comments["unclosed_count"]},
            )
        )
    if export_signals:
        findings.append(
            _finding(
                "export.provenance_loss",
                "Export to PDF, HTML, or plain text may drop frontmatter or HTML comments.",
                {"signals": export_signals, "targets": ["pdf", "html", "plain_text"]},
            )
        )

    provenance = {
        "frontmatter_present": frontmatter["present"],
        "provenance_keys": frontmatter["provenance_keys"],
        "anchors_count": len(frontmatter["anchors"]),
        "html_comments_count": html_comments["count"],
        "html_comments_unclosed": html_comments["unclosed_count"],
        "signals": provenance_signals,
    }

    summary = {
        "findings": len(findings),
        "warnings": sum(1 for item in findings if item["severity"] == "warn"),
        "rules": sorted({item["rule"] for item in findings}),
        "redacted": bool(redact),
        "text_included": bool(include_text),
        "frontmatter_present": frontmatter["present"],
        "frontmatter_unclosed": frontmatter["unclosed"],
        "frontmatter_keys": len(frontmatter["values"]),
        "duplicate_keys": len(frontmatter["duplicate_keys"]),
        "anchors": len(frontmatter["anchors"]),
        "provenance_keys": len(frontmatter["provenance_keys"]),
        "html_comments": html_comments["count"],
        "html_comments_unclosed": html_comments["unclosed_count"],
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "markdown",
        "source": _escape_control(str(file_path)),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "read_only": True,
        "network": False,
        "frontmatter": frontmatter,
        "html_comments": html_comments,
        "provenance": provenance,
        "export_risks": _export_risks("markdown"),
        "findings": findings,
        "summary": summary,
    }


def inspect_path(path, redact: bool = False, include_text: bool = False) -> dict:
    file_path = Path(path)
    try:
        is_file = file_path.is_file()
    except OSError as exc:
        raise ValueError(f"cannot access file: {exc}") from exc
    if not is_file:
        raise ValueError(f"file not found: {_escape_control(str(path))}")
    suffix = file_path.suffix.lower()
    if suffix == ".docx":
        return inspect_docx(file_path, redact=redact, include_text=include_text)
    if suffix in (".md", ".markdown"):
        return inspect_markdown(file_path, redact=redact, include_text=include_text)
    raise ValueError("unsupported file type; expected .docx, .md, or .markdown")


def render_text(result: dict) -> str:
    lines = ["=== humanise metadata check ==="]
    lines.append(f"Source: {_escape_control(str(result.get('source', '')))}")
    lines.append(f"Kind: {result.get('kind', '')}")
    lines.append(f"Bytes: {result.get('bytes', 0)}")
    lines.append(f"SHA-256: {result.get('sha256', '')}")
    lines.append("Read-only: yes (no files modified, no network access)")
    lines.append(
        "Note: metadata is not proof of authorship or AI use. It can be forged, incomplete, or stale, "
        "and may contain private information."
    )

    findings = result.get("findings", [])
    lines.append("")
    lines.append(f"Findings: {len(findings)}")
    if findings:
        for item in findings:
            lines.append(f"  - [{item.get('severity', 'warn')}] {item.get('rule', '')}: {item.get('message', '')}")
    else:
        lines.append("  - None.")

    lines.append("")
    lines.append("Export risks:")
    for risk in result.get("export_risks", []):
        drops = ", ".join(str(item) for item in risk.get("likely_drops", []))
        message = risk.get("message", "")
        lines.append(f"  - {risk.get('target', '')}: likely drops {drops}. {message}".strip())

    if result.get("kind") == "docx":
        metadata = result.get("metadata", {})
        core = metadata.get("core", {})
        lines.append("")
        lines.append("Core properties:")
        if core.get("present"):
            if core.get("fields"):
                for key in core.get("fields_present", list(core.get("fields", {}).keys())):
                    lines.append(f"  {key}: {core['fields'].get(key, '')}")
            else:
                lines.append("  (present, no listed fields)")
        else:
            lines.append("  (not present)")

        app = metadata.get("app", {})
        lines.append("")
        lines.append("App properties:")
        if app.get("present"):
            if app.get("fields"):
                for key in APP_FIELDS:
                    if key in app["fields"]:
                        lines.append(f"  {key}: {app['fields'][key]}")
            else:
                lines.append("  (present, no listed fields)")
            if app.get("heading_pairs"):
                pairs = ", ".join(f"{item.get('label', '')}={item.get('count', '')}" for item in app["heading_pairs"])
                lines.append(f"  HeadingPairs: {pairs}")
            if app.get("titles_of_parts"):
                lines.append(f"  TitlesOfParts ({app.get('titles_count', len(app['titles_of_parts']))}): " + ", ".join(app["titles_of_parts"]))
        else:
            lines.append("  (not present)")

        custom = metadata.get("custom", {})
        lines.append("")
        lines.append(f"Custom properties: {custom.get('count', 0)}")
        for prop in custom.get("properties", []):
            lines.append(f"  - {prop.get('name', '')} (type {prop.get('type', '')}, pid {prop.get('pid', '')}): {prop.get('value', '')}")

        settings = metadata.get("settings", {})
        lines.append("")
        lines.append("Settings:")
        if settings.get("present"):
            lines.append(f"  rsidRoot: {settings.get('rsid_root')}")
            lines.append(f"  rsid list count: {settings.get('rsid_count', 0)}")
            lines.append(f"  documentProtection present: {'yes' if settings.get('document_protection_present') else 'no'}")
            lines.append(f"  trackRevisions: {'yes' if settings.get('track_revisions') else 'no'}")
            template = settings.get("attached_template", {})
            if template.get("present"):
                lines.append(f"  attachedTemplate: rel_id={template.get('rel_id')} target={template.get('target')}")
            lines.append(f"  mailMerge present: {'yes' if settings.get('mail_merge', {}).get('present') else 'no'}")
            doc_vars = settings.get("doc_vars", {})
            if doc_vars.get("present"):
                lines.append(f"  docVars: {doc_vars.get('count', 0)}")
                for item in doc_vars.get("items", []):
                    lines.append(f"    - {item.get('name', '')}: {item.get('value', '')}")
            lines.append(f"  removePersonalInformation: {'yes' if settings.get('remove_personal_information') else 'no'}")
            lines.append(f"  removeDateAndTime: {'yes' if settings.get('remove_date_and_time') else 'no'}")
        else:
            lines.append("  (not present)")

        revisions = metadata.get("revisions", {})
        lines.append("")
        lines.append(f"Revisions: {revisions.get('total', 0)}")
        nonzero = {tag: count for tag, count in revisions.get("counts", {}).items() if count}
        if nonzero:
            lines.append("  counts: " + ", ".join(f"{tag}={count}" for tag, count in nonzero.items()))
        if revisions.get("authors"):
            lines.append("  authors: " + ", ".join(revisions["authors"]))
            lines.append(
                "  by author: "
                + ", ".join(f"{name}={count}" for name, count in revisions.get("by_author", {}).items())
            )
        lines.append(f"  dates: {revisions.get('earliest_date')} to {revisions.get('latest_date')}")
        if "tracked_text" in revisions:
            for item in revisions["tracked_text"]:
                lines.append(f"  - {item.get('type', '')} ({item.get('part', '')}): {item.get('text', '')}")

        rsids = metadata.get("rsids", {})
        lines.append("")
        lines.append(
            f"RSIDs: {rsids.get('total_attributes', 0)} attribute occurrence(s), {rsids.get('unique', 0)} unique value(s)"
        )
        lines.append(
            f"  document attributes: {rsids.get('document', {}).get('attributes', 0)}; "
            f"settings attributes: {rsids.get('settings', {}).get('attributes', 0)}"
        )

        comments = metadata.get("comments", {})
        lines.append("")
        lines.append(f"Comments: {comments.get('count', 0)}")
        if comments.get("present"):
            if comments.get("authors"):
                lines.append("  authors: " + ", ".join(comments["authors"]))
            if comments.get("initials"):
                lines.append("  initials: " + ", ".join(comments["initials"]))
            dates = comments.get("dates", {})
            lines.append(f"  dates: {dates.get('earliest')} to {dates.get('latest')}")
            lines.append(f"  commentsExtended present: {'yes' if comments.get('commentsExtended_present') else 'no'}")
            lines.append(f"  commentsIds present: {'yes' if comments.get('commentsIds_present') else 'no'}")
            lines.append(f"  commentsExtensible present: {'yes' if comments.get('commentsExtensible_present') else 'no'}")
            for item in comments.get("items", []):
                lines.append(
                    f"  - comment {item.get('id', '')} by {item.get('author', '')} ({item.get('date', '')}): {item.get('text', '')}"
                )

        people = metadata.get("people", {})
        lines.append("")
        lines.append(f"People: {people.get('count', 0)}")
        if people.get("present"):
            lines.append("  authors: " + (", ".join(people.get("authors", [])) or "(none)"))
            lines.append(f"  user id present: {'yes' if people.get('user_id_present') else 'no'}")

        package = metadata.get("package", {})
        lines.append("")
        lines.append("Package features:")
        lines.append(f"  entries: {package.get('entries', 0)}")
        lines.append(f"  external relationships: {package.get('external_relationship_count', 0)}")
        for item in package.get("external_relationships", []):
            lines.append(f"    - {item.get('part', '')} -> {item.get('target', '')}")
        lines.append(f"  dangling internal relationships: {package.get('dangling_internal_relationship_count', 0)}")
        for item in package.get("dangling_internal_relationships", []):
            lines.append(f"    - {item.get('part', '')} -> {item.get('target', '')}")
        lines.append(f"  customXml parts: {package.get('custom_xml_count', 0)}")
        lines.append(f"  embedded parts: {package.get('embedded_count', 0)}")
        lines.append(f"  macros present: {'yes' if package.get('macros_present') else 'no'}")
        if package.get("macro_parts"):
            lines.append("    macro parts: " + ", ".join(package["macro_parts"]))
        content_types = package.get("content_types", {})
        lines.append(f"  macro-enabled content type: {'yes' if content_types.get('macro_enabled_content_type') else 'no'}")
        lines.append(f"  signatures present: {'yes' if package.get('signatures_present') else 'no'}")
        lines.append(f"  thumbnail present: {'yes' if package.get('thumbnail_present') else 'no'}")
    else:
        frontmatter = result.get("frontmatter", {})
        lines.append("")
        lines.append("Frontmatter:")
        if frontmatter.get("unclosed"):
            lines.append("  unclosed: starts with --- but has no closing delimiter")
        elif frontmatter.get("present"):
            lines.append(
                f"  present (lines {frontmatter.get('start_line')}-{frontmatter.get('end_line')}, "
                f"end delimiter {frontmatter.get('end_delimiter')})"
            )
            for key in frontmatter.get("keys", []):
                lines.append(f"  {key}: {frontmatter.get('values', {}).get(key, '')}")
            for item in frontmatter.get("nested", []):
                lines.append(f"  nested line {item.get('line')} ({item.get('key')}): {item.get('raw')}")
            if frontmatter.get("duplicate_keys"):
                lines.append("  duplicate keys: " + ", ".join(frontmatter["duplicate_keys"]))
            if frontmatter.get("anchors"):
                for item in frontmatter["anchors"]:
                    lines.append(f"  anchor line {item.get('line')} ({item.get('key')}): {item.get('raw')}")
            if frontmatter.get("provenance_keys"):
                lines.append("  provenance-related keys: " + ", ".join(frontmatter["provenance_keys"]))
        else:
            lines.append("  (not present)")

        comments = result.get("html_comments", {})
        lines.append("")
        lines.append(f"HTML comments outside code fences: {comments.get('count', 0)}")
        if comments.get("unclosed_count"):
            lines.append(f"  unclosed: {comments['unclosed_count']}")
        for item in comments.get("items", []):
            suffix = f": {item.get('text', '')}" if "text" in item else ""
            lines.append(
                f"  - line {item.get('line')} to {item.get('end_line')} ({item.get('length', 0)} chars){suffix}"
            )

    provenance = result.get("provenance", {})
    lines.append("")
    lines.append("Provenance signals: " + (", ".join(provenance.get("signals", [])) or "(none)"))

    summary = result.get("summary", {})
    lines.append("")
    lines.append("Summary:")
    for key in sorted(summary):
        value = summary[key]
        if isinstance(value, list):
            value = ", ".join(str(item) for item in value) or "(none)"
        lines.append(f"  {key}: {value}")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only metadata and export-provenance inspector for .docx and Markdown files."
    )
    parser.add_argument("file", metavar="FILE", help="Path to a .docx or Markdown (.md, .markdown) file")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    parser.add_argument("--redact", action="store_true", help="Replace metadata values with type, length, and hash prefix")
    parser.add_argument(
        "--include-text",
        action="store_true",
        help="Include comment and tracked-change text in output",
    )
    parser.add_argument(
        "--fail-on-findings",
        action="store_true",
        help="Exit 1 when warning findings are present",
    )
    args = parser.parse_args(argv)
    try:
        result = inspect_path(args.file, redact=args.redact, include_text=args.include_text)
    except (OSError, ValueError) as exc:
        print(f"metadata_check.py: {_escape_control(str(exc))}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(render_text(result))
    if args.fail_on_findings and any(item.get("severity") == "warn" for item in result.get("findings", [])):
        return 1
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
