import ast
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = ROOT / "skills" / "humanise" / "scripts" / "metadata_check.py"

_spec = importlib.util.spec_from_file_location("humanise_metadata_check", MODULE_PATH)
metadata_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(metadata_check)

CORE_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Secret Title</dc:title>
  <dc:subject>Subject</dc:subject>
  <dc:creator>Alice Author</dc:creator>
  <cp:keywords>one, two</cp:keywords>
  <dc:description>Desc</dc:description>
  <cp:lastModifiedBy>Bob Editor</cp:lastModifiedBy>
  <cp:revision>7</cp:revision>
  <cp:category>Cat</cp:category>
  <cp:contentStatus>Draft</cp:contentStatus>
  <dc:identifier>ID-1</dc:identifier>
  <dc:language>en-GB</dc:language>
  <dcterms:created xsi:type="dcterms:W3CDTF">2026-01-01T10:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2026-01-02T11:00:00Z</dcterms:modified>
  <cp:lastPrinted>2026-01-03T12:00:00Z</cp:lastPrinted>
  <cp:version>3</cp:version>
</cp:coreProperties>"""

APP_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Office Word</Application>
  <AppVersion>16.0000</AppVersion>
  <Company>Acme Ltd</Company>
  <Manager>Carol Manager</Manager>
  <Template>Normal.dotm</Template>
  <TotalTime>12</TotalTime>
  <Pages>3</Pages>
  <Words>120</Words>
  <Characters>600</Characters>
  <Lines>10</Lines>
  <Paragraphs>4</Paragraphs>
  <HeadingPairs><vt:vector size="2" baseType="variant"><vt:variant><vt:lpstr>Title</vt:lpstr></vt:variant><vt:variant><vt:i4>1</vt:i4></vt:variant></vt:vector></HeadingPairs>
  <TitlesOfParts><vt:vector size="1" baseType="lpstr"><vt:lpstr>Report.docx</vt:lpstr></vt:vector></TitlesOfParts>
</Properties>"""

CUSTOM_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Client"><vt:lpwstr>Secret Client</vt:lpwstr></property>
  <property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="3" name="Reviewed"><vt:bool>true</vt:bool></property>
</Properties>"""

SETTINGS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:rsidRoot w:val="00AA11BB"/>
  <w:rsid w:val="00AA11BB"/>
  <w:rsid w:val="00CC22DD"/>
  <w:documentProtection w:edit="readOnly" w:enforcement="1" w:hash="SECRETHASHVALUE" w:salt="SECRETSALT"/>
  <w:trackRevisions/>
  <w:attachedTemplate r:id="rId9"/>
  <w:mailMerge/>
  <w:docVars><w:docVar w:name="DraftVar" w:val="SecretVarValue"/></w:docVars>
  <w:removePersonalInformation/>
  <w:removeDateAndTime/>
</w:settings>"""

DOCUMENT_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" w:rsidR="00AA11BB" w:rsidRDefault="00AA11BB">
  <w:body>
    <w:p w:rsidR="00CC22DD">
      <w:r w:rsidRPr="00CC22DD"><w:t>Hello world</w:t></w:r>
      <w:ins w:id="1" w:author="Alice Author" w:date="2026-01-01T10:00:00Z"><w:r><w:t>Inserted secret text</w:t></w:r></w:ins>
      <w:del w:id="2" w:author="Bob Editor" w:date="2026-02-01T10:00:00Z"><w:r><w:delText>Deleted secret text</w:delText></w:r></w:del>
      <w:rPrChange w:id="3" w:author="Alice Author" w:date="2026-01-15T10:00:00Z"><w:rPr/></w:rPrChange>
    </w:p>
    <w:sectPr><w:headerReference r:id="rId4"/></w:sectPr>
  </w:body>
</w:document>"""

HEADER_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p><w:ins w:id="4" w:author="Carol Header" w:date="2026-04-01T00:00:00Z"><w:r><w:t>Header inserted text</w:t></w:r></w:ins></w:p>
</w:hdr>"""

