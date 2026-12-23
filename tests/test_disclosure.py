import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import DISCLOSURE_PATH, ROOT, load_module

disclosure = load_module("disclosure_test_module", DISCLOSURE_PATH)

TEMPLATES = ("elsevier", "cope", "icmje", "wiley", "ieee", "eu-ai-act-art50", "generic")
TEMPLATE_LABELS = {
    "elsevier": "Elsevier-style AI-use disclosure",
    "cope": "COPE-style AI-use disclosure",
    "icmje": "ICMJE-style AI-use disclosure",
    "wiley": "Wiley-style AI-use disclosure",
    "ieee": "IEEE-style AI-use disclosure",
    "eu-ai-act-art50": "EU AI Act Article 50(4) second-subparagraph editorial-review and provenance record",
    "generic": "AI-use disclosure",
}
UNSUPPORTED_CLAIMS = ("undetectable", "ai-free", "passes detectors", "detector", "watermark", "turnitin")


def run_cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-B", str(DISCLOSURE_PATH), *args],
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class DisclosureGeneratorTests(unittest.TestCase):
    def test_all_seven_templates_emit_structured_records_without_hype(self):
        for template in TEMPLATES:
            with self.subTest(template=template):
                proc = run_cli(
                    "--origin",
                    "ai-draft",
                    "--changes",
                    "edited the methods section and checked the supplied sources",
                    "--template",
                    template,
                    "--date",
                    "2026-12-22",
                    "--format",
                    "json",
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                record = json.loads(proc.stdout)
                self.assertEqual(record["template"], template)
                self.assertEqual(record["date"], "2026-12-22")
                self.assertEqual(record["tool"], "AI writing assistant")
                self.assertEqual(record["draft_origin"], "AI-generated draft")
                if template == "eu-ai-act-art50":
                    self.assertIn(TEMPLATE_LABELS[template], record["disclosure"])
                else:
                    self.assertIn(TEMPLATE_LABELS[template], record["disclosure"])
                self.assertFalse(record["human_reviewed"])
                self.assertFalse(record["responsibility_confirmed"])
                self.assertIn("[writer to confirm]", record["disclosure"])
                combined = (proc.stdout + record["disclosure"]).lower()
                for claim in UNSUPPORTED_CLAIMS:
                    self.assertNotIn(claim, combined)
                if template == "eu-ai-act-art50":
                    attestation = record["attestation"]
                    self.assertEqual(attestation["provision"], "Regulation (EU) 2024/1689, Article 50(4), second subparagraph")
                    self.assertEqual(
                        attestation["record_type"],
                        "self-attested editorial-review and provenance record; not legal advice; not a compliance certificate; not a public disclosure label",
                    )
                    self.assertIn("not legal advice", record["disclosure"])
                    self.assertIn("human editorial review confirmation", record["disclosure"])
                    self.assertIn("editorial responsibility confirmation", record["disclosure"])
                else:
                    self.assertNotIn("attestation", record)

    def test_unconfirmed_review_always_marks_writer_to_confirm(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_cli(
                "--origin",
                "writer-draft",
                "--changes",
                "tightened two paragraphs",
                "--date",
                "2026-12-22",
                "--format",
                "json",
                cwd=tmp,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            default = json.loads(proc.stdout)
            self.assertFalse(default["human_reviewed"])
            self.assertFalse(default["responsibility_confirmed"])
            self.assertEqual(default["human_editorial_review"], "[writer to confirm]")
            self.assertEqual(default["editorial_responsibility"], "[writer to confirm]")
            self.assertEqual(default["disclosure"].count("[writer to confirm]"), 2)

            partial = json.loads(
                run_cli(
                    "--origin",
                    "writer-draft",
                    "--changes",
                    "tightened two paragraphs",
                    "--date",
                    "2026-12-22",
                    "--human-reviewed",
                    "--format",
                    "json",
                    cwd=tmp,
                ).stdout
            )
            self.assertTrue(partial["human_reviewed"])
            self.assertFalse(partial["responsibility_confirmed"])
            self.assertIn("Self-attested by the writer: human editorial review confirmed.", partial["disclosure"])
            self.assertEqual(partial["disclosure"].count("[writer to confirm]"), 1)
            self.assertEqual(partial["editorial_responsibility"], "[writer to confirm]")

            confirmed = json.loads(
                run_cli(
                    "--origin",
                    "mixed",
                    "--changes",
                    "rewrote the introduction from notes and edited the conclusion",
                    "--date",
                    "2026-12-22",
                    "--human-reviewed",
                    "--responsibility-confirmed",
                    "--template",
                    "eu-ai-act-art50",
                    "--format",
                    "json",
                    cwd=tmp,
                ).stdout
            )
            self.assertTrue(confirmed["human_reviewed"])
            self.assertTrue(confirmed["responsibility_confirmed"])
            self.assertNotIn("[writer to confirm]", confirmed["disclosure"])
            self.assertIn("Self-attested by the writer: human editorial review confirmed.", confirmed["disclosure"])
            self.assertIn("Self-attested by the writer: editorial responsibility confirmed.", confirmed["disclosure"])
            self.assertEqual(confirmed["attestation"]["human_editorial_review"], "Self-attested by the writer: human editorial review confirmed. Not independently verified.")

            text_proc = run_cli(
                "--origin",
                "notes",
                "--changes",
                "drafted a first outline",
                "--template",
                "generic",
                cwd=tmp,
            )
            self.assertEqual(text_proc.returncode, 0, text_proc.stderr)
            self.assertIn("Template: generic", text_proc.stdout)
            self.assertIn("[writer to confirm]", text_proc.stdout)
            self.assertIn("Disclosure:", text_proc.stdout)

    def test_file_sha256_is_local_and_git_fallback_is_graceful(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret_text = "CONFIDENTIAL-DRAFT-CONTENT-DO-NOT-ECHO"
            source = root / "draft.md"
            source.write_text(secret_text, encoding="utf-8")
            expected = hashlib.sha256(source.read_bytes()).hexdigest()
            proc = run_cli(
                "--origin",
                "ai-draft",
                "--changes",
                "edited one paragraph",
                "--date",
                "2026-12-22",
                "--file",
                str(source),
                "--git-commit",
                "--model",
                "example-model-1",
                "--format",
                "json",
                cwd=root,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            record = json.loads(proc.stdout)
            self.assertEqual(record["file_sha256"], expected)
            self.assertEqual(record["model"], "example-model-1")
            self.assertIsNone(record["git_commit"])
            self.assertNotIn(secret_text, proc.stdout)
            self.assertNotIn(secret_text, proc.stderr)

            text_proc = run_cli(
                "--origin",
                "ai-draft",
                "--changes",
                "edited one paragraph",
                "--date",
                "2026-12-22",
                "--file",
                str(source),
                cwd=root,
            )
            self.assertEqual(text_proc.returncode, 0, text_proc.stderr)
            self.assertIn(expected, text_proc.stdout)
            self.assertNotIn(secret_text, text_proc.stdout)

            repo_proc = run_cli(
                "--origin",
                "notes",
                "--changes",
                "recorded the edit",
                "--date",
                "2026-12-22",
                "--git-commit",
                "--format",
                "json",
                cwd=ROOT,
            )
            self.assertEqual(repo_proc.returncode, 0, repo_proc.stderr)
            repo_record = json.loads(repo_proc.stdout)
            self.assertRegex(repo_record["git_commit"], r"^[0-9a-f]{40}$")

    def test_sources_repeatable_and_comma_separated_are_normalised(self):
        proc = run_cli(
            "--origin",
            "ai-draft",
            "--changes",
            "checked claims against two sources",
            "--date",
            "2026-12-22",
            "--sources",
            "Smith 2024, Jones 2021",
            "--sources",
            "Smith 2024",
            "--sources",
            "Left unverified: Appendix B",
            "--format",
            "json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        record = json.loads(proc.stdout)
        self.assertEqual(record["sources"], ["Smith 2024", "Jones 2021", "Left unverified: Appendix B"])

    def test_jsonl_and_markdown_appending_is_safe_and_repeatable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            jsonl = root / "logs" / "disclosures.jsonl"
            markdown = root / "logs" / "disclosures.md"
            jsonl.parent.mkdir(parents=True)
            jsonl.write_text('{"preexisting": true}', encoding="utf-8")
            markdown.write_text("Existing notes", encoding="utf-8")
            for index in range(2):
                proc = run_cli(
                    "--origin",
                    "ai-draft" if index == 0 else "mixed",
                    "--changes",
                    f"edited section {index + 1}",
                    "--date",
                    "2026-12-22",
                    "--append-jsonl",
                    str(jsonl),
                    "--append-md",
                    str(markdown),
                    "--format",
                    "json",
                    cwd=root,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = jsonl.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 3)
            self.assertEqual(json.loads(lines[0]), {"preexisting": True})
            self.assertEqual(json.loads(lines[1])["changes"], "edited section 1")
            self.assertEqual(json.loads(lines[2])["origin"], "mixed")
            md = markdown.read_text(encoding="utf-8")
            self.assertTrue(md.startswith("Existing notes\n"))
            self.assertEqual(md.count("## AI-use disclosure: 2026-12-22"), 2)
            self.assertIn("- Draft origin: AI-generated draft (ai-draft)", md)
            self.assertIn("- Human editorial review: [writer to confirm]", md)

    def test_unsupported_claims_and_invalid_dates_are_rejected(self):
        for phrase in ("made the text undetectable", "AI-free wording", "passes detectors", "removed detector evidence"):
            with self.subTest(phrase=phrase):
                proc = run_cli(
                    "--origin",
                    "ai-draft",
                    "--changes",
                    phrase,
                    "--date",
                    "2026-12-22",
                    "--format",
                    "json",
                )
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertIn("disclosure.py:", proc.stderr)
        for bad_date in ("22-12-2026", "2026-13-40", "today"):
            proc = run_cli(
                "--origin",
                "notes",
                "--changes",
                "edited a paragraph",
                "--date",
                bad_date,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout, "")

    def test_default_date_is_iso_and_no_em_dash(self):
        proc = run_cli("--origin", "notes", "--changes", "edited one line", "--format", "json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        record = json.loads(proc.stdout)
        self.assertRegex(record["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertNotIn("\u2014", proc.stdout)


class DisclosureSafetyRegressionTests(unittest.TestCase):
    def test_invisible_bypass_is_rejected_and_negated_claims_are_allowed(self):
        for changes in ("made the text un\u200bdetectable", "passes\ndetectors"):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    disclosure.format_disclosure("ai-draft", changes, date="2026-12-22")
        for changes in ("No detector was used", "The text is not AI-free", "No claim of being undetectable"):
            with self.subTest(changes=changes):
                record = disclosure.format_disclosure("ai-draft", changes, date="2026-12-22")
                self.assertEqual(record["changes"], changes)
        with self.assertRaises(ValueError):
            disclosure.format_disclosure("ai-draft", "not only is it undetectable", date="2026-12-22")


if __name__ == "__main__":
    unittest.main()
