import json
import os
import random
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import ROOT, SKILL_DIR

HYGIENE_PATH = SKILL_DIR / "scripts" / "hygiene.py"


def load_hygiene():
    import importlib.util
    spec = importlib.util.spec_from_file_location("humanise_hygiene", HYGIENE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hygiene = load_hygiene()


def run_cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-B", str(HYGIENE_PATH), *args],
        cwd=str(cwd or ROOT), capture_output=True, text=True, encoding="utf-8", check=False,
    )


class HygieneDetectionTests(unittest.TestCase):
    def test_invisible_copy_paste_artifacts_are_detected_and_cleaned(self):
        text = "The invoice\u200b total is 420 rupees. Review the\ufeff payment file.\n"
        report = hygiene.analyse(text)
        rules = [item["rule"] for item in report["findings"]]
        self.assertIn("unicode.zero_width", rules)
        cleaned = hygiene.clean(text)
        self.assertEqual(cleaned["text"], "The invoice total is 420 rupees. Review the payment file.\n")
        self.assertTrue(cleaned["changed"])

    def test_bidi_and_tag_controls_detected_and_stripped_in_prose(self):
        text = "invoice\u202efdp.exe and hidden\U000E0061tag\n"
        report = hygiene.analyse(text)
        self.assertIn("security.bidi_override", [f["rule"] for f in report["findings"]])
        self.assertIn("security.tag_characters", [f["rule"] for f in report["findings"]])
        cleaned = hygiene.clean(text)
        self.assertNotIn("\u202e", cleaned["text"])
        self.assertNotIn("\U000E0061", cleaned["text"])

    def test_valid_subdivision_flag_tag_sequence_is_preserved(self):
        flag = "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F"
        text = f"Team {flag} won.\n"
        rules = [f["rule"] for f in hygiene.analyse(text)["findings"]]
        self.assertNotIn("security.tag_characters", rules)
        self.assertEqual(hygiene.clean(text)["text"], text)

    def test_indic_arabic_and_emoji_joiners_are_protected(self):
        text = "Devanagari \u0915\u094d\u200d\u0937 and \u0915\u094d\u200c\u0937; emoji \U0001F468\u200d\U0001F469\u200d\U0001F467; Persian \u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645.\n"
        report = hygiene.analyse(text)
        self.assertEqual([f for f in report["findings"] if "join" in f["rule"] or "zwj" in f["rule"]], [])
        cleaned = hygiene.clean(text)
        self.assertEqual(cleaned["text"], text)

    def test_code_url_quote_math_and_frontmatter_are_not_cleaned(self):
        text = (
            "---\ntitle: A\u200b title\n---\n\n"
            "Prose with a quote \"keep\u200b this\" and a URL https://example.com/a\u200b and `code\u200b` and $$a\u200bb$$.\n\n"
            "```\ncode\u200b block\n```\n"
        )
        cleaned = hygiene.clean(text)
        self.assertIn("A\u200b title", cleaned["text"])
        self.assertIn("https://example.com/a\u200b", cleaned["text"])
        self.assertIn("`code\u200b`", cleaned["text"])
        self.assertIn("$$a\u200bb$$", cleaned["text"])
        self.assertIn("code\u200b block", cleaned["text"])

    def test_narrow_nbsp_only_normalized_with_flag(self):
        text = "10\u202fkg of flour.\n"
        self.assertEqual(hygiene.clean(text)["text"], text)
        cleaned = hygiene.clean(text, config={"normalize_spaces": True})
        self.assertEqual(cleaned["text"], "10 kg of flour.\n")

    def test_pua_and_replacement_characters_reported_read_only(self):
        text = "Font \ue000\ue001\ue002 and replacement \ufffd.\n"
        report = hygiene.analyse(text)
        pua = [f for f in report["findings"] if f["rule"] == "pua_or_font_obfuscation"]
        self.assertTrue(pua)
        self.assertTrue(any(f.get("count") == 3 for f in pua))
        self.assertIn("cannot be losslessly auto-stripped", pua[0]["message"].lower())
        self.assertTrue(all(not f["fixable"] for f in pua))
        cleaned = hygiene.clean(text)
        self.assertIn("\ue000\ue001\ue002", cleaned["text"])
        self.assertIn("\ufffd", cleaned["text"])
        self.assertFalse(cleaned["changed"])

    def test_mixed_script_homoglyph_report_only_and_si_units_exempt(self):
        text = "Pay p\u0430ypal now; dose 5 \u03bcm and 2 \u00b5mol.\n"
        findings = hygiene.analyse(text)["findings"]
        mixed = [f for f in findings if f["rule"] == "security.mixed_script"]
        self.assertEqual(len(mixed), 1)
        self.assertIn("paypal", mixed[0]["skeleton"])
        self.assertFalse(mixed[0]["fixable"])
        self.assertEqual(hygiene.clean(text)["text"], text)

    def test_variation_selector_run_and_replacement_are_reported_not_cleaned(self):
        text = "heart \u2764\ufe0f and stray \ufe0f\ufe0f\ufe0f tail\n"
        findings = hygiene.analyse(text)["findings"]
        self.assertIn("unicode.variation_selector", [f["rule"] for f in findings])
        self.assertEqual(hygiene.clean(text)["text"], text)

    def test_bom_handling_keeps_visible_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bom.md"
            path.write_bytes(b"\xef\xbb\xbfHello world.\n")
            proc = run_cli(str(path), "--json")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            data = json.loads(proc.stdout)
            self.assertTrue(data["encoding"]["bom"])
            self.assertEqual(data["findings"][0]["rule"], "encoding.bom")
            proc_clean = run_cli(str(path), "--clean", "--in-place", "--json")
            self.assertEqual(proc_clean.returncode, 0, proc_clean.stdout + proc_clean.stderr)
            self.assertEqual(path.read_bytes(), b"Hello world.\n")

    def test_mixed_newlines_reported_and_normalized_on_clean(self):
        text = "One\r\nTwo\nThree\rFour"
        report = hygiene.analyse(text)
        self.assertIn("newline.mixed", [f["rule"] for f in report["findings"]])
        self.assertEqual(hygiene.clean(text)["text"], "One\nTwo\nThree\nFour")


