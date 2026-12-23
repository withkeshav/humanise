#!/usr/bin/env python3
"""Export word-level track changes and margin comments to a Word .docx file.

Usage:
    python docx_redline.py --original input.docx --revised revised.md --out redlined.docx

The exporter edits only `word/document.xml`, appends comments to
`word/comments.xml` when needed, and updates the comments relationship and
content-type entries. Every other ZIP entry is copied through unchanged.
Standard body paragraphs get word-level `w:ins` and `w:del` revisions that
preserve paragraph and run properties. Complex paragraphs (mixed run
formatting, fields, hyperlinks, drawings, footnotes, existing tracked changes,
or tables) are preserved as-is and listed under `skipped_complex_paragraphs`.
Humanise placeholders are turned into margin comments and removed from prose
unless `--keep-inline-markers` is set.
"""

from __future__ import annotations

import argparse
import copy
import difflib
import io
import json
import os
import re
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
import docx_safety  # noqa: E402

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
W14_NS = "http://schemas.microsoft.com/office/word/2010/wordml"
W15_NS = "http://schemas.microsoft.com/office/word/2012/wordml"
WP14_NS = "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing"
WPS_NS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
WPG_NS = "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
WPC_NS = "http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas"
WPI_NS = "http://schemas.microsoft.com/office/word/2010/wordprocessingInk"
WNE_NS = "http://schemas.microsoft.com/office/word/2006/wordml"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
V_NS = "urn:schemas-microsoft-com:vml"
O_NS = "urn:schemas-microsoft-com:office:office"
W10_NS = "urn:schemas-microsoft-com:office:word"
SL_NS = "http://schemas.openxmlformats.org/schemaLibrary/2006/main"

XML_NS = "http://www.w3.org/XML/1998/namespace"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
REL_COMMENTS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
COMMENTS_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"

W = f"{{{W_NS}}}"
R = f"{{{R_NS}}}"
XML_SPACE = f"{{{XML_NS}}}space"
W_ID = f"{{{W_NS}}}id"

STANDARD_NAMESPACES = [
    ("w", W_NS),
    ("r", R_NS),
    ("wp", WP_NS),
    ("a", A_NS),
    ("pic", PIC_NS),
    ("mc", MC_NS),
    ("w14", W14_NS),
    ("w15", W15_NS),
    ("wp14", WP14_NS),
    ("wps", WPS_NS),
    ("wpg", WPG_NS),
    ("wpc", WPC_NS),
    ("wpi", WPI_NS),
    ("wne", WNE_NS),
    ("m", M_NS),
    ("v", V_NS),
    ("o", O_NS),
    ("w10", W10_NS),
    ("sl", SL_NS),
]

PLACEHOLDER_RE = re.compile(
    r"\[(CITATION NEEDED|UNVERIFIED|LEGAL REVIEW NEEDED|FINANCE REVIEW NEEDED|NAME TO CONFIRM)"
    r"(?::\s*([^\]]*))?\]",
    re.IGNORECASE,
)
TOKEN_RE = re.compile(r"\s+|\S+\s*")


class ParagraphInfo:
    __slots__ = ("kind", "text", "pPr", "rPr", "reason")

    def __init__(self, kind, text, pPr=None, rPr=None, reason=""):
        self.kind = kind
        self.text = text
        self.pPr = pPr
        self.rPr = rPr
        self.reason = reason


