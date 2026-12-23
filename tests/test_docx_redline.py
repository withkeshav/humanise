import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import DOCX_REDLINE_PATH, ROOT

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
W14_NS = "http://schemas.microsoft.com/office/word/2010/wordml"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
REL_COMMENTS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
COMMENTS_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"
W = f"{{{W_NS}}}"
W_ID = f"{{{W_NS}}}id"

STYLES_BYTES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    f'<w:styles xmlns:w="{W_NS}"><w:style w:type="paragraph" w:styleId="Normal">'
    '<w:name w:val="Normal"/></w:style></w:styles>'
)
NUMBERING_BYTES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    f'<w:numbering xmlns:w="{W_NS}"><w:abstractNum w:abstractNumId="0">'
    '<w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl>'
    "</w:abstractNum></w:numbering>"
)
HEADER_BYTES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    f'<w:hdr xmlns:w="{W_NS}"><w:p><w:r><w:t>Header text intact.</w:t></w:r></w:p></w:hdr>'
)
FOOTER_BYTES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    f'<w:ftr xmlns:w="{W_NS}"><w:p><w:r><w:t>Footer text intact.</w:t></w:r></w:p></w:ftr>'
)
FOOTNOTES_BYTES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    f'<w:footnotes xmlns:w="{W_NS}"><w:footnote w:id="1"><w:p><w:r>'
    "<w:t>Footnote text intact.</w:t></w:r></w:p></w:footnote></w:footnotes>"
)
UNCHANGED_ENTRIES = {
    "word/styles.xml": STYLES_BYTES,
    "word/numbering.xml": NUMBERING_BYTES,
    "word/header1.xml": HEADER_BYTES,
    "word/footer1.xml": FOOTER_BYTES,
    "word/footnotes.xml": FOOTNOTES_BYTES,
}


def para(text, bold=False, style="Normal"):
    rpr = "<w:rPr><w:b/></w:rPr>" if bold else ""
    return (
        f'<w:p><w:pPr><w:pStyle w:val="{escape(style)}"/></w:pPr>'
        f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
    )


def make_docx(path, body_xml, comments_xml=None, rels_xml=None):
    overrides = [
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>',
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>',
        '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>',
        '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>',
        '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>',
        '<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/>',
    ]
    if comments_xml is not None:
        overrides.append(
            f'<Override PartName="/word/comments.xml" ContentType="{COMMENTS_CONTENT_TYPE}"/>'
        )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Types xmlns="{CT_NS}">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        + "".join(overrides)
        + "</Types>"
    )
    package_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Relationships xmlns="{PKG_REL_NS}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    if rels_xml is None and comments_xml is not None:
        rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<Relationships xmlns="{PKG_REL_NS}">'
            f'<Relationship Id="rId5" Type="{REL_COMMENTS}" Target="comments.xml"/>'
            "</Relationships>"
        )
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:mc="{MC_NS}" '
        f'xmlns:w14="{W14_NS}" mc:Ignorable="w14"><w:body>'
        + body_xml
        + '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr>'
        "</w:body></w:document>"
    )
    entries = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": package_rels,
        "word/document.xml": document,
        **UNCHANGED_ENTRIES,
    }
    if comments_xml is not None:
        entries["word/comments.xml"] = comments_xml
    if rels_xml is not None:
        entries["word/_rels/document.xml.rels"] = rels_xml
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-B", str(DOCX_REDLINE_PATH), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def all_xml_texts(zip_path):
    with zipfile.ZipFile(zip_path) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise AssertionError(f"corrupt ZIP entry: {bad}")
        names = archive.namelist()
        entries = {name: archive.read(name) for name in names}
    xml_entries = {}
    for name, data in entries.items():
        if name.endswith(".xml") or name.endswith(".rels"):
            xml_entries[name] = data
    return names, entries, xml_entries


def tree_signature(element):
    text = (element.text or "").strip()
    return (
        element.tag,
        tuple(sorted(element.attrib.items())),
        text,
        tuple(tree_signature(child) for child in list(element)),
    )


def paragraph_texts(document_root):
    body = document_root.find(W + "body")
    result = []
    for child in list(body):
        if child.tag != W + "p":
            continue
        result.append("".join(node.text or "" for node in child.iter(W + "t")))
    return result