class HygieneCliTests(unittest.TestCase):
    def test_cli_json_sarif_and_fail_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.md"
            path.write_text("Invoice\u200b total is 420 rupees.\n", encoding="utf-8")
            proc = run_cli(str(path), "--json", "--fail-on-findings")
            self.assertEqual(proc.returncode, 1, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["findings"][0]["codepoint"], "U+200B")
            text_proc = run_cli(str(path), "--report-only")
            self.assertEqual(text_proc.returncode, 0, text_proc.stderr)
            self.assertIn("unicode.zero_width", text_proc.stdout)
            self.assertIn("<U+200B>", text_proc.stdout)
            sarif_proc = run_cli(str(path), "--sarif")
            self.assertEqual(sarif_proc.returncode, 0, sarif_proc.stderr)
            sarif = json.loads(sarif_proc.stdout)
            self.assertEqual(sarif["runs"][0]["columnKind"], "unicodeCodePoints")
            self.assertTrue(sarif["runs"][0]["results"])

    def test_clean_stdout_and_output_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.md"
            out = Path(tmp) / "clean.md"
            path.write_text("Hello\u200b world.\n", encoding="utf-8")
            proc = run_cli(str(path), "--clean")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, "Hello world.\n")
            proc_out = run_cli(str(path), "--clean", "--output", str(out))
            self.assertEqual(proc_out.returncode, 0, proc_out.stderr)
            self.assertEqual(out.read_text(encoding="utf-8"), "Hello world.\n")
            self.assertEqual(path.read_text(encoding="utf-8"), "Hello\u200b world.\n")

    def test_invalid_utf8_and_missing_file_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.txt"
            bad.write_bytes(b"\xff\xfe\xfa")
            proc = run_cli(str(bad))
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(run_cli(str(Path(tmp) / "missing.md")).returncode, 2)


class HygieneSafetyRegressionTests(unittest.TestCase):
    def test_variation_selector_at_start_does_not_crash_analysis(self):
        for sample in ("\ufe0ftext", "\ufe0f", "\u200dtext", "\u2764\ufe0f\ufe0f"):
            with self.subTest(sample=repr(sample)):
                report = hygiene.analyse(sample)
                self.assertIn("findings", report)
                hygiene.clean(sample)

    def test_clean_preserves_protected_line_separators_and_tag_security(self):
        text = 'Quote "keep\u2028here" outside\u2028broken\n'
        cleaned = hygiene.clean(text)["text"]
        self.assertIn("keep\u2028here", cleaned)
        self.assertNotIn("outside\u2028broken", cleaned)
        flag = "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F"
        bad_flag = "\U0001F3F4\U000E0067\U000E007F"
        self.assertNotIn("security.tag_characters", [f["rule"] for f in hygiene.analyse(flag)["findings"]])
        self.assertIn("security.tag_characters", [f["rule"] for f in hygiene.analyse(bad_flag)["findings"]])
        for sample in ("heart \u2764\ufe0f\ufe0f", "stray \ufe0f", "join \U0001F468\ufe0f\u200d\U0001F469"):
            findings = hygiene.analyse(sample)["findings"]
            if "join" in sample:
                self.assertNotIn("unicode.zwj_zwnj", [f["rule"] for f in findings])
            else:
                self.assertIn("unicode.variation_selector", [f["rule"] for f in findings])

    def test_in_place_preserves_mode_and_refuses_non_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.md"
            path.write_text("Hello\u200b world.\n", encoding="utf-8")
            if os.name != "nt":
                os.chmod(path, 0o640)
            before_mode = path.stat().st_mode
            proc = run_cli(str(path), "--clean", "--in-place")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), "Hello world.\n")
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), stat.S_IMODE(before_mode))
            self.assertEqual([item.name for item in Path(tmp).iterdir()], ["draft.md"])
            utf16 = Path(tmp) / "utf16.md"
            raw = "Hello\u200b world.\n".encode("utf-16")
            utf16.write_bytes(raw)
            refused = run_cli(str(utf16), "--clean", "--in-place")
            self.assertEqual(refused.returncode, 2)
            self.assertEqual(utf16.read_bytes(), raw)


class HygieneFuzzRegressionTests(unittest.TestCase):
    def test_random_unicode_mixes_do_not_crash_analysis_or_cleaning(self):
        random.seed(20261223)
        pool = [
            "a", " ", "\n", "`c\u200b`", '"q\u200b"', "https://x.test/a\u200b",
            "\u200b", "\u200c", "\u200d", "\u2060", "\u00ad", "\ufeff", "\u202e",
            "\u2028", "\u2029", "\u2764", "\ufe0f", "\ufe0e", "\U0001F468", "\U0001F3F4",
            "\U000E0061", "\U000E0067", "\U000E0062", "\U000E0065", "\U000E006E", "\U000E007F",
            "\u0915", "\u094d", "\u0301", "\ue000", "\ufffd", "1", "#", "*", "\u20e3",
        ]
        for _ in range(120):
            sample = "".join(random.choice(pool) for _ in range(random.randint(0, 28)))
            report = hygiene.analyse(sample)
            self.assertIn("findings", report)
            cleaned = hygiene.clean(sample)
            self.assertIn("text", cleaned)


if __name__ == "__main__":
    unittest.main()