COMMENTS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:comment w:id="0" w:author="Alice Author" w:date="2026-03-01T09:00:00Z" w:initials="AA"><w:p><w:r><w:t>Comment secret text</w:t></w:r></w:p></w:comment>
  <w:comment w:id="1" w:author="Bob Editor" w:date="2026-03-02T09:00:00Z" w:initials="BE"><w:p><w:r><w:t>Second comment</w:t></w:r></w:p></w:comment>
</w:comments>"""

COMMENTS_EXTENDED_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w15:commentsEx xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"/>"""

PEOPLE_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w15:people xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml">
  <w15:person w15:author="Alice Author"><w15:presenceInfo w15:providerId="None" w15:userId="alice@example.test"/></w15:person>
</w15:people>"""

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.ms-word.document.macroEnabled.main+xml"/>
  <Override PartName="/word/vbaProject.bin" ContentType="application/vnd.ms-office.vbaProject"/>
</Types>"""

ROOT_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>
</Relationships>"""

DOC_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/commentsExtended" Target="commentsExtended.xml"/>
  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>
  <Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/people" Target="people.xml"/>
  <Relationship Id="rId6" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.test/track?x=1" TargetMode="External"/>
  <Relationship Id="rId7" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/missing.png"/>
  <Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/attachedTemplate" Target="template.dotx"/>
</Relationships>"""


def write_docx(path, parts=None):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in (parts or {}).items():
            archive.writestr(name, data)


def rich_docx_parts():
    return {
        "[Content_Types].xml": CONTENT_TYPES_XML,
        "_rels/.rels": ROOT_RELS_XML,
        "docProps/core.xml": CORE_XML,
        "docProps/app.xml": APP_XML,
        "docProps/custom.xml": CUSTOM_XML,
        "docProps/thumbnail.jpeg": b"thumb",
        "word/document.xml": DOCUMENT_XML,
        "word/_rels/document.xml.rels": DOC_RELS_XML,
        "word/settings.xml": SETTINGS_XML,
        "word/comments.xml": COMMENTS_XML,
        "word/commentsExtended.xml": COMMENTS_EXTENDED_XML,
        "word/people.xml": PEOPLE_XML,
        "word/header1.xml": HEADER_XML,
        "word/template.dotx": b"template",
        "word/vbaProject.bin": b"macro",
        "word/activeX/activeX1.xml": "<activeX/>",
        "word/embeddings/oleObject1.bin": b"embed",
        "word/media/image1.png": b"png",
        "customXml/item1.xml": "<root/>",
        "_xmlsignatures/origin.sigs": b"sig",
    }