def _normalise_timestamp(value):
    if value is None:
        moment = datetime.now(timezone.utc)
    else:
        text = value.strip()
        if not text:
            raise ValueError("timestamp must not be empty")
        candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
        try:
            moment = datetime.fromisoformat(candidate)
        except ValueError as exc:
            raise ValueError(f"invalid ISO-8601 timestamp: {value}") from exc
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        moment = moment.astimezone(timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _initials(author):
    letters = [part[0] for part in re.split(r"\s+", author.strip()) if part]
    value = "".join(letters[:3]).upper()
    return value or "HE"


def _describe_tag(tag):
    if isinstance(tag, str) and tag.startswith("{"):
        namespace, local = tag[1:].split("}", 1)
        if namespace != W_NS:
            return local
        return local
    return str(tag)


def _complex_reason_for_child(child):
    local = _describe_tag(child.tag)
    mapping = {
        "hyperlink": "hyperlink",
        "fldSimple": "field code",
        "fldChar": "field code",
        "instrText": "field code",
        "drawing": "drawing or object",
        "pict": "drawing or object",
        "object": "drawing or object",
        "footnoteReference": "footnote reference",
        "endnoteReference": "endnote reference",
        "tbl": "nested table",
        "commentRangeStart": "existing comment anchor",
        "commentRangeEnd": "existing comment anchor",
        "commentReference": "existing comment anchor",
        "bookmarkStart": "bookmark",
        "bookmarkEnd": "bookmark",
        "ins": "existing tracked change",
        "del": "existing tracked change",
        "sdt": "structured document tag",
        "smartTag": "smart tag",
        "oMath": "equation",
        "oMathPara": "equation",
    }
    return mapping.get(local, f"unsupported element <{local}>")


def _analyse_paragraph(paragraph):
    paragraph_text = _paragraph_text_from_element(paragraph)
    children = list(paragraph)
    pPr = None
    if children and children[0].tag == W + "pPr":
        pPr = children[0]
        content = children[1:]
    else:
        content = children
    texts = []
    format_key = None
    first_rPr = None
    for child in content:
        if child.tag != W + "r":
            return ParagraphInfo(
                "complex",
                paragraph_text,
                pPr=copy.deepcopy(pPr) if pPr is not None else None,
                reason=_complex_reason_for_child(child),
            )
        run_children = list(child)
        rPr = None
        if run_children and run_children[0].tag == W + "rPr":
            rPr = run_children[0]
            run_children = run_children[1:]
        key = ET.tostring(rPr, encoding="utf-8") if rPr is not None else b""
        if format_key is None:
            format_key = key
            first_rPr = copy.deepcopy(rPr) if rPr is not None else None
        elif key != format_key:
            return ParagraphInfo(
                "complex",
                paragraph_text,
                pPr=copy.deepcopy(pPr) if pPr is not None else None,
                reason="mixed run formatting",
            )
        for run_child in run_children:
            if run_child.tag != W + "t":
                local = _describe_tag(run_child.tag)
                reason = "field code" if local in ("fldChar", "instrText") else f"run contains <{local}>"
                return ParagraphInfo(
                    "complex",
                    paragraph_text,
                    pPr=copy.deepcopy(pPr) if pPr is not None else None,
                    reason=reason,
                )
            texts.append(run_child.text or "")
    return ParagraphInfo(
        "standard",
        "".join(texts),
        pPr=copy.deepcopy(pPr) if pPr is not None else None,
        rPr=copy.deepcopy(first_rPr) if first_rPr is not None else None,
    )


def _paragraph_text_from_element(paragraph):
    parts = []
    for element in paragraph.iter():
        if element.tag == W + "t":
            parts.append(element.text or "")
        elif element.tag == W + "tab":
            parts.append("\t")
        elif element.tag in (W + "br", W + "cr"):
            parts.append("\n")
    return "".join(parts)


def _split_text_paragraphs(text):
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = []
    current = []
    for line in normalised.split("\n"):
        if line.strip() == "":
            if current:
                paragraphs.append(" ".join(part.strip() for part in current))
                current = []
        else:
            current.append(line.strip())
    if current:
        paragraphs.append(" ".join(part.strip() for part in current))
    return paragraphs


def _read_revised_paragraphs(path):
    suffix = path.suffix.lower()
    if suffix == ".docx":
        try:
            with zipfile.ZipFile(path, "r") as archive:
                infos = archive.infolist()
                docx_safety.validate_zip_infos(infos)
                info = next((item for item in infos if item.filename == "word/document.xml"), None)
                if info is None:
                    raise ValueError("revised docx has no word/document.xml")
                document = docx_safety.read_zip_entry(archive, info)
        except (OSError, zipfile.BadZipFile, ValueError) as exc:
            raise ValueError(f"cannot read revised docx: {exc}") from exc
        root = docx_safety.parse_xml(document, "revised docx word/document.xml")
        body = root.find(W + "body")
        if body is None:
            raise ValueError("revised docx has no w:body element")
        return [
            _paragraph_text_from_element(child)
            for child in list(body)
            if child.tag == W + "p"
        ]
    if suffix in (".md", ".markdown", ".txt"):
        text = path.read_text(encoding="utf-8-sig")
        return _split_text_paragraphs(text)
    raise ValueError("revised input must be a .md, .txt, or .docx file")


def _collect_namespaces(xml_bytes):
    pairs = []
    try:
        for _event, item in ET.iterparse(io.BytesIO(xml_bytes), events=("start-ns",)):
            pairs.append((item[0], item[1]))
    except ET.ParseError as exc:
        raise ValueError(f"invalid XML while reading namespaces: {exc}") from exc
    return pairs


def _root_namespaces(xml_bytes):
    declared = {}
    started = False
    for event, item in ET.iterparse(io.BytesIO(xml_bytes), events=("start", "start-ns")):
        if event == "start-ns":
            if not started:
                declared[item[0]] = item[1]
        else:
            started = True
            break
    return declared


def _registration_plan(root_declarations, all_pairs):
    ordered = list(root_declarations.items()) + list(all_pairs)
    uri_to_prefix = {}
    owner = {}
    for prefix, uri in ordered:
        if not uri or uri in uri_to_prefix:
            continue
        chosen = prefix
        if chosen == "xml":
            chosen = "x"
        if not chosen or re.fullmatch(r"ns\d+", chosen):
            chosen = "nsx"
        base = chosen
        counter = 2
        while chosen in owner and owner[chosen] != uri:
            chosen = f"{base}{counter}"
            counter += 1
        owner[chosen] = uri
        uri_to_prefix[uri] = chosen
    return uri_to_prefix


def _ensure_root_declarations(xml_text, declarations):
    if not declarations:
        return xml_text
    match = re.search(r"<(?!\?|!)[^>]+>", xml_text)
    if not match:
        return xml_text
    start_tag = match.group(0)
    additions = []
    for prefix, uri in declarations.items():
        if prefix == "xml":
            continue
        attr = f"xmlns:{prefix}" if prefix else "xmlns"
        if re.search(r"\b" + re.escape(attr) + r"\s*=", start_tag):
            continue
        escaped = uri.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
        additions.append(f' {attr}="{escaped}"')
    if not additions:
        return xml_text
    if start_tag.endswith("/>"):
        replacement = start_tag[:-2] + "".join(additions) + "/>"
    else:
        replacement = start_tag[:-1] + "".join(additions) + ">"
    return xml_text[:match.start()] + replacement + xml_text[match.end():]


def _serialize_xml(root, source_bytes, extra_namespaces=None):
    extra = list(STANDARD_NAMESPACES)
    if extra_namespaces:
        extra.extend(extra_namespaces)
    if source_bytes:
        all_pairs = _collect_namespaces(source_bytes)
        root_declarations = _root_namespaces(source_bytes)
    else:
        all_pairs = []
        root_declarations = {}
    plan = _registration_plan(root_declarations, list(root_declarations.items()) + all_pairs + extra)
    for uri, prefix in plan.items():
        try:
            ET.register_namespace(prefix, uri)
        except ValueError:
            pass
    body = ET.tostring(root, encoding="unicode")
    body = _ensure_root_declarations(body, root_declarations)
    if re.search(r"\bns\d+:", body):
        raise ValueError("internal error: generated XML contains an auto-generated namespace prefix")
    declaration = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    return (declaration + body).encode("utf-8")


class IdAllocator:
    def __init__(self, roots):
        highest = 0
        for root in roots:
            if root is None:
                continue
            for element in root.iter():
                for key, value in element.attrib.items():
                    if key != W_ID:
                        continue
                    try:
                        number = int(value)
                    except (TypeError, ValueError):
                        continue
                    if number > highest:
                        highest = number
        self.next_id = highest + 1

    def allocate(self):
        value = self.next_id
        self.next_id += 1
        return value


def _parse_placeholders(text, keep_inline):
    clean_parts = []
    placeholders = []
    cursor = 0
    clean_length = 0
    for match in PLACEHOLDER_RE.finditer(text):
        before = text[cursor:match.start()]
        clean_parts.append(before)
        clean_length += len(before)
        raw = match.group(0)
        kind = match.group(1).upper()
        detail = (match.group(2) or "").strip()
        marker_start = clean_length
        if keep_inline:
            clean_parts.append(raw)
            clean_length += len(raw)
            anchor_start = marker_start
            anchor_end = clean_length
        else:
            anchor_start = marker_start
            anchor_end = marker_start
        placeholders.append(
            {
                "raw": raw,
                "kind": kind,
                "detail": detail,
                "anchor_start": anchor_start,
                "anchor_end": anchor_end,
            }
        )
        cursor = match.end()
    clean_parts.append(text[cursor:])
    return "".join(clean_parts), placeholders


def _comment_text(placeholder, keep_inline):
    if keep_inline:
        action = "The marker was kept inline by request."
    else:
        action = "The raw marker was removed from the clean prose."
    return (
        f"Humanise placeholder ({placeholder['kind']}) for writer review: "
        f"{placeholder['raw']}. {action}"
    )


def _word_ops(old_text, new_text):
    old_tokens = TOKEN_RE.findall(old_text)
    new_tokens = TOKEN_RE.findall(new_text)
    new_offsets = [0]
    for token in new_tokens:
        new_offsets.append(new_offsets[-1] + len(token))
    operations = []
    matcher = difflib.SequenceMatcher(None, old_tokens, new_tokens, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            text = "".join(new_tokens[j1:j2])
            if text:
                operations.append(("equal", text, new_offsets[j1], new_offsets[j2]))
        elif tag == "delete":
            text = "".join(old_tokens[i1:i2])
            if text:
                operations.append(("del", text, None, None))
        elif tag == "insert":
            text = "".join(new_tokens[j1:j2])
            if text:
                operations.append(("ins", text, new_offsets[j1], new_offsets[j2]))
        elif tag == "replace":
            old_chunk = "".join(old_tokens[i1:i2])
            if old_chunk:
                operations.append(("del", old_chunk, None, None))
            new_chunk = "".join(new_tokens[j1:j2])
            if new_chunk:
                operations.append(("ins", new_chunk, new_offsets[j1], new_offsets[j2]))
    return operations


def _range_distance(start, end, range_start, range_end):
    if range_start is None or range_end is None:
        return 10 ** 9
    if range_end < start:
        return start - range_end
    if range_start > end:
        return range_start - end
    return 0


class RedlineBuilder:
    def __init__(self, author, timestamp, keep_inline, allocator):
        self.author = author
        self.timestamp = timestamp
        self.keep_inline = keep_inline
        self.allocator = allocator
        self.comments_added = []
        self.skipped_complex = []
        self.placeholders_stripped = 0
        self.insertions = 0
        self.deletions = 0
        self.changed_paragraphs = 0
        self.inserted_paragraphs = 0
        self.deleted_paragraphs = 0

    def _change_attrs(self, change_id):
        return {
            W + "id": str(change_id),
            W + "author": self.author,
            W + "date": self.timestamp,
        }

    def _run(self, text, rPr, deleted=False):
        run = ET.Element(W + "r")
        if rPr is not None:
            run.append(copy.deepcopy(rPr))
        tag = W + ("delText" if deleted else "t")
        node = ET.SubElement(run, tag, {XML_SPACE: "preserve"})
        node.text = text
        return run

    def _track_del(self, text, rPr):
        self.deletions += 1
        change = ET.Element(W + "del", self._change_attrs(self.allocator.allocate()))
        change.append(self._run(text, rPr, deleted=True))
        return change

    def _track_ins(self, text, rPr):
        self.insertions += 1
        change = ET.Element(W + "ins", self._change_attrs(self.allocator.allocate()))
        change.append(self._run(text, rPr))
        return change

    def _comment_range_start(self, comment_id):
        return ET.Element(W + "commentRangeStart", {W + "id": str(comment_id)})

    def _comment_range_end(self, comment_id):
        return ET.Element(W + "commentRangeEnd", {W + "id": str(comment_id)})

    def _comment_reference_run(self, comment_id):
        run = ET.Element(W + "r")
        ET.SubElement(run, W + "commentReference", {W + "id": str(comment_id)})
        return run

    def _register_placeholders(self, placeholders, paragraph_index):
        registered = []
        for placeholder in placeholders:
            comment_id = self.allocator.allocate()
            text = _comment_text(placeholder, self.keep_inline)
            registered.append((comment_id, placeholder["raw"], text))
            self.comments_added.append(
                {
                    "id": comment_id,
                    "kind": placeholder["kind"],
                    "marker": placeholder["raw"],
                    "text": text,
                    "paragraph_index": paragraph_index,
                }
            )
            if not self.keep_inline:
                self.placeholders_stripped += 1
        return registered

    def _find_anchor(self, items, start, end):
        if not items:
            return None
        for index, item in enumerate(items):
            if item[3] == "del":
                continue
            if item[1] <= start and end <= item[2]:
                return index
        preferred = [index for index, item in enumerate(items) if item[3] in ("ins", "equal")]
        pool = preferred or list(range(len(items)))
        return min(pool, key=lambda idx: _range_distance(start, end, items[idx][1], items[idx][2]))

    def _emit_items_with_comments(self, paragraph, items, target_map):
        for index, (element, _start, _end, _kind) in enumerate(items):
            comments = target_map.get(index, [])
            for comment_id, _raw, _text in comments:
                paragraph.append(self._comment_range_start(comment_id))
            paragraph.append(element)
            for comment_id, _raw, _text in reversed(comments):
                paragraph.append(self._comment_range_end(comment_id))
                paragraph.append(self._comment_reference_run(comment_id))

    def build_revised_paragraph(self, original_paragraph, info, revised_text, paragraph_index):
        clean_text, placeholders = _parse_placeholders(revised_text, self.keep_inline)
        comments = self._register_placeholders(placeholders, paragraph_index)
        operations = _word_ops(info.text, clean_text)
        items = []
        for kind, text, start, end in operations:
            if kind == "equal":
                element = self._run(text, info.rPr)
            elif kind == "del":
                element = self._track_del(text, info.rPr)
            else:
                element = self._track_ins(text, info.rPr)
            items.append((element, start, end, kind))
        target_map = {}
        fallback_comments = []
        placeholder_queue = list(placeholders)
        for comment in comments:
            source = placeholder_queue.pop(0)
            anchor_index = self._find_anchor(items, source["anchor_start"], source["anchor_end"])
            if not items or anchor_index is None:
                fallback_comments.append(comment)
            else:
                target_map.setdefault(anchor_index, []).append(comment)
        new_paragraph = ET.Element(W + "p", dict(original_paragraph.attrib))
        if info.pPr is not None:
            new_paragraph.append(copy.deepcopy(info.pPr))
        self._emit_items_with_comments(new_paragraph, items, target_map)
        for comment_id, _raw, _text in fallback_comments:
            new_paragraph.append(self._comment_range_start(comment_id))
            new_paragraph.append(self._comment_range_end(comment_id))
            new_paragraph.append(self._comment_reference_run(comment_id))
        self.changed_paragraphs += 1
        return new_paragraph

    def build_deleted_paragraph(self, original_paragraph, info, paragraph_index):
        new_paragraph = ET.Element(W + "p", dict(original_paragraph.attrib))
        pPr = copy.deepcopy(info.pPr) if info.pPr is not None else ET.Element(W + "pPr")
        rPr = pPr.find(W + "rPr")
        if rPr is None:
            rPr = ET.Element(W + "rPr")
            sectPr = pPr.find(W + "sectPr")
            if sectPr is None:
                pPr.append(rPr)
            else:
                pPr.insert(list(pPr).index(sectPr), rPr)
        self.deletions += 1
        ET.SubElement(rPr, W + "del", self._change_attrs(self.allocator.allocate()))
        new_paragraph.append(pPr)
        for kind, text, _start, _end in _word_ops(info.text, ""):
            if kind == "del":
                new_paragraph.append(self._track_del(text, info.rPr))
        self.deleted_paragraphs += 1
        return new_paragraph

    def build_inserted_paragraph(self, revised_text, paragraph_index):
        clean_text, placeholders = _parse_placeholders(revised_text, self.keep_inline)
        comments = self._register_placeholders(placeholders, paragraph_index)
        new_paragraph = ET.Element(W + "p")
        pPr = ET.SubElement(new_paragraph, W + "pPr")
        rPr = ET.SubElement(pPr, W + "rPr")
        self.insertions += 1
        ET.SubElement(rPr, W + "ins", self._change_attrs(self.allocator.allocate()))
        items = []
        for kind, text, start, end in _word_ops("", clean_text):
            if kind == "ins":
                items.append((self._track_ins(text, None), start, end, kind))
            elif kind == "equal":
                items.append((self._run(text, None), start, end, kind))
        target_map = {}
        fallback_comments = []
        placeholder_queue = list(placeholders)
        for comment in comments:
            source = placeholder_queue.pop(0)
            anchor_index = self._find_anchor(items, source["anchor_start"], source["anchor_end"])
            if anchor_index is None:
                fallback_comments.append(comment)
            else:
                target_map.setdefault(anchor_index, []).append(comment)
        self._emit_items_with_comments(new_paragraph, items, target_map)
        for comment_id, _raw, _text in fallback_comments:
            new_paragraph.append(self._comment_range_start(comment_id))
            new_paragraph.append(self._comment_range_end(comment_id))
            new_paragraph.append(self._comment_reference_run(comment_id))
        self.inserted_paragraphs += 1
        return new_paragraph

    def handle_pair(self, original_paragraph, info, revised_text, paragraph_index):
        has_placeholders = bool(PLACEHOLDER_RE.search(revised_text))
        if info.kind == "standard":
            if info.text == revised_text and not has_placeholders:
                return None
            return self.build_revised_paragraph(original_paragraph, info, revised_text, paragraph_index)
        if info.text == revised_text and not has_placeholders:
            return None
        added = 0
        if has_placeholders:
            _clean, placeholders = _parse_placeholders(revised_text, self.keep_inline)
            comments = self._register_placeholders(placeholders, paragraph_index)
            added = len(comments)
            insert_at = 1 if list(original_paragraph) and list(original_paragraph)[0].tag == W + "pPr" else 0
            for comment_id, _raw, _text in comments:
                original_paragraph.insert(insert_at, self._comment_range_start(comment_id))
                insert_at += 1
            for comment_id, _raw, _text in reversed(comments):
                original_paragraph.append(self._comment_range_end(comment_id))
                original_paragraph.append(self._comment_reference_run(comment_id))
        self.skipped_complex.append(
            {
                "paragraph_index": paragraph_index,
                "reason": info.reason or "complex paragraph",
                "text": info.text,
                "action": (
                    "preserved original text; margin comment added"
                    if added
                    else "preserved unchanged; revision skipped"
                ),
                "comments_added": added,
            }
        )
        self.changed_paragraphs += 1
        return None

    def handle_delete(self, original_paragraph, info, paragraph_index):
        if info.kind == "complex":
            self.skipped_complex.append(
                {
                    "paragraph_index": paragraph_index,
                    "reason": info.reason or "complex paragraph",
                    "text": info.text,
                    "action": "preserved unchanged; deletion skipped",
                    "comments_added": 0,
                }
            )
            self.deleted_paragraphs += 1
            return original_paragraph
        return self.build_deleted_paragraph(original_paragraph, info, paragraph_index)

    def record_table_paragraphs(self, body):
        table_index = 0
        for child in list(body):
            if child.tag != W + "tbl":
                continue
            for paragraph in child.iter(W + "p"):
                text = _paragraph_text_from_element(paragraph)
                if not text.strip():
                    continue
                self.skipped_complex.append(
                    {
                        "paragraph_index": None,
                        "table_index": table_index,
                        "location": "table",
                        "reason": "table paragraph preserved unchanged",
                        "text": text,
                        "action": "preserved unchanged",
                        "comments_added": 0,
                    }
                )
            table_index += 1


def _ensure_content_type(parts):
    name = "[Content_Types].xml"
    original = parts.get(name)
    if original is None:
        root = ET.Element(f"{{{CT_NS}}}Types")
    else:
        root = docx_safety.parse_xml(original, "[Content_Types].xml")
    exists = False
    for element in root:
        if element.tag == f"{{{CT_NS}}}Override" and element.attrib.get("PartName") == "/word/comments.xml":
            exists = True
            if element.attrib.get("ContentType") != COMMENTS_CONTENT_TYPE:
                element.attrib["ContentType"] = COMMENTS_CONTENT_TYPE
            break
    if not exists:
        ET.SubElement(
            root,
            f"{{{CT_NS}}}Override",
            {"PartName": "/word/comments.xml", "ContentType": COMMENTS_CONTENT_TYPE},
        )
    parts[name] = _serialize_xml(root, original, [("", CT_NS)])


def _ensure_comments_relationship(parts):
    name = "word/_rels/document.xml.rels"
    original = parts.get(name)
    if original is None:
        root = ET.Element(f"{{{PKG_REL_NS}}}Relationships")
        id_source = ""
    else:
        root = docx_safety.parse_xml(original, "word/_rels/document.xml.rels")
        id_source = original.decode("utf-8", errors="ignore")
    has_comments = False
    used_ids = set()
    for element in root:
        if element.tag != f"{{{PKG_REL_NS}}}Relationship":
            continue
        rel_id = element.attrib.get("Id", "")
        used_ids.add(rel_id)
        if element.attrib.get("Type") == REL_COMMENTS:
            has_comments = True
    if not has_comments:
        counter = 1
        for match in re.finditer(r'rId(\d+)', id_source):
            counter = max(counter, int(match.group(1)) + 1)
        candidate = f"rId{counter}"
        while candidate in used_ids:
            counter += 1
            candidate = f"rId{counter}"
        ET.SubElement(
            root,
            f"{{{PKG_REL_NS}}}Relationship",
            {"Id": candidate, "Type": REL_COMMENTS, "Target": "comments.xml"},
        )
    parts[name] = _serialize_xml(root, original, [("", PKG_REL_NS)])


def _make_comment(comment, author, timestamp):
    element = ET.Element(
        W + "comment",
        {
            W + "id": str(comment["id"]),
            W + "author": author,
            W + "date": timestamp,
            W + "initials": _initials(author),
        },
    )
    paragraph = ET.SubElement(element, W + "p")
    run = ET.SubElement(paragraph, W + "r")
    text = ET.SubElement(run, W + "t", {XML_SPACE: "preserve"})
    text.text = comment["text"]
    return element


def build_redline(original_path, revised_path, out_path, author="Humanise Editorial Review", timestamp=None, keep_inline=False):
    original_path = Path(original_path)
    revised_path = Path(revised_path)
    out_path = Path(out_path)
    if not original_path.is_file():
        raise ValueError(f"original docx not found: {original_path}")
    if not revised_path.is_file():
        raise ValueError(f"revised input not found: {revised_path}")
    if original_path.suffix.lower() != ".docx":
        raise ValueError("original input must be a .docx file")
    docx_safety.ensure_xml_safe_text(str(author), "author")
    moment = _normalise_timestamp(timestamp)
    revised_paragraphs = _read_revised_paragraphs(revised_path)
    for paragraph in revised_paragraphs:
        docx_safety.ensure_xml_safe_text(paragraph, "revised text")
    try:
        with zipfile.ZipFile(original_path, "r") as archive:
            zip_infos = archive.infolist()
            docx_safety.validate_zip_infos(zip_infos)
            parts = {
                info.filename: docx_safety.read_zip_entry(archive, info)
                for info in zip_infos
                if not info.filename.endswith("/")
            }
            actual_total = sum(len(data) for data in parts.values())
            if actual_total > docx_safety.MAX_TOTAL_BYTES:
                raise ValueError("docx ZIP contents exceed the total uncompressed limit")
            comment = archive.comment
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        raise ValueError(f"cannot read original docx: {exc}") from exc
    if "word/document.xml" not in parts:
        raise ValueError("original docx has no word/document.xml")
    original_document_bytes = parts["word/document.xml"]
    document_root = docx_safety.parse_xml(original_document_bytes, "word/document.xml")
    body = document_root.find(W + "body")
    if body is None:
        raise ValueError("word/document.xml has no w:body element")
    existing_comments_bytes = parts.get("word/comments.xml")
    comments_root = None
    if existing_comments_bytes is not None:
        comments_root = docx_safety.parse_xml(existing_comments_bytes, "word/comments.xml")
    allocator = IdAllocator([document_root, comments_root])
    builder = RedlineBuilder(author, moment, keep_inline, allocator)

    original_paragraphs = [child for child in list(body) if child.tag == W + "p"]
    paragraph_infos = [_analyse_paragraph(paragraph) for paragraph in original_paragraphs]
    builder.record_table_paragraphs(body)

    replacements = {}
    pending = {}
    matcher = difflib.SequenceMatcher(
        None,
        [info.text for info in paragraph_infos],
        revised_paragraphs,
        autojunk=False,
    )
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                oi = i1 + offset
                rj = j1 + offset
                replacement = builder.handle_pair(
                    original_paragraphs[oi],
                    paragraph_infos[oi],
                    revised_paragraphs[rj],
                    oi,
                )
                if replacement is not None:
                    replacements[oi] = replacement
        elif tag == "replace":
            original_count = i2 - i1
            revised_count = j2 - j1
            for offset in range(max(original_count, revised_count)):
                if offset < original_count and offset < revised_count:
                    oi = i1 + offset
                    rj = j1 + offset
                    replacement = builder.handle_pair(
                        original_paragraphs[oi],
                        paragraph_infos[oi],
                        revised_paragraphs[rj],
                        oi,
                    )
                    if replacement is not None:
                        replacements[oi] = replacement
                elif offset < original_count:
                    oi = i1 + offset
                    replacements[oi] = builder.handle_delete(
                        original_paragraphs[oi],
                        paragraph_infos[oi],
                        oi,
                    )
                else:
                    rj = j1 + offset
                    pending.setdefault(i2, []).append(
                        builder.build_inserted_paragraph(revised_paragraphs[rj], i2)
                    )
        elif tag == "delete":
            for oi in range(i1, i2):
                replacements[oi] = builder.handle_delete(
                    original_paragraphs[oi],
                    paragraph_infos[oi],
                    oi,
                )
        elif tag == "insert":
            inserted = []
            for rj in range(j1, j2):
                inserted.append(builder.build_inserted_paragraph(revised_paragraphs[rj], i1))
            pending.setdefault(i1, []).extend(inserted)

    new_children = []
    paragraph_counter = 0
    total_paragraphs = len(original_paragraphs)
    for child in list(body):
        if child.tag == W + "p":
            for inserted in pending.pop(paragraph_counter, []):
                new_children.append(inserted)
            new_children.append(replacements.get(paragraph_counter, child))
            paragraph_counter += 1
        elif child.tag == W + "sectPr":
            if paragraph_counter == total_paragraphs:
                for inserted in pending.pop(paragraph_counter, []):
                    new_children.append(inserted)
            new_children.append(child)
        else:
            new_children.append(child)
    if paragraph_counter == total_paragraphs:
        for inserted in pending.pop(paragraph_counter, []):
            new_children.append(inserted)
    for child in list(body):
        body.remove(child)
    for child in new_children:
        body.append(child)

    modified_parts = {"word/document.xml": _serialize_xml(document_root, original_document_bytes)}
    if builder.comments_added:
        original_comments_bytes = existing_comments_bytes
        if comments_root is None:
            comments_root = ET.Element(W + "comments")
        for item in builder.comments_added:
            comments_root.append(_make_comment(item, author, moment))
        parts["word/comments.xml"] = _serialize_xml(comments_root, original_comments_bytes)
        modified_parts["word/comments.xml"] = parts["word/comments.xml"]
        _ensure_content_type(parts)
        modified_parts["[Content_Types].xml"] = parts["[Content_Types].xml"]
        _ensure_comments_relationship(parts)
        modified_parts["word/_rels/document.xml.rels"] = parts["word/_rels/document.xml.rels"]

    original_names = {info.filename for info in zip_infos}
    new_names = [name for name in modified_parts if name not in original_names]
    new_names.extend(
        name
        for name in ("word/comments.xml", "word/_rels/document.xml.rels")
        if name in parts and name not in original_names and name not in new_names
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".humanise-redline-", suffix=".docx", dir=str(out_path.parent))
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        with zipfile.ZipFile(temp_path, "w") as archive:
            if comment:
                archive.comment = comment
            for info in zip_infos:
                if info.filename.endswith("/"):
                    continue
                data = modified_parts.get(info.filename, parts[info.filename])
                new_info = copy.copy(info)
                new_info.compress_type = info.compress_type
                archive.writestr(new_info, data)
            for name in new_names:
                new_info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                new_info.compress_type = zipfile.ZIP_DEFLATED
                new_info.external_attr = 0o600 << 16
                archive.writestr(new_info, parts[name])
        os.replace(str(temp_path), str(out_path))
    except Exception:
        try:
            temp_path.unlink()
        except OSError:
            pass
        raise

    return {
        "original": str(original_path),
        "revised": str(revised_path),
        "out": str(out_path),
        "author": author,
        "timestamp": moment,
        "format": "docx",
        "keep_inline_markers": keep_inline,
        "paragraphs": {
            "original": len(original_paragraphs),
            "revised": len(revised_paragraphs),
            "changed": builder.changed_paragraphs,
            "inserted": builder.inserted_paragraphs,
            "deleted": builder.deleted_paragraphs,
        },
        "tracked_changes": {
            "insertions": builder.insertions,
            "deletions": builder.deletions,
        },
        "placeholders_stripped": builder.placeholders_stripped,
        "comments_added": builder.comments_added,
        "skipped_complex_paragraphs": builder.skipped_complex,
    }


def render_text(summary):
    lines = [
        "Redline export complete.",
        f"Output: {summary['out']}",
        f"Original: {summary['original']}",
        f"Revised: {summary['revised']}",
        f"Author: {summary['author']}",
        f"Timestamp: {summary['timestamp']}",
        (
            "Paragraphs: "
            f"{summary['paragraphs']['original']} original, "
            f"{summary['paragraphs']['revised']} revised, "
            f"{summary['paragraphs']['changed']} changed, "
            f"{summary['paragraphs']['inserted']} inserted, "
            f"{summary['paragraphs']['deleted']} deleted"
        ),
        (
            "Tracked changes: "
            f"{summary['tracked_changes']['insertions']} insertions, "
            f"{summary['tracked_changes']['deletions']} deletions"
        ),
        f"Placeholders removed from prose: {summary['placeholders_stripped']}",
        f"Comments added: {len(summary['comments_added'])}",
    ]
    for comment in summary["comments_added"]:
        lines.append(
            f"  - comment {comment['id']} ({comment['kind']}, paragraph {comment['paragraph_index']}): {comment['marker']}"
        )
    lines.append(f"Skipped complex paragraphs: {len(summary['skipped_complex_paragraphs'])}")
    for item in summary["skipped_complex_paragraphs"]:
        location = f"table {item['table_index']}" if "table_index" in item else f"paragraph {item['paragraph_index']}"
        lines.append(f"  - {location} ({item['reason']}): {item['action']}")
    lines.append(f"Keep inline markers: {'yes' if summary['keep_inline_markers'] else 'no'}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Export track changes and margin comments to a Word .docx file.")
    parser.add_argument("--original", required=True, help="Original .docx file to revise.")
    parser.add_argument("--revised", required=True, help="Revised .md, .txt, or .docx file.")
    parser.add_argument("--out", required=True, help="Output .docx file.")
    parser.add_argument("--author", default="Humanise Editorial Review", help="Author name for revisions and comments.")
    parser.add_argument("--timestamp", default=None, help="Optional ISO-8601 UTC timestamp for revisions and comments.")
    parser.add_argument(
        "--keep-inline-markers",
        action="store_true",
        help="Keep raw placeholder markers in the prose instead of removing them.",
    )
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    try:
        summary = build_redline(
            args.original,
            args.revised,
            args.out,
            author=args.author,
            timestamp=args.timestamp,
            keep_inline=args.keep_inline_markers,
        )
    except (OSError, ValueError) as exc:
        print(f"docx_redline.py: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(render_text(summary))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