class DocxRedlineTests(unittest.TestCase):
    def test_txt_revised_standard_paragraphs_emit_clean_track_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            revised = root / "revised.txt"
            output = root / "redlined.docx"
            make_docx(
                original,
                para("The quick brown fox jumps over the lazy dog.", bold=True)
                + para("The team met on Tuesday."),
            )
            revised.write_text(
                "The quick red fox leaps over the lazy dog.\n\nThe team met on Wednesday.\n",
                encoding="utf-8",
            )
            proc = run_cli(
                "--original",
                str(original),
                "--revised",
                str(revised),
                "--out",
                str(output),
                "--author",
                "Test Reviewer",
                "--timestamp",
                "2026-12-22T12:00:00Z",
                "--format",
                "json",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            summary = json.loads(proc.stdout)
            self.assertEqual(summary["author"], "Test Reviewer")
            self.assertEqual(summary["timestamp"], "2026-12-22T12:00:00Z")
            self.assertEqual(summary["paragraphs"]["changed"], 2)
            self.assertEqual(summary["comments_added"], [])
            self.assertEqual(summary["skipped_complex_paragraphs"], [])

            names, entries, xml_entries = all_xml_texts(output)
            self.assertNotIn("word/comments.xml", names)
            self.assertEqual(set(names), {
                "[Content_Types].xml",
                "_rels/.rels",
                "word/document.xml",
            } | set(UNCHANGED_ENTRIES))
            for name, data in xml_entries.items():
                self.assertNotRegex(data, rb"\bns\d+:", f"auto namespace prefix in {name}")
                ET.fromstring(data)
            for name, expected in UNCHANGED_ENTRIES.items():
                self.assertEqual(entries[name], expected.encode("utf-8"), f"{name} changed")

            document_bytes = entries["word/document.xml"]
            self.assertIn(b"<w:ins", document_bytes)
            self.assertIn(b"<w:del", document_bytes)
            self.assertIn(b"<w:delText", document_bytes)
            self.assertIn(b'xml:space="preserve"', document_bytes)
            self.assertIn(b'xmlns:w14="' + W14_NS.encode("utf-8") + b'"', document_bytes)
            self.assertIn(b'xmlns:mc="' + MC_NS.encode("utf-8") + b'"', document_bytes)
            document_root = ET.fromstring(document_bytes)
            insertions = list(document_root.iter(W + "ins"))
            deletions = list(document_root.iter(W + "del"))
            self.assertTrue(insertions)
            self.assertTrue(deletions)
            ins_values = [
                "".join(t.text or "" for t in element.iter(W + "t"))
                for element in insertions
            ]
            del_values = [
                "".join(t.text or "" for t in element.iter(W + "delText"))
                for element in deletions
            ]
            self.assertTrue(any("red " in value for value in ins_values), ins_values)
            self.assertTrue(any("leaps " in value for value in ins_values), ins_values)
            self.assertTrue(any("brown " in value for value in del_values), del_values)
            self.assertTrue(any("jumps " in value for value in del_values), del_values)
            self.assertTrue(any("Wednesday." in value for value in ins_values), ins_values)
            self.assertTrue(any("Tuesday." in value for value in del_values), del_values)
            for element in insertions + deletions:
                self.assertEqual(element.attrib[W + "author"], "Test Reviewer")
                self.assertEqual(element.attrib[W + "date"], "2026-12-22T12:00:00Z")
            first_para = document_root.find(W + "body").find(W + "p")
            self.assertIsNotNone(first_para.find(W + "pPr").find(W + "pStyle"))
            for change in first_para.findall(W + "ins") + first_para.findall(W + "del"):
                bold = change.find(W + "r").find(W + "rPr").find(W + "b")
                self.assertIsNotNone(bold, "run formatting must be preserved inside revisions")
            self.assertNotIn("ns0:", document_bytes.decode("utf-8"))

    def test_md_placeholders_become_margin_comments_and_clean_prose(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            revised = root / "revised.md"
            output = root / "redlined.docx"
            make_docx(
                original,
                para("The quick brown fox jumps over the lazy dog.")
                + para("The team met on Tuesday."),
            )
            revised.write_text(
                "The quick red fox jumps over the lazy dog. [CITATION NEEDED: Smith 2024]\n\n"
                "The team met on Wednesday with [UNVERIFIED: date check] new members.\n",
                encoding="utf-8",
            )
            proc = run_cli(
                "--original",
                str(original),
                "--revised",
                str(revised),
                "--out",
                str(output),
                "--author",
                "Editorial Bot",
                "--timestamp",
                "2026-12-22T12:34:56Z",
                "--format",
                "json",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            summary = json.loads(proc.stdout)
            self.assertEqual(summary["placeholders_stripped"], 2)
            self.assertEqual(len(summary["comments_added"]), 2)
            self.assertEqual(
                [item["kind"] for item in summary["comments_added"]],
                ["CITATION NEEDED", "UNVERIFIED"],
            )
            self.assertEqual(
                [item["paragraph_index"] for item in summary["comments_added"]],
                [0, 1],
            )

            names, entries, xml_entries = all_xml_texts(output)
            self.assertIn("word/comments.xml", names)
            self.assertIn("word/_rels/document.xml.rels", names)
            for name, data in xml_entries.items():
                self.assertNotRegex(data, rb"\bns\d+:", f"auto namespace prefix in {name}")
                ET.fromstring(data)
            for name, expected in UNCHANGED_ENTRIES.items():
                self.assertEqual(entries[name], expected.encode("utf-8"), f"{name} changed")

            document_root = ET.fromstring(entries["word/document.xml"])
            texts = paragraph_texts(document_root)
            self.assertEqual(len(texts), 2)
            self.assertNotIn("[CITATION NEEDED", texts[0])
            self.assertNotIn("[UNVERIFIED", texts[1])
            self.assertIn("The quick red fox", texts[0])
            self.assertIn("with  new members", texts[1])

            comments_root = ET.fromstring(entries["word/comments.xml"])
            comments = list(comments_root.findall(W + "comment"))
            self.assertEqual(len(comments), 2)
            report_ids = [item["id"] for item in summary["comments_added"]]
            self.assertEqual([int(comment.attrib[W + "id"]) for comment in comments], report_ids)
            for comment, marker in zip(comments, ("[CITATION NEEDED: Smith 2024]", "[UNVERIFIED: date check]")):
                self.assertEqual(comment.attrib[W + "author"], "Editorial Bot")
                self.assertEqual(comment.attrib[W + "date"], "2026-12-22T12:34:56Z")
                text = "".join(node.text or "" for node in comment.iter(W + "t"))
                self.assertIn(marker, text)
                self.assertIn("writer review", text)
            for comment_id in report_ids:
                self.assertEqual(len(document_root.findall(f".//{W}commentRangeStart[@{W_ID}='{comment_id}']")), 1)
                self.assertEqual(len(document_root.findall(f".//{W}commentRangeEnd[@{W_ID}='{comment_id}']")), 1)
                self.assertEqual(len(document_root.findall(f".//{W}commentReference[@{W_ID}='{comment_id}']")), 1)

            content_types = ET.fromstring(entries["[Content_Types].xml"])
            overrides = [
                element.attrib
                for element in content_types
                if element.tag == f"{{{CT_NS}}}Override"
                and element.attrib.get("PartName") == "/word/comments.xml"
            ]
            self.assertEqual(len(overrides), 1)
            self.assertEqual(overrides[0]["ContentType"], COMMENTS_CONTENT_TYPE)
            rels = ET.fromstring(entries["word/_rels/document.xml.rels"])
            comment_rels = [
                element
                for element in rels
                if element.tag == f"{{{PKG_REL_NS}}}Relationship"
                and element.attrib.get("Type") == REL_COMMENTS
            ]
            self.assertEqual(len(comment_rels), 1)
            self.assertEqual(comment_rels[0].attrib.get("Target"), "comments.xml")

            all_ids = []
            for element in document_root.iter():
                if element.tag in {W + "ins", W + "del", W + "commentRangeStart", W + "commentRangeEnd", W + "commentReference"}:
                    all_ids.append((element.tag, int(element.attrib[W + "id"])))
            change_ids = [value for tag, value in all_ids if tag in {W + "ins", W + "del"}]
            self.assertEqual(len(change_ids), len(set(change_ids)))
            self.assertEqual(len(report_ids), len(set(report_ids)))
            self.assertFalse(set(change_ids) & set(report_ids))

    def test_keep_inline_markers_keeps_markers_and_still_adds_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            revised = root / "revised.md"
            output = root / "redlined.docx"
            make_docx(original, para("Claim needs support."))
            revised.write_text("Claim needs support. [LEGAL REVIEW NEEDED: check wording]\n", encoding="utf-8")
            proc = run_cli(
                "--original",
                str(original),
                "--revised",
                str(revised),
                "--out",
                str(output),
                "--keep-inline-markers",
                "--format",
                "json",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            summary = json.loads(proc.stdout)
            self.assertTrue(summary["keep_inline_markers"])
            self.assertEqual(summary["placeholders_stripped"], 0)
            self.assertEqual(len(summary["comments_added"]), 1)
            names, entries, _xml = all_xml_texts(output)
            self.assertIn("word/comments.xml", names)
            document_root = ET.fromstring(entries["word/document.xml"])
            text = "".join(node.text or "" for node in document_root.iter(W + "t"))
            self.assertIn("[LEGAL REVIEW NEEDED: check wording]", text)
            self.assertIn("LEGAL REVIEW NEEDED", summary["comments_added"][0]["text"])

    def test_revised_docx_input_and_text_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            revised = root / "revised.docx"
            output = root / "redlined.docx"
            make_docx(original, para("First paragraph stays.") + para("Second paragraph changes."))
            make_docx(revised, para("First paragraph stays.") + para("Second paragraph changed."))
            proc = run_cli(
                "--original",
                str(original),
                "--revised",
                str(revised),
                "--out",
                str(output),
                "--format",
                "text",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertIn("Redline export complete.", proc.stdout)
            self.assertIn("Paragraphs: 2 original, 2 revised", proc.stdout)
            self.assertIn("Skipped complex paragraphs: 0", proc.stdout)
            names, entries, _xml = all_xml_texts(output)
            self.assertIn("word/document.xml", names)
            self.assertIn(b"<w:ins", entries["word/document.xml"])
            document_root = ET.fromstring(entries["word/document.xml"])
            values = [
                "".join(t.text or "" for t in element.iter(W + "t"))
                for element in document_root.iter(W + "ins")
            ]
            self.assertTrue(any("changed." in value for value in values), values)

    def test_complex_paragraphs_and_tables_are_preserved_and_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            revised = root / "revised.md"
            output = root / "redlined.docx"
            hyperlink = (
                '<w:p><w:hyperlink r:id="rId9"><w:r>'
                '<w:t xml:space="preserve">Hyperlink text unchanged.</w:t></w:r></w:hyperlink></w:p>'
            )
            mixed = (
                "<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>Bold part</w:t></w:r>"
                "<w:r><w:rPr><w:i/></w:rPr><w:t xml:space=\"preserve\"> italic part.</w:t></w:r></w:p>"
            )
            table = (
                "<w:tbl><w:tblPr><w:tblW w:w=\"0\" w:type=\"auto\"/></w:tblPr>"
                "<w:tr><w:tc><w:p><w:r><w:t>Cell text intact.</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
            )
            rels = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                f'<Relationships xmlns="{PKG_REL_NS}">'
                '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.com" TargetMode="External"/>'
                "</Relationships>"
            )
            make_docx(
                original,
                para("The quick brown fox jumps over the lazy dog.") + hyperlink + mixed + table,
                rels_xml=rels,
            )
            revised.write_text(
                "The quick red fox jumps over the lazy dog.\n\n"
                "Hyperlink text changed.\n\n"
                "Bold part changed.\n",
                encoding="utf-8",
            )
            proc = run_cli(
                "--original",
                str(original),
                "--revised",
                str(revised),
                "--out",
                str(output),
                "--format",
                "json",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            summary = json.loads(proc.stdout)
            skipped = summary["skipped_complex_paragraphs"]
            reasons = [item["reason"] for item in skipped]
            self.assertIn("hyperlink", reasons)
            self.assertIn("mixed run formatting", reasons)
            self.assertTrue(any(item.get("location") == "table" for item in skipped), skipped)
            hyperlink_item = next(item for item in skipped if item["reason"] == "hyperlink")
            self.assertEqual(hyperlink_item["paragraph_index"], 1)
            self.assertEqual(hyperlink_item["action"], "preserved unchanged; revision skipped")

            names, entries, xml_entries = all_xml_texts(output)
            for name, data in xml_entries.items():
                self.assertNotRegex(data, rb"\bns\d+:", f"auto namespace prefix in {name}")
                ET.fromstring(data)
            for name, expected in UNCHANGED_ENTRIES.items():
                self.assertEqual(entries[name], expected.encode("utf-8"), f"{name} changed")
            document_root = ET.fromstring(entries["word/document.xml"])
            with zipfile.ZipFile(original) as archive:
                original_root = ET.fromstring(archive.read("word/document.xml"))
            output_hyperlink = next(document_root.iter(W + "hyperlink"))
            original_hyperlink = next(original_root.iter(W + "hyperlink"))
            self.assertEqual(tree_signature(output_hyperlink), tree_signature(original_hyperlink))
            output_table = next(document_root.iter(W + "tbl"))
            original_table = next(original_root.iter(W + "tbl"))
            self.assertEqual(tree_signature(output_table), tree_signature(original_table))
            output_mixed = next(
                paragraph
                for paragraph in document_root.iter(W + "p")
                if any((node.text or "") == " italic part." for node in paragraph.iter(W + "t"))
            )
            original_mixed = next(
                paragraph
                for paragraph in original_root.iter(W + "p")
                if any((node.text or "") == " italic part." for node in paragraph.iter(W + "t"))
            )
            self.assertEqual(tree_signature(output_mixed), tree_signature(original_mixed))
            self.assertIn(b"<w:ins", entries["word/document.xml"])
            self.assertIn(b"<w:del", entries["word/document.xml"])

    def test_existing_comments_merge_and_ids_start_after_highest_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            revised = root / "revised.md"
            output = root / "redlined.docx"
            existing_comments = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                f'<w:comments xmlns:w="{W_NS}"><w:comment w:id="7" w:author="Existing Reviewer" '
                'w:date="2026-12-01T00:00:00Z" w:initials="ER"><w:p><w:r>'
                "<w:t>Existing comment text.</w:t></w:r></w:p></w:comment></w:comments>"
            )
            commented_paragraph = (
                '<w:p><w:bookmarkStart w:id="42" w:name="existing-bookmark"/>'
                '<w:commentRangeStart w:id="7"/><w:r>'
                '<w:t xml:space="preserve">Existing commented text.</w:t></w:r>'
                '<w:commentRangeEnd w:id="7"/><w:r><w:commentReference w:id="7"/></w:r>'
                '<w:bookmarkEnd w:id="42"/></w:p>'
            )
            make_docx(
                original,
                commented_paragraph + para("The original sentence needs a clearer verb."),
                comments_xml=existing_comments,
            )
            revised.write_text(
                "Existing commented text.\n\n"
                "The revised sentence has a clearer verb. [FINANCE REVIEW NEEDED: confirm the figure]\n",
                encoding="utf-8",
            )
            proc = run_cli(
                "--original",
                str(original),
                "--revised",
                str(revised),
                "--out",
                str(output),
                "--format",
                "json",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            summary = json.loads(proc.stdout)
            new_comment_ids = [item["id"] for item in summary["comments_added"]]
            self.assertEqual(len(new_comment_ids), 1)
            self.assertGreater(new_comment_ids[0], 42)
            self.assertEqual(summary["comments_added"][0]["paragraph_index"], 1)

            names, entries, xml_entries = all_xml_texts(output)
            for name, data in xml_entries.items():
                self.assertNotRegex(data, rb"\bns\d+:", f"auto namespace prefix in {name}")
                ET.fromstring(data)
            comments_root = ET.fromstring(entries["word/comments.xml"])
            comments = list(comments_root.findall(W + "comment"))
            self.assertEqual(len(comments), 2)
            self.assertEqual(int(comments[0].attrib[W + "id"]), 7)
            self.assertEqual("".join(n.text or "" for n in comments[0].iter(W + "t")), "Existing comment text.")
            self.assertEqual(int(comments[1].attrib[W + "id"]), new_comment_ids[0])

            document_root = ET.fromstring(entries["word/document.xml"])
            self.assertEqual(len(document_root.findall(f".//{W}commentRangeStart[@{W_ID}='7']")), 1)
            self.assertEqual(len(document_root.findall(f".//{W}bookmarkStart[@{W_ID}='42']")), 1)
            new_ids = []
            for element in document_root.iter():
                if element.tag in {W + "ins", W + "del"}:
                    value = int(element.attrib[W + "id"])
                    self.assertGreater(value, 42)
                    new_ids.append(value)
            self.assertEqual(len(new_ids), len(set(new_ids)))
            self.assertNotIn(new_comment_ids[0], new_ids)

            content_types = ET.fromstring(entries["[Content_Types].xml"])
            overrides = [
                element for element in content_types
                if element.tag == f"{{{CT_NS}}}Override"
                and element.attrib.get("PartName") == "/word/comments.xml"
            ]
            self.assertEqual(len(overrides), 1)
            rels = ET.fromstring(entries["word/_rels/document.xml.rels"])
            comment_rels = [
                element for element in rels
                if element.attrib.get("Type") == REL_COMMENTS
            ]
            self.assertEqual(len(comment_rels), 1)

    def test_inserted_and_deleted_paragraphs_remain_valid_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            revised = root / "revised.md"
            output = root / "redlined.docx"
            make_docx(
                original,
                para("Keep this paragraph.") + para("Delete this paragraph.") + para("Last paragraph stays."),
            )
            revised.write_text(
                "Keep this paragraph.\n\nLast paragraph stays.\n\nNew paragraph at the end.\n",
                encoding="utf-8",
            )
            proc = run_cli(
                "--original",
                str(original),
                "--revised",
                str(revised),
                "--out",
                str(output),
                "--format",
                "json",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            summary = json.loads(proc.stdout)
            self.assertEqual(summary["paragraphs"]["inserted"], 1)
            self.assertEqual(summary["paragraphs"]["deleted"], 1)
            names, entries, xml_entries = all_xml_texts(output)
            for name, data in xml_entries.items():
                self.assertNotRegex(data, rb"\bns\d+:", f"auto namespace prefix in {name}")
                ET.fromstring(data)
            document_root = ET.fromstring(entries["word/document.xml"])
            deleted_paragraph = next(
                p for p in document_root.iter(W + "p")
                if any((t.text or "") == "Delete this paragraph." for t in p.iter(W + "delText"))
            )
            self.assertIsNotNone(deleted_paragraph.find(W + "pPr").find(W + "rPr").find(W + "del"))
            inserted_paragraph = next(
                p for p in document_root.iter(W + "p")
                if any((t.text or "") == "New paragraph at the end." for t in p.iter(W + "t"))
            )
            self.assertIsNotNone(inserted_paragraph.find(W + "pPr").find(W + "rPr").find(W + "ins"))
            self.assertIsNotNone(inserted_paragraph.find(W + "ins"))

    def test_invalid_inputs_return_clean_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "not-a-docx.txt"
            original.write_text("not a zip", encoding="utf-8")
            revised = root / "revised.md"
            revised.write_text("Some text.", encoding="utf-8")
            output = root / "out.docx"
            proc = run_cli("--original", str(original), "--revised", str(revised), "--out", str(output))
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout, "")
            self.assertIn("original input must be a .docx", proc.stderr)

            good = root / "good.docx"
            make_docx(good, para("Some text."))
            bad_ts = run_cli(
                "--original",
                str(good),
                "--revised",
                str(revised),
                "--out",
                str(output),
                "--timestamp",
                "not-a-timestamp",
            )
            self.assertEqual(bad_ts.returncode, 2)
            self.assertEqual(bad_ts.stdout, "")
            self.assertIn("timestamp", bad_ts.stderr)


class DocxRedlineSafetyRegressionTests(unittest.TestCase):
    def test_xml_illegal_control_characters_are_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.docx"
            revised = root / "revised.md"
            output = root / "out.docx"
            make_docx(original, para("Clean text."))
            revised.write_text("Bad\x0btext.\n", encoding="utf-8")
            proc = run_cli("--original", str(original), "--revised", str(revised), "--out", str(output))
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("XML-illegal character", proc.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(list(root.glob(".humanise-redline-*")), [])

    def test_unsafe_zip_entry_and_dtd_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.docx"
            make_docx(good, para("Some text."))
            revised = root / "revised.md"
            revised.write_text("Some text.\n", encoding="utf-8")
            traversal = root / "traversal.docx"
            with zipfile.ZipFile(good, "r") as source, zipfile.ZipFile(traversal, "w") as target:
                for info in source.infolist():
                    target.writestr(info, source.read(info.filename))
                target.writestr("../evil.txt", "bad")
            proc = run_cli("--original", str(traversal), "--revised", str(revised), "--out", str(root / "out1.docx"))
            self.assertEqual(proc.returncode, 2)
            self.assertIn("unsafe ZIP entry path", proc.stderr)
            doctype = root / "doctype.docx"
            with zipfile.ZipFile(good, "r") as source, zipfile.ZipFile(doctype, "w") as target:
                for info in source.infolist():
                    data = source.read(info.filename)
                    if info.filename == "word/document.xml":
                        data = data.replace(
                            b"<w:document",
                            b'<!DOCTYPE x [<!ENTITY e "a">]><w:document',
                            1,
                        )
                    target.writestr(info, data)
            proc2 = run_cli("--original", str(doctype), "--revised", str(revised), "--out", str(root / "out2.docx"))
            self.assertEqual(proc2.returncode, 2)
            self.assertIn("DOCTYPE or ENTITY", proc2.stderr)


if __name__ == "__main__":
    unittest.main()