def minimal_docx_parts(core_xml=None, core_path="docProps/core.xml", include_rels=False):
    parts = {
        "word/document.xml": (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Clean text.</w:t></w:r></w:p></w:body></w:document>"
        )
    }
    if core_xml is not None:
        parts[core_path] = core_xml
    if include_rels:
        parts["_rels/.rels"] = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="'
            + core_path
            + '"/>'
            "</Relationships>"
        )
    return parts


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(MODULE_PATH), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class DocxInspectionTests(unittest.TestCase):
    def test_rich_docx_reports_metadata_revisions_and_features(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rich.docx"
            write_docx(path, rich_docx_parts())
            before = path.read_bytes()
            result = metadata_check.inspect_path(path)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(result["schema_version"], 1)
            self.assertEqual(result["kind"], "docx")
            self.assertTrue(result["read_only"])
            self.assertFalse(result["network"])
            self.assertEqual(result["bytes"], len(before))
            self.assertEqual(result["sha256"], hashlib.sha256(before).hexdigest())

            metadata = result["metadata"]
            core = metadata["core"]
            self.assertTrue(core["present"])
            self.assertEqual(core["fields"]["title"], "Secret Title")
            self.assertEqual(core["creator"], "Alice Author")
            self.assertEqual(core["fields"]["lastModifiedBy"], "Bob Editor")
            self.assertEqual(core["fields"]["revision"], "7")
            self.assertEqual(core["fields"]["created"], "2026-01-01T10:00:00Z")
            self.assertEqual(core["fields"]["version"], "3")
            self.assertEqual(
                core["fields_present"],
                [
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
                ],
            )

            app = metadata["app"]
            self.assertTrue(app["present"])
            self.assertEqual(app["Application"], "Microsoft Office Word")
            self.assertEqual(app["AppVersion"], "16.0000")
            self.assertEqual(app["Company"], "Acme Ltd")
            self.assertEqual(app["Manager"], "Carol Manager")
            self.assertEqual(app["Template"], "Normal.dotm")
            self.assertEqual(app["TotalTime"], "12")
            self.assertEqual(app["Pages"], "3")
            self.assertEqual(app["Words"], "120")
            self.assertEqual(app["Characters"], "600")
            self.assertEqual(app["Lines"], "10")
            self.assertEqual(app["Paragraphs"], "4")
            self.assertEqual(app["heading_pairs"], [{"label": "Title", "count": 1}])
            self.assertEqual(app["titles_of_parts"], ["Report.docx"])
            self.assertEqual(app["titles_count"], 1)

            custom = metadata["custom"]
            self.assertTrue(custom["present"])
            self.assertEqual(custom["count"], 2)
            self.assertEqual(
                custom["properties"][0],
                {"name": "Client", "pid": "2", "type": "lpwstr", "value": "Secret Client"},
            )
            self.assertEqual(custom["properties"][1]["type"], "bool")
            self.assertEqual(custom["properties"][1]["value"], "true")

            settings = metadata["settings"]
            self.assertTrue(settings["present"])
            self.assertEqual(settings["rsid_root"], "00AA11BB")
            self.assertEqual(settings["rsid_count"], 2)
            self.assertEqual(settings["rsid_unique_count"], 2)
            self.assertEqual(settings["document_protection"], {"present": True})
            self.assertTrue(settings["document_protection_present"])
            self.assertTrue(settings["track_revisions"])
            self.assertEqual(settings["attached_template"]["rel_id"], "rId9")
            self.assertEqual(settings["attached_template"]["target"], "word/template.dotx")
            self.assertTrue(settings["mail_merge"]["present"])
            self.assertEqual(settings["doc_vars"]["count"], 1)
            self.assertEqual(settings["doc_vars"]["items"][0], {"name": "DraftVar", "value": "SecretVarValue"})
            self.assertTrue(settings["remove_personal_information"])
            self.assertTrue(settings["remove_date_and_time"])

            revisions = metadata["revisions"]
            self.assertEqual(revisions["total"], 4)
            self.assertEqual(revisions["counts"]["w:ins"], 2)
            self.assertEqual(revisions["counts"]["w:del"], 1)
            self.assertEqual(revisions["counts"]["w:rPrChange"], 1)
            self.assertEqual(revisions["authors"], ["Alice Author", "Bob Editor", "Carol Header"])
            self.assertEqual(revisions["by_author"], {"Alice Author": 2, "Bob Editor": 1, "Carol Header": 1})
            self.assertEqual(revisions["earliest_date"], "2026-01-01T10:00:00Z")
            self.assertEqual(revisions["latest_date"], "2026-04-01T00:00:00Z")
            self.assertIn("word/header1.xml", revisions["by_part"])

            rsids = metadata["rsids"]
            self.assertEqual(rsids["document"], {"attributes": 4, "unique": 2})
            self.assertEqual(rsids["total_attributes"], 4)
            self.assertEqual(rsids["unique"], 2)
            self.assertEqual(rsids["settings_rsid_list_count"], 2)
            self.assertTrue(rsids["rsid_root_present"])

            comments = metadata["comments"]
            self.assertTrue(comments["present"])
            self.assertEqual(comments["count"], 2)
            self.assertEqual(comments["authors"], ["Alice Author", "Bob Editor"])
            self.assertEqual(comments["by_author"], {"Alice Author": 1, "Bob Editor": 1})
            self.assertEqual(comments["initials"], ["AA", "BE"])
            self.assertEqual(comments["dates"]["earliest"], "2026-03-01T09:00:00Z")
            self.assertEqual(comments["dates"]["latest"], "2026-03-02T09:00:00Z")
            self.assertTrue(comments["commentsExtended_present"])
            self.assertFalse(comments["commentsIds_present"])
            self.assertFalse(comments["commentsExtensible_present"])
            self.assertNotIn("items", comments)

            people = metadata["people"]
            self.assertTrue(people["present"])
            self.assertEqual(people["authors"], ["Alice Author"])
            self.assertTrue(people["user_id_present"])

            package = metadata["package"]
            self.assertEqual(package["external_relationship_count"], 1)
            self.assertEqual(
                package["external_relationships"][0]["target"], "https://example.test/track?x=1"
            )
            self.assertEqual(package["dangling_internal_relationship_count"], 1)
            self.assertEqual(
                package["dangling_internal_relationships"][0]["target"], "media/missing.png"
            )
            self.assertEqual(package["custom_xml_count"], 1)
            self.assertEqual(package["embedded_count"], 1)
            self.assertTrue(package["macros_present"])
            self.assertIn("word/vbaProject.bin", package["vba_parts"])
            self.assertIn("word/activeX/activeX1.xml", package["active_x_parts"])
            self.assertTrue(package["signatures_present"])
            self.assertTrue(package["thumbnail_present"])
            self.assertTrue(package["content_types"]["macro_enabled_content_type"])

            rules = {item["rule"] for item in result["findings"]}
            self.assertEqual(
                rules,
                {
                    "docx.tracked_changes",
                    "docx.comments",
                    "docx.custom_properties",
                    "docx.reviewer_identity",
                    "docx.external_links",
                    "docx.embedded_objects",
                    "docx.macros",
                    "docx.rsids",
                    "docx.dangling_relationships",
                    "export.provenance_loss",
                },
            )
            self.assertTrue(all(item["severity"] == "warn" for item in result["findings"]))

            risks = {item["target"]: item["likely_drops"] for item in result["export_risks"]}
            self.assertEqual(set(risks), {"markdown", "plain_text", "pdf"})
            for drops in risks.values():
                self.assertEqual(
                    drops,
                    ["document properties", "comments", "tracked changes", "RSID attributes"],
                )

            self.assertEqual(result["provenance"]["creator"], "Alice Author")
            self.assertEqual(result["provenance"]["company"], "Acme Ltd")
            self.assertIn("Alice Author", result["provenance"]["revision_authors"])

            serialised = json.dumps(result, ensure_ascii=False)
            self.assertNotIn("Comment secret text", serialised)
            self.assertNotIn("Inserted secret text", serialised)
            self.assertNotIn("Deleted secret text", serialised)
            self.assertNotIn("SECRETHASHVALUE", serialised)
            self.assertNotIn("SECRETSALT", serialised)

    def test_include_text_echoes_comment_and_tracked_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rich.docx"
            write_docx(path, rich_docx_parts())
            result = metadata_check.inspect_docx(path, include_text=True)
            comments = result["metadata"]["comments"]
            self.assertEqual(comments["items"][0]["text"], "Comment secret text")
            revisions = result["metadata"]["revisions"]
            texts = [item["text"] for item in revisions["tracked_text"]]
            self.assertIn("Inserted secret text", texts)
            self.assertIn("Deleted secret text", texts)
            self.assertIn("Header inserted text", texts)
            self.assertTrue(result["summary"]["text_included"])

    def test_redact_replaces_values_with_type_length_and_hash_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rich.docx"
            write_docx(path, rich_docx_parts())
            result = metadata_check.inspect_docx(path, redact=True, include_text=True)
            serialised = json.dumps(result, ensure_ascii=False)
            for secret in (
                "Secret Title",
                "Alice Author",
                "Bob Editor",
                "Carol Header",
                "Acme Ltd",
                "Carol Manager",
                "Secret Client",
                "SecretVarValue",
                "Comment secret text",
                "Inserted secret text",
                "Deleted secret text",
                "alice@example.test",
                "https://example.test/track?x=1",
            ):
                self.assertNotIn(secret, serialised)
            marker = result["metadata"]["core"]["creator"]
            self.assertRegex(marker, r"^\[redacted str len=\d+ sha256=[0-9a-f]{8}\]$")
            self.assertEqual(result["metadata"]["core"]["creator"], result["metadata"]["core"]["fields"]["creator"])
            self.assertEqual(result["provenance"]["creator"], marker)
            self.assertTrue(result["summary"]["redacted"])

    def test_resolves_nonstandard_core_path_and_falls_back_without_rels(self):
        core = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/">'
            "<dc:creator>Rel Author</dc:creator></cp:coreProperties>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rel.docx"
            write_docx(path, minimal_docx_parts(core_xml=core, core_path="docProps/core2.xml", include_rels=True))
            result = metadata_check.inspect_docx(path)
            self.assertEqual(result["metadata"]["core"]["path"], "docProps/core2.xml")
            self.assertEqual(result["metadata"]["core"]["creator"], "Rel Author")

            fallback = Path(tmp) / "fallback.docx"
            write_docx(fallback, minimal_docx_parts(core_xml=core, core_path="docProps/core.xml", include_rels=False))
            result = metadata_check.inspect_docx(fallback)
            self.assertEqual(result["metadata"]["core"]["path"], "docProps/core.xml")
            self.assertEqual(result["metadata"]["core"]["creator"], "Rel Author")

    def test_clean_docx_has_no_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.docx"
            write_docx(path, minimal_docx_parts())
            result = metadata_check.inspect_docx(path)
            self.assertEqual(result["findings"], [])
            self.assertEqual(result["metadata"]["revisions"]["total"], 0)
            self.assertEqual(result["export_risks"][0]["target"], "markdown")


class MarkdownInspectionTests(unittest.TestCase):
    def make_markdown(self, path):
        text = (
            "\ufeff---\n"
            "title: Draft Title\n"
            "author: Alice Author\n"
            "authors:\n"
            "  - Alice Author\n"
            "  - Bob Editor\n"
            "ai-use: &ai_helper \"assisted\"\n"
            "source: *ai_helper\n"
            "author: Duplicate Author\n"
            "...\n"
            "Body line\n"
            "<!-- secret comment text -->\n"
            "```html\n"
            "<!-- ignored comment -->\n"
            "```\n"
            "<!-- multi\n"
            "line comment -->\n"
        )
        path.write_bytes(text.encode("utf-8"))

    def test_frontmatter_comments_and_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.md"
            self.make_markdown(path)
            before = path.read_bytes()
            result = metadata_check.inspect_path(path)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(result["schema_version"], 1)
            self.assertEqual(result["kind"], "markdown")
            self.assertTrue(result["read_only"])
            self.assertFalse(result["network"])
            self.assertEqual(result["sha256"], hashlib.sha256(before).hexdigest())

            frontmatter = result["frontmatter"]
            self.assertTrue(frontmatter["present"])
            self.assertEqual(frontmatter["start_line"], 1)
            self.assertEqual(frontmatter["end_line"], 10)
            self.assertEqual(frontmatter["end_delimiter"], "...")
            self.assertEqual(frontmatter["body_start_line"], 11)
            self.assertFalse(frontmatter["unclosed"])
            self.assertEqual(frontmatter["values"]["title"], "Draft Title")
            self.assertEqual(frontmatter["values"]["author"], "Duplicate Author")
            self.assertEqual(frontmatter["duplicate_keys"], ["author"])
            self.assertEqual(frontmatter["keys"], ["title", "author", "authors", "ai-use", "source"])
            self.assertEqual(frontmatter["list_keys"], ["authors"])
            self.assertTrue(any(item["list_item"] for item in frontmatter["nested"]))
            self.assertEqual(len(frontmatter["anchors"]), 2)
            self.assertEqual(frontmatter["anchors"][0]["token"], "&ai_helper")
            self.assertIn("&ai_helper", frontmatter["anchors"][0]["raw"])
            self.assertEqual(frontmatter["anchors"][1]["token"], "*ai_helper")
            self.assertEqual(
                frontmatter["provenance_keys"],
                ["author", "authors", "ai-use", "source"],
            )

            comments = result["html_comments"]
            self.assertEqual(comments["count"], 2)
            self.assertEqual(comments["unclosed_count"], 0)
            self.assertEqual(len(comments["items"]), 2)
            self.assertEqual(comments["items"][0]["line"], 12)
            self.assertEqual(comments["items"][1]["line"], 16)
            self.assertNotIn("text", comments["items"][0])

            rules = {item["rule"] for item in result["findings"]}
            self.assertEqual(
                rules,
                {
                    "markdown.frontmatter",
                    "markdown.duplicate_keys",
                    "markdown.anchors",
                    "markdown.provenance_keys",
                    "markdown.html_comments",
                    "export.provenance_loss",
                },
            )
            risks = {item["target"]: item["likely_drops"] for item in result["export_risks"]}
            self.assertEqual(set(risks), {"pdf", "html", "plain_text"})
            for drops in risks.values():
                self.assertEqual(drops, ["frontmatter", "HTML comments"])

            serialised = json.dumps(result, ensure_ascii=False)
            self.assertNotIn("secret comment text", serialised)
            self.assertNotIn("ignored comment", serialised)

    def test_include_text_and_redact(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.md"
            self.make_markdown(path)
            included = metadata_check.inspect_markdown(path, include_text=True)
            self.assertEqual(included["html_comments"]["items"][0]["text"], "secret comment text")
            self.assertEqual(included["html_comments"]["items"][1]["text"], "multi\\nline comment")

            redacted = metadata_check.inspect_markdown(path, redact=True, include_text=True)
            serialised = json.dumps(redacted, ensure_ascii=False)
            for secret in (
                "Draft Title",
                "Alice Author",
                "Bob Editor",
                "Duplicate Author",
                "assisted",
                "secret comment text",
                "multi\\nline comment",
            ):
                self.assertNotIn(secret, serialised)
            marker = redacted["frontmatter"]["values"]["title"]
            self.assertRegex(marker, r"^\[redacted str len=\d+ sha256=[0-9a-f]{8}\]$")
            self.assertEqual(redacted["frontmatter"]["values"]["title"], marker)
            self.assertRegex(
                redacted["frontmatter"]["values"]["author"],
                r"^\[redacted str len=\d+ sha256=[0-9a-f]{8}\]$",
            )
            self.assertEqual(redacted["frontmatter"]["duplicate_keys"], ["author"])
            self.assertEqual(
                redacted["frontmatter"]["provenance_keys"],
                ["author", "authors", "ai-use", "source"],
            )

    def test_unclosed_frontmatter_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "open.md"
            path.write_text("---\ntitle: Draft\nBody\n", encoding="utf-8")
            result = metadata_check.inspect_markdown(path)
            self.assertFalse(result["frontmatter"]["present"])
            self.assertTrue(result["frontmatter"]["unclosed"])
            rules = {item["rule"] for item in result["findings"]}
            self.assertIn("markdown.frontmatter_unclosed", rules)

    def test_control_and_bidi_characters_are_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bidi.md"
            path.write_text("---\ntitle: Bad\u0007Title\u202eSpoof\n---\nBody\n", encoding="utf-8")
            result = metadata_check.inspect_markdown(path)
            value = result["frontmatter"]["values"]["title"]
            self.assertIn("\\u0007", value)
            self.assertIn("\\u202e", value)
            serialised = json.dumps(result, ensure_ascii=False)
            self.assertNotIn("\u202e", serialised)
            self.assertNotIn("\u0007", serialised)

    def test_invalid_utf8_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.md"
            path.write_bytes(b"---\ntitle: \xff\xfe\n---\n")
            with self.assertRaises(ValueError):
                metadata_check.inspect_markdown(path)

    def test_plain_markdown_has_no_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plain.md"
            path.write_text("Just plain prose.\n", encoding="utf-8")
            result = metadata_check.inspect_markdown(path)
            self.assertEqual(result["frontmatter"]["present"], False)
            self.assertEqual(result["html_comments"]["count"], 0)
            self.assertEqual(result["findings"], [])


class SafetyTests(unittest.TestCase):
    def test_cfb_magic_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "encrypted.docx"
            path.write_bytes(bytes.fromhex("D0CF11E0A1B11AE1") + b"rest")
            with self.assertRaisesRegex(ValueError, "encrypted or legacy"):
                metadata_check.inspect_docx(path)

    def test_traversal_entry_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "traversal.docx"
            parts = minimal_docx_parts()
            parts["../evil.txt"] = "bad"
            write_docx(path, parts)
            with self.assertRaisesRegex(ValueError, "unsafe ZIP entry path"):
                metadata_check.inspect_docx(path)

    def test_duplicate_entry_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "duplicate.docx"
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("word/document.xml", "<a/>")
                    archive.writestr("word/document.xml", "<a/>")
            with self.assertRaisesRegex(ValueError, "duplicate ZIP entry"):
                metadata_check.inspect_docx(path)

    def test_doctype_and_entity_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            doctype = Path(tmp) / "doctype.docx"
            parts = minimal_docx_parts()
            parts["word/document.xml"] = (
                '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY x "y">]>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body/></w:document>'
            )
            write_docx(doctype, parts)
            with self.assertRaisesRegex(ValueError, "DOCTYPE or ENTITY"):
                metadata_check.inspect_docx(doctype)

            entity = Path(tmp) / "entity.docx"
            parts = minimal_docx_parts(
                core_xml=(
                    '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///x">]>'
                    '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"/>'
                )
            )
            write_docx(entity, parts)
            with self.assertRaisesRegex(ValueError, "DOCTYPE or ENTITY"):
                metadata_check.inspect_docx(entity)

    def test_entry_count_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "many.docx"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                for index in range(2001):
                    archive.writestr(f"x{index}.txt", b"")
            with self.assertRaisesRegex(ValueError, "too many ZIP entries"):
                metadata_check.inspect_docx(path)

    def test_single_part_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "large.docx"
            parts = minimal_docx_parts()
            parts["big.bin"] = b"\0" * (8 * 1024 * 1024 + 1)
            write_docx(path, parts)
            with self.assertRaisesRegex(ValueError, "single-part limit"):
                metadata_check.inspect_docx(path)

    def test_total_uncompressed_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "total.docx"
            parts = minimal_docx_parts()
            for index in range(9):
                parts[f"part{index}.bin"] = b"\0" * (8 * 1024 * 1024)
            write_docx(path, parts)
            with self.assertRaisesRegex(ValueError, "total uncompressed limit"):
                metadata_check.inspect_docx(path)

    def test_unsupported_extension_and_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.txt"
            path.write_text("hello", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported file type"):
                metadata_check.inspect_path(path)
            with self.assertRaisesRegex(ValueError, "file not found"):
                metadata_check.inspect_path(Path(tmp) / "missing.md")

    def test_module_has_no_network_imports_or_write_calls(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        forbidden_roots = {
            "socket",
            "urllib",
            "http",
            "requests",
            "subprocess",
            "ftplib",
            "smtplib",
            "telnetlib",
            "xmlrpc",
            "asyncio",
            "multiprocessing",
        }
        imported = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.append(alias.name.split(".", 1)[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.append(node.module.split(".", 1)[0])
        self.assertEqual(forbidden_roots.intersection(imported), set())
        forbidden_calls = {
            "write",
            "writestr",
            "write_text",
            "write_bytes",
            "extract",
            "extractall",
            "mkdir",
            "unlink",
            "rmtree",
            "remove",
            "rename",
        }
        called = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                called.append(node.func.attr)
        self.assertEqual(forbidden_calls.intersection(called), set())
        self.assertNotIn("\u2014", source)


class CliTests(unittest.TestCase):
    def test_cli_json_text_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rich.docx"
            write_docx(path, rich_docx_parts())
            before = path.read_bytes()

            proc = run_cli(str(path), "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["kind"], "docx")
            self.assertEqual(data["schema_version"], 1)
            self.assertEqual(data["source"], str(path))
            self.assertEqual(path.read_bytes(), before)

            proc_fail = run_cli(str(path), "--json", "--fail-on-findings")
            self.assertEqual(proc_fail.returncode, 1, proc_fail.stderr)

            proc_text = run_cli(str(path))
            self.assertEqual(proc_text.returncode, 0, proc_text.stderr)
            self.assertIn("not proof of authorship or AI use", proc_text.stdout)
            self.assertIn("private information", proc_text.stdout)
            self.assertNotIn("Comment secret text", proc_text.stdout)
            self.assertNotIn("Inserted secret text", proc_text.stdout)

            proc_include = run_cli(str(path), "--include-text")
            self.assertEqual(proc_include.returncode, 0, proc_include.stderr)
            self.assertIn("Comment secret text", proc_include.stdout)

            proc_redact = run_cli(str(path), "--json", "--redact", "--include-text")
            self.assertEqual(proc_redact.returncode, 0, proc_redact.stderr)
            redacted_data = json.loads(proc_redact.stdout)
            self.assertNotIn("Secret Title", json.dumps(redacted_data))
            self.assertIn("[redacted", json.dumps(redacted_data))

    def test_cli_markdown_exit_codes_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.md"
            path.write_text("---\nauthor: Alice\n---\nBody\n", encoding="utf-8")
            proc = run_cli(str(path), "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["kind"], "markdown")
            self.assertEqual(data["frontmatter"]["values"]["author"], "Alice")

            proc_fail = run_cli(str(path), "--fail-on-findings")
            self.assertEqual(proc_fail.returncode, 1, proc_fail.stderr)

            plain = Path(tmp) / "plain.md"
            plain.write_text("Plain prose.\n", encoding="utf-8")
            self.assertEqual(run_cli(str(plain), "--fail-on-findings").returncode, 0)

            bad = Path(tmp) / "bad.md"
            bad.write_bytes(b"\xff\xfe")
            proc_bad = run_cli(str(bad))
            self.assertEqual(proc_bad.returncode, 2)
            self.assertIn("metadata_check.py:", proc_bad.stderr)

            encrypted = Path(tmp) / "encrypted.docx"
            encrypted.write_bytes(bytes.fromhex("D0CF11E0A1B11AE1") + b"rest")
            proc_enc = run_cli(str(encrypted))
            self.assertEqual(proc_enc.returncode, 2)
            self.assertIn("encrypted or legacy", proc_enc.stderr)

            self.assertEqual(run_cli(str(Path(tmp) / "missing.md")).returncode, 2)


class MetadataSafetyRegressionTests(unittest.TestCase):
    def test_inline_code_comment_marker_is_not_an_html_comment(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.md"
            path.write_text("Use `<!-- not a comment -->` in the example.\n", encoding="utf-8")
            result = metadata_check.inspect_markdown(path)
            self.assertEqual(result["html_comments"]["count"], 0)

    def test_utf16_xml_dtd_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "utf16.docx"
            parts = minimal_docx_parts()
            parts["word/document.xml"] = (
                '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE x [<!ENTITY e "a">]>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body/></w:document>'
            ).encode("utf-16")
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                for name, value in parts.items():
                    archive.writestr(name, value)
            with self.assertRaisesRegex(ValueError, "DOCTYPE or ENTITY"):
                metadata_check.inspect_docx(path)


if __name__ == "__main__":
    unittest.main()
