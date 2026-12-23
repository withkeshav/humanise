import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import MEANING_DIFF_PATH, meaning_diff


def run_diff(*args):
    return subprocess.run(
        [sys.executable, str(MEANING_DIFF_PATH), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class MeaningDiffLevels(unittest.TestCase):
    def test_level_zero_locks_quotes_and_literals(self):
        before = (
            'She said "Exact wording" at https://example.com/a, ran --dry-run, '
            "reviewed Section 4.2, saved docs/report.md, and cited 10.1234/abc.def."
        )
        after = (
            'She said "Changed wording" at https://example.com/b, ran --verbose, '
            "reviewed Section 4.3, saved docs/notes.md, and cited 10.1234/xyz.123."
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before_path = root / "before.md"
            after_path = root / "after.md"
            before_path.write_text(before, encoding="utf-8")
            after_path.write_text(after, encoding="utf-8")
            proc = run_diff("--before", str(before_path), "--after", str(after_path), "--level", "0", "--domain", "general", "--format", "json")
            self.assertEqual(proc.returncode, 1, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["level"], 0)
            self.assertEqual(data["domain"], "general")
            self.assertFalse(data["passed"])
            added = {(item["category"], item["text"]) for item in data["added"]}
            removed = {(item["category"], item["text"]) for item in data["removed"]}
            self.assertIn(("quote", "Changed wording"), added)
            self.assertIn(("quote", "Exact wording"), removed)
            self.assertIn(("url", "https://example.com/b"), added)
            self.assertIn(("cli_flag", "--verbose"), added)
            self.assertIn(("cross_reference", "Section 4.3"), added)
            self.assertIn(("file_path", "docs/notes.md"), added)
            self.assertIn(("doi", "10.1234/xyz.123"), added)
            self.assertIn(("file_path", "docs/report.md"), removed)
            self.assertIn(("doi", "10.1234/abc.def"), removed)

    def test_level_zero_ignores_number_changes_until_level_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before_path = root / "before.md"
            after_path = root / "after.md"
            before_path.write_text("There were 120 samples in the survey.", encoding="utf-8")
            after_path.write_text("There were 150 samples in the survey.", encoding="utf-8")
            low = run_diff("--before", str(before_path), "--after", str(after_path), "--level", "0", "--format", "json")
            self.assertEqual(low.returncode, 0, low.stderr)
            self.assertTrue(json.loads(low.stdout)["passed"])
            high = run_diff("--before", str(before_path), "--after", str(after_path), "--level", "2", "--format", "json")
            self.assertEqual(high.returncode, 1, high.stderr)
            data = json.loads(high.stdout)
            added = {(item["category"], item["text"]) for item in data["added"]}
            removed = {(item["category"], item["text"]) for item in data["removed"]}
            self.assertIn(("number", "150"), added)
            self.assertIn(("number", "120"), removed)
            number_hit = next(item for item in data["added"] if item["category"] == "number")
            self.assertEqual(number_hit["line"], 1)
            self.assertIn("150 samples", number_hit["snippet"])

    def test_level_two_statistics_and_reporting_periods(self):
        before = "In Q1 2025, n = 120, p < 0.05, 90% CI [0.10, 0.20], d = 0.42, and 3.14 mg per dose."
        after = "In Q2 2025, n = 150, p < 0.01, 95% CI [0.12, 0.25], d = 0.55, and 3.1 mg per dose."
        result = meaning_diff.compare_meaning(before, after, level=2, domain="academic")
        self.assertFalse(result["passed"])
        added_categories = {item["category"] for item in result["added"]}
        removed_categories = {item["category"] for item in result["removed"]}
        self.assertIn("statistic", added_categories)
        self.assertIn("statistic", removed_categories)
        self.assertIn("reporting_period", added_categories)
        self.assertIn("number", added_categories)
        added_text = {item["text"] for item in result["added"] if item["category"] == "statistic"}
        removed_text = {item["text"] for item in result["removed"] if item["category"] == "statistic"}
        self.assertTrue(any("n = 150" in text for text in added_text), added_text)
        self.assertTrue(any("p < 0.01" in text for text in added_text), added_text)
        self.assertTrue(any("95% CI" in text for text in added_text), added_text)
        self.assertTrue(any("d = 0.55" in text for text in added_text), added_text)
        self.assertTrue(any("n = 120" in text for text in removed_text), removed_text)

    def test_level_two_flags_swapped_statistics_context(self):
        before = "n = 20 among teachers and n = 40 among students."
        after = "n = 40 among teachers and n = 20 among students."
        result = meaning_diff.compare_meaning(before, after, level=2, domain="technical")
        self.assertFalse(result["passed"])
        self.assertTrue(result["context_changes"], result)
        categories = {item["category"] for item in result["context_changes"]}
        self.assertTrue(categories & {"number", "statistic"}, categories)

    def test_level_three_legal_and_defined_terms(self):
        before = (
            'The Agreement shall not be amended unless the parties agree. '
            '"Confidential Information" is protected under Clause 7(b).'
        )
        after = (
            'The Agreement may not be amended if the parties agree. '
            '"Confidential Data" is protected under Clause 7(b).'
        )
        level_two = meaning_diff.compare_meaning(before, after, level=2, domain="legal")
        self.assertFalse(level_two["passed"])
        level_two_categories = {item["category"] for item in level_two["added"] + level_two["removed"]}
        self.assertNotIn("legal_term", level_two_categories)
        self.assertNotIn("defined_term", level_two_categories)
        result = meaning_diff.compare_meaning(before, after, level=3, domain="legal")
        self.assertFalse(result["passed"])
        added_categories = {item["category"] for item in result["added"]}
        removed_categories = {item["category"] for item in result["removed"]}
        self.assertIn("legal_term", added_categories)
        self.assertIn("legal_term", removed_categories)
        self.assertIn("defined_term", added_categories)
        self.assertIn("defined_term", removed_categories)
        self.assertTrue(any(item["text"] == "Confidential Data" for item in result["added"] if item["category"] == "defined_term"))
        self.assertTrue(any(item["text"] == "Confidential Information" for item in result["removed"] if item["category"] == "defined_term"))

    def test_level_three_legal_extra_phrases(self):
        before = "The Supplier shall indemnify the Client and be liable, provided that notice is given."
        after = "The Supplier shall indemnify the Client and be liable, subject to notice is given."
        result = meaning_diff.compare_meaning(before, after, level=3, domain="legal")
        removed = {(item["category"], item["text"]) for item in result["removed"]}
        added = {(item["category"], item["text"]) for item in result["added"]}
        self.assertIn(("legal_term", "provided that"), removed)
        self.assertIn(("legal_term", "subject to"), added)

    def test_level_three_finance_basis_and_forecast(self):
        before = "Revenue was reported on a GAAP basis, adjusted for one item, with guidance and preliminary figures."
        after = "Revenue was reported on a non-GAAP basis, unaudited for one item, with estimates and projected figures."
        result = meaning_diff.compare_meaning(before, after, level=3, domain="finance")
        self.assertFalse(result["passed"])
        added_categories = {item["category"] for item in result["added"]}
        removed_categories = {item["category"] for item in result["removed"]}
        self.assertIn("finance_basis", added_categories)
        self.assertIn("finance_basis", removed_categories)
        self.assertIn("finance_qualifier", added_categories)
        self.assertIn("finance_qualifier", removed_categories)

    def test_level_three_domain_does_not_leak_other_domain_locks(self):
        before = "The Supplier shall indemnify the Client under GAAP guidance."
        after = "The Supplier may indemnify the Client under IFRS estimates."
        legal = meaning_diff.compare_meaning(before, after, level=3, domain="legal")
        self.assertFalse(legal["passed"])
        finance = meaning_diff.compare_meaning(before, after, level=3, domain="finance")
        self.assertFalse(finance["passed"])
        added_finance = {item["category"] for item in finance["added"]}
        self.assertNotIn("legal_term", added_finance)

    def test_placeholders_are_not_added_locked_tokens(self):
        base = "The Supplier shall deliver the goods and the notice must state the amount."
        cases = [
            ("general", "[CITATION NEEDED: Smith 2024]"),
            ("general", "[UNVERIFIED: check DOI 10.9999/hum.2024.001]"),
            ("legal", "[LEGAL REVIEW NEEDED: confirm Schedule 1 and do not guess.]"),
            ("finance", "[FINANCE REVIEW NEEDED: confirm 2024 guidance and non-GAAP basis.]"),
            ("general", "[NAME TO CONFIRM: Alice or Bob]"),
        ]
        for domain, placeholder in cases:
            with self.subTest(domain=domain, placeholder=placeholder):
                result = meaning_diff.compare_meaning(base, base + " " + placeholder, level=3, domain=domain)
                self.assertTrue(result["passed"], result)
                self.assertEqual(result["violations"], 0)
                self.assertEqual(result["added"], [])
                self.assertEqual(result["removed"], [])
                self.assertEqual(result["context_changes"], [])

    def test_sentence_initial_capitalised_words_are_not_defined_terms(self):
        sentence_case = meaning_diff.compare_meaning(
            "The Supplier shall deliver the goods.",
            "The supplier shall deliver the goods.",
            level=3,
            domain="legal",
        )
        self.assertTrue(sentence_case["passed"], sentence_case)
        self.assertFalse(
            any(item["category"] == "defined_term" for item in sentence_case["added"] + sentence_case["removed"])
        )
        real_term = meaning_diff.compare_meaning(
            "The Raw Materials Supply Act applies.",
            "The Raw Materials Supply Code applies.",
            level=3,
            domain="legal",
        )
        self.assertFalse(real_term["passed"])
        added_terms = {item["text"] for item in real_term["added"] if item["category"] == "defined_term"}
        removed_terms = {item["text"] for item in real_term["removed"] if item["category"] == "defined_term"}
        self.assertIn("Raw Materials Supply Code", added_terms)
        self.assertIn("Raw Materials Supply Act", removed_terms)

    def test_cross_references_do_not_match_ordinary_words(self):
        before = "Their article has DOI 10.9999/hum.2023.044."
        after = "Their article has DOI 10.9999/hum.2023.049."
        result = meaning_diff.compare_meaning(before, after, level=0, domain="general")
        categories = {item["category"] for item in result["added"] + result["removed"] + result["context_changes"]}
        self.assertIn("doi", categories)
        self.assertNotIn("cross_reference", categories)
        _plain, occurrences = meaning_diff.extract_occurrences("Their article has DOI 10.9999/hum.2023.044.", 0, "general")
        self.assertFalse(any(item["category"] == "cross_reference" for item in occurrences))
        real_refs = meaning_diff.compare_meaning(
            "See Appendix A and Article 50.",
            "See Appendix B and Article 50.",
            level=0,
            domain="general",
        )
        removed = {item["text"] for item in real_refs["removed"] if item["category"] == "cross_reference"}
        added = {item["text"] for item in real_refs["added"] if item["category"] == "cross_reference"}
        self.assertIn("Appendix A", removed)
        self.assertIn("Appendix B", added)

    def test_quote_whitespace_typography_and_trailing_punctuation_are_normalised(self):
        before = 'She said "Exact wording" in the report.'
        for after in (
            'She said "Exact   wording" in the report.',
            'She said \u201cExact wording\u201d in the report.',
            'She said "Exact wording," in the report.',
        ):
            with self.subTest(after=after):
                result = meaning_diff.compare_meaning(before, after, level=0, domain="general")
                self.assertTrue(result["passed"], result)
        changed = meaning_diff.compare_meaning(
            before,
            'She said "Exact wording?" in the report.',
            level=0,
            domain="general",
        )
        self.assertFalse(changed["passed"])
        self.assertTrue(changed["added"] or changed["removed"])

    def test_doi_is_not_double_counted_as_a_number(self):
        before = "Their DOI is 10.9999/hum.2023.044."
        after = "Their DOI is 10.9999/hum.2023.049."
        result = meaning_diff.compare_meaning(before, after, level=2, domain="academic")
        self.assertFalse(result["passed"])
        added = {(item["category"], item["text"]) for item in result["added"]}
        removed = {(item["category"], item["text"]) for item in result["removed"]}
        self.assertIn(("doi", "10.9999/hum.2023.049"), added)
        self.assertIn(("doi", "10.9999/hum.2023.044"), removed)
        self.assertFalse(any(category == "number" for category, _text in added | removed))
        self.assertEqual(result["context_changes"], [])

    def test_identical_text_passes(self):
        text = 'The sample was 120 mg on 2020-01-02 (Smith, 2020). "Exact quote".'
        result = meaning_diff.compare_meaning(text, text, level=3, domain="legal")
        self.assertTrue(result["passed"])
        self.assertEqual(result["violations"], 0)
        self.assertGreaterEqual(result["unchanged"], 1)

    def test_neutral_synonym_swaps_near_locked_tokens_pass(self):
        cases = [
            (
                "The vendors moved their stalls before 11 a.m. during May 2024.",
                "The vendors shifted their stalls before 11 a.m. during May 2024.",
                2,
                "general",
            ),
            (
                "Sharma et al. (2023) show that tree cover reduced heat by up to 3.4 degrees.",
                "Sharma et al. (2023) report that tree cover reduced heat by up to 3.4 degrees.",
                2,
                "academic",
            ),
        ]
        for before, after, level, domain in cases:
            with self.subTest(before=before):
                result = meaning_diff.compare_meaning(before, after, level=level, domain=domain)
                self.assertTrue(result["passed"], result)
                self.assertEqual(result["violations"], 0)
                self.assertEqual(result["context_changes"], [])

    def test_meaning_shifting_neighbors_still_fail(self):
        cases = [
            (
                "Smith (2020) suggests the effect is real.",
                "Smith (2020) proves the effect is real.",
                2,
                "academic",
            ),
            (
                "The Supplier shall deliver within 14 days.",
                "The Supplier may deliver within 14 days.",
                2,
                "general",
            ),
            (
                "The sample was 120 mg.",
                "The sample was not 120 mg.",
                2,
                "general",
            ),
            (
                "The sample was 120 mg.",
                "The sample was only 120 mg.",
                2,
                "general",
            ),
        ]
        for before, after, level, domain in cases:
            with self.subTest(before=before, after=after):
                result = meaning_diff.compare_meaning(before, after, level=level, domain=domain)
                self.assertFalse(result["passed"], result)
                self.assertGreaterEqual(result["violations"], 1)
                self.assertTrue(result["context_changes"] or result["added"] or result["removed"])

    def test_sarif_output_is_valid_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before_path = root / "before.md"
            after_path = root / "after.md"
            before_path.write_text("The sample was 120 mg.", encoding="utf-8")
            after_path.write_text("The sample was 150 mg.", encoding="utf-8")
            proc = run_diff("--before", str(before_path), "--after", str(after_path), "--level", "2", "--format", "sarif")
            self.assertEqual(proc.returncode, 1, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["version"], "2.1.0")
            self.assertIn("sarif", data["$schema"])
            run = data["runs"][0]
            self.assertEqual(run["tool"]["driver"]["name"], "Humanise Meaning Lock")
            self.assertTrue(run["results"])
            first = run["results"][0]
            self.assertIn("ruleId", first)
            self.assertEqual(first["level"], "error")
            self.assertIn("message", first)
            self.assertTrue(first["locations"])
            location = first["locations"][0]["physicalLocation"]
            self.assertIn("artifactLocation", location)

    def test_text_output_has_lines_and_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before_path = root / "before.md"
            after_path = root / "after.md"
            before_path.write_text("First line.\nThe value was 12% on 4 May 2024.\n", encoding="utf-8")
            after_path.write_text("First line.\nThe value was 15% on 4 May 2024.\n", encoding="utf-8")
            proc = run_diff("--before", str(before_path), "--after", str(after_path), "--level", "2")
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertIn("Lock violations:", proc.stdout)
            self.assertIn("line 2:", proc.stdout)
            self.assertIn("12", proc.stdout)
            self.assertIn("15", proc.stdout)
            self.assertIn("not a proof of meaning", proc.stdout)

    def test_missing_file_and_bad_arguments(self):
        proc = run_diff("--before", "missing_before_123.md", "--after", "missing_after_123.md")
        self.assertEqual(proc.returncode, 2)
        proc = run_diff("--before", "a", "--after", "b", "--level", "9")
        self.assertEqual(proc.returncode, 2)

    def test_meaning_diff_imports_shared_lint_engine(self):
        self.assertTrue(callable(meaning_diff._lint.compare_locked_tokens))
        self.assertTrue(hasattr(meaning_diff, "compare_meaning"))


class MeaningDiffAuditRegressionTests(unittest.TestCase):
    def test_level_three_legal_locks_negation_modal_and_lexical_negation(self):
        cases = [
            ("Contractors don't hold equity.", "Contractors hold equity."),
            ("We don\u2019t store passwords.", "We store passwords."),
            ("The Customer cannot cancel mid-term.", "The Customer can cancel mid-term."),
            ("The Provider fails to deliver.", "The Provider delivers."),
            ("The Company denies access.", "The Company allows access."),
            ("The auditor should inspect logs.", "The auditor could inspect logs."),
            ("Neither party guarantees uptime.", "Either party guarantees uptime."),
        ]
        for before, after in cases:
            with self.subTest(before=before):
                result = meaning_diff.compare_meaning(before, after, level=3, domain="legal")
                self.assertFalse(result["passed"], result)

    def test_indian_grouping_number_words_and_units_are_locked(self):
        cases = [
            ("The fee is 1,00,000 rupees.", "The fee is 1,00,001 rupees."),
            ("The study had twenty participants.", "The study had thirty participants."),
            ("The term is three years.", "The term is three weeks."),
            ("The sample was five kilograms.", "The sample was five pounds."),
        ]
        for before, after in cases:
            with self.subTest(before=before):
                result = meaning_diff.compare_meaning(before, after, level=2, domain="general")
                self.assertFalse(result["passed"], result)
                self.assertTrue(result["added"] or result["removed"], result)


if __name__ == "__main__":
    unittest.main()
