import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import INTEGRITY_CHECK_PATH, integrity_check


def run_audit(*args):
    return subprocess.run(
        [sys.executable, str(INTEGRITY_CHECK_PATH), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class FakeResponse:
    def __init__(self, payload):
        self._data = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return self._data


class PatchwritingTests(unittest.TestCase):
    def test_copied_six_word_run_outside_quotes_is_flagged(self):
        source = "The market opened early and traders gathered beside the river before sunrise."
        draft = "Our report notes that the market opened early and traders gathered beside the river before sunrise."
        findings = integrity_check.check_patchwriting(draft, {"source.md": source})
        self.assertTrue(findings)
        copied = [item for item in findings if item["kind"] == "copied_run"]
        self.assertTrue(copied)
        self.assertGreaterEqual(copied[0]["words"], 6)
        self.assertEqual(copied[0]["source"], "source.md")
        self.assertIn("line", copied[0])
        self.assertIn("snippet", copied[0])

    def test_quotes_and_blockquotes_are_excluded(self):
        source = "The market opened early and traders gathered beside the river before sunrise."
        draft = (
            'They wrote "the market opened early and traders gathered beside the river before sunrise" in the appendix.\n\n'
            "> the market opened early and traders gathered beside the river before sunrise\n"
        )
        findings = integrity_check.check_patchwriting(draft, {"source.md": source})
        self.assertEqual(findings, [])

    def test_distinctive_three_nonstopword_ngram_is_flagged(self):
        source = "Quantum lattice entanglement stabilises optical cavities in the experiment."
        draft = "Earlier work on quantum lattice entanglement appears in the appendix."
        findings = integrity_check.check_patchwriting(draft, {"paper.md": source})
        self.assertTrue(findings)
        distinctive = [item for item in findings if item["kind"] == "distinctive_ngram"]
        self.assertTrue(distinctive)
        self.assertEqual(distinctive[0]["text"].lower(), "quantum lattice entanglement")

    def test_no_finding_below_distinctive_threshold(self):
        findings = integrity_check.check_patchwriting("The report is here today.", {"s": "The report is here."})
        self.assertEqual(findings, [])

    def test_level_three_legal_preserved_clause_is_not_patchwriting(self):
        source = (
            "Clause 7.2: where an invoice remains unpaid for more than 30 days after the due date, "
            "the Supplier may suspend deliveries after written notice."
        )
        draft = (
            "Clause 7.2: Where an invoice remains unpaid for more than 30 days after the due date, "
            "the Supplier may suspend deliveries after written notice."
        )
        self.assertTrue(integrity_check.check_patchwriting(draft, {"source.md": source}))
        self.assertEqual(
            integrity_check.check_patchwriting(draft, {"source.md": source}, level=3, domain="legal"),
            [],
        )

    def test_level_three_legal_still_flags_prose_patchwriting(self):
        source = (
            "The policy explains the background to the scheme in considerable detail and the Supplier shall comply with it."
        )
        draft = (
            "The policy explains the background to the scheme in considerable detail. "
            "The Supplier shall comply with it."
        )
        findings = integrity_check.check_patchwriting(
            draft, {"source.md": source}, level=3, domain="legal"
        )
        self.assertTrue(any(item["kind"] == "copied_run" for item in findings), findings)

    def test_level_three_finance_metric_span_and_headers_are_not_patchwriting(self):
        source = "Revenue: INR 452 crore (Q1 FY2026) versus INR 426 crore (Q1 FY2025), up 6%."
        draft = "Kestrel Logistics reported revenue of INR 452 crore for the quarter ended 30 June 2025, up 6% from INR 426 crore."
        self.assertEqual(
            integrity_check.check_patchwriting(draft, {"release.md": source}, level=3, domain="finance"),
            [],
        )
        self.assertEqual(
            integrity_check.check_patchwriting("Revenue INR crore", {"header": "Revenue INR crore"}),
            [],
        )

    def test_academic_patchwriting_stays_strict(self):
        source = "Quantum lattice entanglement stabilises optical cavities in the experiment."
        draft = "Earlier work on quantum lattice entanglement appears in the appendix."
        findings = integrity_check.check_patchwriting(
            draft, {"paper.md": source}, level=2, domain="academic"
        )
        self.assertTrue(findings)
        self.assertTrue(any(item["kind"] == "distinctive_ngram" for item in findings))


class CitationAuditTests(unittest.TestCase):
    def test_apa_bidirectional_audit(self):
        text = (
            "The first study found this (Smith, 2024). A second study disagreed "
            "(Jones & Patel, 2023, p. 12). A third used another method (Ng et al., 2025).\n\n"
            "## References\n\n"
            "Smith, J. (2024). A study title. Journal of Tests, 1(2), 10-20.\n"
            "Brown, A. (2020). An uncited title. Journal of Tests, 2(1), 1-9.\n"
        )
        result = integrity_check.audit_citations(text)
        self.assertTrue(result["references_heading"]["literal_references"])
        missing_raw = [item["citation"]["raw"] for item in result["missing_references"]]
        self.assertTrue(any("Jones" in raw for raw in missing_raw), missing_raw)
        self.assertTrue(any("Ng" in raw for raw in missing_raw), missing_raw)
        uncited = [item["reference"] for item in result["uncited_references"]]
        self.assertTrue(any("Brown" in ref for ref in uncited), uncited)
        self.assertFalse(any("Smith" in ref for ref in uncited), uncited)

    def test_ieee_numbered_audit(self):
        text = (
            "As shown in [1] and [3], the method works.\n\n"
            "## References\n\n"
            "[1] A. Smith, Method one, 2020.\n"
            "[2] B. Jones, Method two, 2021.\n"
        )
        result = integrity_check.audit_citations(text)
        missing = [item["citation"]["number"] for item in result["missing_references"]]
        self.assertEqual(missing, [3])
        uncited = [item["reference"] for item in result["uncited_references"]]
        self.assertEqual(len(uncited), 1)
        self.assertIn("[2]", uncited[0])

    def test_narrative_apa_citation_supported(self):
        text = "Smith (2024) reported the result.\n\nReferences\nSmith, J. (2024). Title."
        result = integrity_check.audit_citations(text)
        self.assertTrue(result["in_text"])
        self.assertEqual(result["missing_references"], [])
        self.assertEqual(result["uncited_references"], [])


class FormattingAndPlaceholderTests(unittest.TestCase):
    def test_all_placeholder_types_are_flagged(self):
        text = (
            "Alpha [CITATION NEEDED: source] beta [UNVERIFIED: check] gamma "
            "[LEGAL REVIEW NEEDED: clause] delta [FINANCE REVIEW NEEDED: figure] epsilon "
            "[NAME TO CONFIRM: spelling]."
        )
        found = integrity_check.find_placeholders(text)
        labels = [item["label"] for item in found]
        self.assertEqual(
            labels,
            [
                "CITATION NEEDED",
                "UNVERIFIED",
                "LEGAL REVIEW NEEDED",
                "FINANCE REVIEW NEEDED",
                "NAME TO CONFIRM",
            ],
        )
        self.assertTrue(all(item["line"] == 1 and item["snippet"] for item in found))

    def test_formatting_mechanics(self):
        long_quote = '"' + " ".join(["word"] * 44) + '"'
        text = (
            "## Bibliography\n\n"
            "The draft used “curly quotes” and an inline long quote: " + long_quote + ".\n\n"
            "> \"" + " ".join(["block"] * 44) + "\"\n"
        )
        findings = integrity_check.audit_formatting(text)
        checks = [item["check"] for item in findings]
        self.assertIn("references_heading", checks)
        self.assertIn("straight_double_quotes", checks)
        block_quote_findings = [item for item in findings if item["check"] == "long_quote_blockquote"]
        self.assertEqual(len(block_quote_findings), 1, block_quote_findings)
        self.assertGreaterEqual(block_quote_findings[0]["words"], 40)

    def test_literal_references_heading_passes(self):
        findings = integrity_check.audit_formatting("## References\n\nSmith, J. (2024). Title.")
        self.assertNotIn("references_heading", [item["check"] for item in findings])


class DoiVerificationTests(unittest.TestCase):
    def test_verify_dois_disabled_by_default_sends_nothing(self):
        called = []

        def opener(*args, **kwargs):
            called.append((args, kwargs))
            raise AssertionError("network should not be called")

        result = integrity_check.audit_integrity(
            "Smith (2024) reports a finding (Smith, 2024). DOI: 10.1234/example.1\n\nReferences\nSmith, J. (2024). Title. https://doi.org/10.1234/example.1",
            opener=opener,
        )
        self.assertEqual(result["doi_checks"], [])
        self.assertEqual(called, [])

    def test_verify_doi_sends_only_doi_and_matches_author_year(self):
        requests = []

        def opener(request, timeout=10):
            requests.append((request, timeout))
            return FakeResponse(
                {
                    "message": {
                        "author": [{"family": "Smith", "given": "Jane"}],
                        "issued": {"date-parts": [[2024, 5, 1]]},
                    }
                }
            )

        check = integrity_check.verify_doi("10.1234/example.1", "Smith", "2024", opener=opener)
        self.assertTrue(check["exists"])
        self.assertTrue(check["matched_author"])
        self.assertTrue(check["matched_year"])
        self.assertEqual(len(requests), 1)
        request, timeout = requests[0]
        self.assertIn("api.crossref.org/works/10.1234/example.1", request.full_url)
        self.assertIsNone(request.data)
        self.assertEqual(timeout, 10.0)
        self.assertNotIn("draft prose", request.full_url)

    def test_verify_doi_reports_mismatch(self):
        def opener(request, timeout=10):
            return FakeResponse(
                {
                    "message": {
                        "author": [{"family": "Jones"}],
                        "issued": {"date-parts": [[2022]]},
                    }
                }
            )

        check = integrity_check.verify_doi("10.1234/example.1", "Smith", "2024", opener=opener)
        self.assertTrue(check["exists"])
        self.assertFalse(check["matched_author"])
        self.assertFalse(check["matched_year"])

    def test_verify_doi_in_audit_integrity(self):
        draft = (
            "Smith (2024) reports a finding (Smith, 2024). DOI: 10.1234/example.1\n\n"
            "## References\n\n"
            "Smith, J. (2024). Title. https://doi.org/10.1234/example.1\n"
        )

        def opener(request, timeout=10):
            return FakeResponse(
                {
                    "message": {
                        "author": [{"family": "Smith"}],
                        "issued": {"date-parts": [[2024]]},
                    }
                }
            )

        result = integrity_check.audit_integrity(draft, verify_dois=True, opener=opener)
        self.assertEqual(len(result["doi_checks"]), 1)
        self.assertTrue(result["doi_checks"][0]["matched_author"])
        self.assertTrue(result["doi_checks"][0]["matched_year"])


class IntegrityCliTests(unittest.TestCase):
    def test_cli_json_text_sarif_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "draft.md"
            source = root / "source.md"
            draft.write_text(
                "Our note says the market opened early and traders gathered beside the river before sunrise "
                "(Jones, 2024). [CITATION NEEDED: source]\n\n## References\n\nSmith, J. (2024). Title.\n",
                encoding="utf-8",
            )
            source.write_text("The market opened early and traders gathered beside the river before sunrise.", encoding="utf-8")
            proc = run_audit("--draft", str(draft), "--source", str(source), "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertTrue(data["patchwriting"])
            self.assertTrue(data["citation_audit"]["missing_references"])
            self.assertTrue(data["placeholders"])
            proc_fail = run_audit("--draft", str(draft), "--source", str(source), "--json", "--fail-on-findings")
            self.assertEqual(proc_fail.returncode, 1, proc_fail.stderr)
            proc_text = run_audit("--draft", str(draft), "--source", str(source))
            self.assertEqual(proc_text.returncode, 0, proc_text.stderr)
            self.assertIn("Patchwriting (Category G)", proc_text.stdout)
            self.assertIn("Placeholders:", proc_text.stdout)
            proc_sarif = run_audit("--draft", str(draft), "--source", str(source), "--format", "sarif")
            self.assertEqual(proc_sarif.returncode, 0, proc_sarif.stderr)
            sarif = json.loads(proc_sarif.stdout)
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertTrue(sarif["runs"][0]["results"])

    def test_cli_level_domain_scopes_patchwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "draft.md"
            source = root / "source.md"
            source.write_text(
                "Clause 7.2: where an invoice remains unpaid for more than 30 days after the due date, "
                "the Supplier may suspend deliveries after written notice.",
                encoding="utf-8",
            )
            draft.write_text(
                "Clause 7.2: Where an invoice remains unpaid for more than 30 days after the due date, "
                "the Supplier may suspend deliveries after written notice.",
                encoding="utf-8",
            )
            default = run_audit("--draft", str(draft), "--source", str(source), "--json")
            self.assertEqual(default.returncode, 0, default.stderr)
            self.assertTrue(json.loads(default.stdout)["patchwriting"])
            scoped = run_audit(
                "--draft", str(draft), "--source", str(source), "--json", "--level", "3", "--domain", "legal"
            )
            self.assertEqual(scoped.returncode, 0, scoped.stderr)
            data = json.loads(scoped.stdout)
            self.assertEqual(data["patchwriting"], [])
            self.assertEqual(data["level"], 3)
            self.assertEqual(data["domain"], "legal")

    def test_cli_missing_files(self):
        self.assertEqual(run_audit("--draft", "missing_draft_123.md").returncode, 2)
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.md"
            draft.write_text("Hello.", encoding="utf-8")
            self.assertEqual(run_audit("--draft", str(draft), "--source", "missing_source_123.md").returncode, 2)


if __name__ == "__main__":
    unittest.main()
