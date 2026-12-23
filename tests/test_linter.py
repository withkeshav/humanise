import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import FIXTURES, INSTALL_PATH, LINT_PATH, ROOT, SKILL_DIR, installer, lint, sizes


def run_lint(*args):
    return subprocess.run(
        [sys.executable, str(LINT_PATH), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class LintOnFixtures(unittest.TestCase):
    def test_ai_dense_fixture_flags_expected_patterns(self):
        proc = run_lint(str(FIXTURES / "ai_dense.md"), "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)

        self.assertGreaterEqual(sum(d["count"] for d in data["em_dashes"]), 1)
        # Some stock phrases ("pivotal role") claim their span before the
        # single-word scan, so check the combined hits.
        stock = [w["text"].lower() for w in data["stock_words"] + data["stock_phrases"]]
        for expected in ("leveraging", "pivotal", "fostering", "game-changer"):
            self.assertTrue(any(expected in hit for hit in stock), (expected, stock))
        phrases = {w["text"].lower() for w in data["stock_phrases"]}
        self.assertIn("in today's rapidly evolving", phrases)
        connectors = {c["text"].lower() for c in data["connectors"]}
        self.assertIn("furthermore", connectors)
        self.assertTrue(data["negative_parallelism"], "not only ... but also should be flagged")
        self.assertTrue(data["trailing_ing"], "highlighting clause should be flagged")
        self.assertTrue(data["uniform_sentence_runs"])
        self.assertTrue(data["findings"])

    def test_reference_section_is_ignored_for_style(self):
        proc = run_lint(str(FIXTURES / "ai_dense.md"), "--json")
        data = json.loads(proc.stdout)
        # "delve", "tapestry", "pivotal" and an em dash sit only in the References section.
        texts = [w["text"].lower() for w in data["stock_words"]]
        self.assertNotIn("delve", texts)
        self.assertNotIn("tapestry", texts)
        lines = {d["line"] for d in data["em_dashes"]}
        self.assertTrue(all(line < 10 for line in lines), lines)

    def test_human_fixture_has_no_warnings(self):
        proc = run_lint(str(FIXTURES / "human_plain.md"), "--json")
        data = json.loads(proc.stdout)
        warns = [f for f in data["findings"] if f["level"] == "warn"]
        self.assertEqual(warns, [], data["findings"])
        self.assertEqual(data["em_dashes"], [], "em dash inside code or quotes must be ignored")
        self.assertEqual(len(data["placeholders"]), 1)
        self.assertIn("[CITATION NEEDED", data["placeholders"][0]["text"])

    def test_text_output_runs_and_says_not_a_detector_score(self):
        proc = run_lint(str(FIXTURES / "ai_dense.md"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("not an AI-detector score", proc.stdout)
        self.assertIn("RHYTHM", proc.stdout)
        self.assertIn("review, never chop prose to break one", proc.stdout)
        self.assertIn("clear parallel runs can stay", proc.stdout)
        self.assertIn("Stock vocabulary", proc.stdout)

    def test_missing_file_returns_error(self):
        proc = run_lint("definitely_missing_file_12345.txt")
        self.assertEqual(proc.returncode, 2)

    def test_fail_on_findings_exit_code(self):
        proc = run_lint(str(FIXTURES / "ai_dense.md"), "--fail-on-findings")
        self.assertEqual(proc.returncode, 1)
        proc = run_lint(str(FIXTURES / "human_plain.md"), "--fail-on-findings")
        self.assertEqual(proc.returncode, 0)


class LintOnConstructedText(unittest.TestCase):
    def test_uniform_paragraphs_flagged(self):
        para = "The team reviewed the survey data carefully and found that most respondents preferred shorter weekly reports over long monthly summaries."
        text = "\n\n".join([para, para, para])
        result = lint.analyse(text)
        self.assertTrue(result["uniform_paragraph_runs"], result["paragraph_stats"])

    def test_varied_rhythm_not_flagged(self):
        text = (
            "Most shop owners had tried the tool once. Few stayed. "
            "The ones who did keep using it, and this surprised me, were the owners with the least spare time, "
            "because a ten-minute task that used to eat a Sunday morning finally stopped eating it.\n\n"
            "Cost was not the barrier. Confidence was."
        )
        result = lint.analyse(text)
        self.assertEqual(result["uniform_sentence_runs"], [])
        self.assertEqual(result["uniform_paragraph_runs"], [])

    def test_repeated_openers_and_anaphora(self):
        text = (
            "The tool checks for missing files. The tool flags expired links. "
            "The tool writes a report at the end. We sent it to the client."
        )
        result = lint.analyse(text)
        self.assertTrue(result["anaphora_runs"])
        self.assertTrue(any(o["opener"] == "the tool" and o["count"] == 3 for o in result["repeated_openers"]))

    def test_negative_parallelism_and_trailing_ing(self):
        text = (
            "It's not just a faster build tool. It's a workflow upgrade for everyone. "
            "Revenue grew 18% in Q3, underscoring strong execution."
        )
        result = lint.analyse(text)
        self.assertTrue(result["negative_parallelism"], result["negative_parallelism"])
        self.assertTrue(result["trailing_ing"], result["trailing_ing"])

    def test_sentence_lengths_ignore_abbreviations(self):
        result = lint.analyse("Dr. Rao met e.g. three students on 4.5 acres in the lab. They talked.")
        lengths = result["sentence_stats"]["lengths"]
        self.assertEqual(len(lengths), 2, lengths)


class LockedTokenDiffAndAllowlist(unittest.TestCase):
    def test_locked_diff_reports_all_locked_token_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text(
                'The sample was 120 mg on 2020-01-02 (Smith, 2020, p. 4). "Exact quote" at https://example.com/a and `--flag`.',
                encoding="utf-8",
            )
            after.write_text(
                'The sample was 150 g on 2020-01-03 (Smith, 2021, p. 4). "Changed quote" at https://example.com/b and `--dry-run`.',
                encoding="utf-8",
            )
            proc = run_lint(str(after), "--locked-diff", str(before), "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            diff = json.loads(proc.stdout)["locked_diff"]
            added_categories = {item["category"] for item in diff["added"]}
            removed_categories = {item["category"] for item in diff["removed"]}
            expected = {"code", "quote", "url", "citation", "date", "unit", "number"}
            self.assertEqual(added_categories, expected)
            self.assertEqual(removed_categories, expected)
            self.assertTrue(any(item["category"] == "number" and item["text"] == "150" for item in diff["added"]))
            self.assertTrue(any(item["category"] == "number" and item["text"] == "120" for item in diff["removed"]))
            self.assertTrue(any(item["category"] == "unit" and item["text"] == "g" for item in diff["added"]))
            self.assertTrue(any(item["category"] == "unit" and item["text"] == "mg" for item in diff["removed"]))

            proc = run_lint(str(after), "--locked-diff", str(before), "--fail-on-findings")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("LOCKED TOKENS (before -> after)", proc.stdout)
            self.assertIn("Added", proc.stdout)
            self.assertIn("Removed", proc.stdout)

    def test_locked_diff_identical_text_has_no_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            text = "The sample was 120 mg on 2020-01-02 (Smith, 2020)."
            before.write_text(text, encoding="utf-8")
            after.write_text(text, encoding="utf-8")
            proc = run_lint(str(after), "--locked-diff", str(before), "--fail-on-findings", "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            diff = json.loads(proc.stdout)["locked_diff"]
            self.assertEqual(diff["added"], [])
            self.assertEqual(diff["removed"], [])
            self.assertGreaterEqual(diff["unchanged"], 4)

    def test_locked_tokens_extract_fenced_code(self):
        tokens = lint.extract_locked_tokens("Before.\n```python\nprint('hi')\n```\nAfter.\n")
        self.assertIn("print('hi')", tokens["code"])

    def test_allow_term_suppresses_stock_words_and_phrases(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "draft.md"
            draft.write_text(
                "The robust tool offers seamless work and leverage. In conclusion, it helps.",
                encoding="utf-8",
            )
            proc = run_lint(str(draft), "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            baseline = json.loads(proc.stdout)
            self.assertGreater(len(baseline["stock_words"]) + len(baseline["stock_phrases"]) + len(baseline["connectors"]), 0)
            proc = run_lint(
                str(draft), "--json",
                "--allow-term", "robust",
                "--allow-term", "seamless",
                "--allow-term", "leverage",
                "--allow-term", "in conclusion",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["stock_words"], [])
            self.assertEqual(data["connectors"], [])
            self.assertEqual(data["findings"], [])

    def test_locked_diff_rejects_multiple_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text("1", encoding="utf-8")
            after.write_text("2", encoding="utf-8")
            proc = run_lint(str(after), str(after), "--locked-diff", str(before))
            self.assertEqual(proc.returncode, 2)



class LintConfigAndSarif(unittest.TestCase):
    def test_sarif_output_is_valid_shape(self):
        proc = run_lint(str(FIXTURES / "ai_dense.md"), "--format", "sarif")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["version"], "2.1.0")
        self.assertIn("sarif", data["$schema"])
        run = data["runs"][0]
        self.assertEqual(run["tool"]["driver"]["name"], "Humanise Linter")
        self.assertTrue(run["results"])
        for result in run["results"]:
            self.assertIn("ruleId", result)
            self.assertIn(result["level"], ("warning", "note"))
            self.assertIn("message", result)
            self.assertTrue(result["locations"])
            self.assertIn("artifactLocation", result["locations"][0]["physicalLocation"])

    def test_format_json_matches_existing_json_flag(self):
        legacy = run_lint(str(FIXTURES / "ai_dense.md"), "--json")
        explicit = run_lint(str(FIXTURES / "ai_dense.md"), "--format", "json")
        self.assertEqual(legacy.returncode, 0, legacy.stderr)
        self.assertEqual(explicit.returncode, 0, explicit.stderr)
        self.assertEqual(json.loads(legacy.stdout), json.loads(explicit.stdout))
        conflict = run_lint(str(FIXTURES / "ai_dense.md"), "--json", "--format", "sarif")
        self.assertEqual(conflict.returncode, 2)

    def test_humaniserc_em_dash_modes(self):
        em = "\u2014"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "draft.md"
            draft.write_text(f"One {em} two {em} three.\n", encoding="utf-8")
            default = run_lint(str(draft), "--json")
            self.assertEqual(default.returncode, 0, default.stderr)
            default_data = json.loads(default.stdout)
            self.assertTrue(default_data["em_dashes"])
            self.assertTrue(any("Em dashes" in item["message"] for item in default_data["findings"]))

            rc = root / ".humaniserc.json"
            rc.write_text(json.dumps({"em_dash": "allow"}), encoding="utf-8")
            allowed = run_lint(str(draft), "--json")
            self.assertEqual(allowed.returncode, 0, allowed.stderr)
            allowed_data = json.loads(allowed.stdout)
            self.assertEqual(sum(item["count"] for item in allowed_data["em_dashes"]), 2)
            self.assertFalse(any("Em dashes" in item["message"] for item in allowed_data["findings"]))

            rc.write_text(json.dumps({"em_dash": "cap", "em_dash_cap": 1}), encoding="utf-8")
            capped = run_lint(str(draft), "--json")
            self.assertEqual(capped.returncode, 0, capped.stderr)
            capped_data = json.loads(capped.stdout)
            self.assertTrue(any("over the configured cap" in item["message"] for item in capped_data["findings"]))
            one = root / "one.md"
            one.write_text(f"One {em} only.\n", encoding="utf-8")
            within = run_lint(str(one), "--json")
            self.assertEqual(within.returncode, 0, within.stderr)
            within_data = json.loads(within.stdout)
            self.assertFalse(any("Em dashes" in item["message"] for item in within_data["findings"]))

            ignored = run_lint(str(draft), "--json", "--no-config")
            self.assertEqual(ignored.returncode, 0, ignored.stderr)
            ignored_data = json.loads(ignored.stdout)
            self.assertTrue(any("Em dashes" in item["message"] for item in ignored_data["findings"]))

    def test_voice_rule_and_rc_override_and_explicit_config(self):
        em = "\u2014"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "draft.md"
            draft.write_text(f"One {em} only.\n", encoding="utf-8")
            (root / "VOICE.md").write_text("# Voice\n\nem_dash: allow\n", encoding="utf-8")
            data = json.loads(run_lint(str(draft), "--json").stdout)
            self.assertFalse(any("Em dashes" in item["message"] for item in data["findings"]))
            (root / ".humaniserc.json").write_text(json.dumps({"em_dash": "ban"}), encoding="utf-8")
            data = json.loads(run_lint(str(draft), "--json").stdout)
            self.assertTrue(any("Em dashes" in item["message"] for item in data["findings"]))
            other = root / "other.json"
            other.write_text(json.dumps({"em_dash": "allow"}), encoding="utf-8")
            data = json.loads(run_lint(str(draft), "--json", "--config", str(other)).stdout)
            self.assertFalse(any("Em dashes" in item["message"] for item in data["findings"]))
            self.assertEqual(run_lint(str(draft), "--config", str(root / "missing.json")).returncode, 2)

    def test_invalid_config_returns_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "draft.md"
            draft.write_text("Plain text.", encoding="utf-8")
            (root / ".humaniserc.json").write_text("{bad json", encoding="utf-8")
            self.assertEqual(run_lint(str(draft)).returncode, 2)
            (root / ".humaniserc.json").write_text(json.dumps({"em_dash": "sometimes"}), encoding="utf-8")
            self.assertEqual(run_lint(str(draft)).returncode, 2)
            (root / ".humaniserc.json").write_text(json.dumps({"profile": "fiction"}), encoding="utf-8")
            self.assertEqual(run_lint(str(draft)).returncode, 2)

    def test_genre_profiles_suppress_functional_rhythm_warnings(self):
        em = "\u2014"
        sentences = [
            "The team reviewed the survey data carefully and found that most respondents preferred shorter reports.",
            "The team reviewed the interview notes carefully and found that most managers preferred clearer summaries.",
            "The team reviewed the workshop feedback carefully and found that most clients preferred simpler updates.",
            "The team reviewed the monthly accounts carefully and found that most partners preferred earlier briefings.",
            "The team reviewed the support tickets carefully and found that most users preferred shorter replies.",
            "The team reviewed the project schedule carefully and found that most suppliers preferred firmer dates.",
            "The team reviewed the pilot results carefully and found that most operators preferred calmer handovers.",
            "The team reviewed the training record carefully and found that most new staff preferred shorter sessions.",
            "The team reviewed the risk register carefully and found that most directors preferred clearer owners.",
        ]
        short_text = (
            " ".join(sentences[:6])
            + f" Moreover, we delve into the plan. Not only is it fast, but it is also cheap. "
            + f"The plan is {em} ready [CITATION NEEDED: source]."
        )
        long_text = " ".join(sentences)
        self.assertLess(len(short_text.split()), 120)
        self.assertGreaterEqual(len(long_text.split()), 120)
        rhythm_markers = (
            "run(s) of 3+ consecutive sentences",
            "% of sentences sit in the 10 to 20 word band",
        )
        general = lint.analyse(short_text)
        self.assertTrue(any(marker in finding["message"] for finding in general["findings"] for marker in rhythm_markers))
        for profile in ("methods", "technical", "legal"):
            result = lint.analyse(short_text, profile=profile)
            messages = [finding["message"] for finding in result["findings"]]
            self.assertFalse(any(marker in message for message in messages for marker in rhythm_markers), (profile, messages))
            self.assertTrue(any(message.startswith("Stock vocabulary:") for message in messages), profile)
            self.assertTrue(any(message.startswith("Em dashes:") for message in messages), profile)
            self.assertTrue(any(message.startswith("Connectors and filler") for message in messages), profile)
            self.assertTrue(any(message.startswith("Placeholders:") for message in messages), profile)
        social_short = lint.analyse(short_text, profile="social")
        short_messages = [finding["message"] for finding in social_short["findings"]]
        self.assertFalse(any(marker in message for message in short_messages for marker in rhythm_markers), short_messages)
        self.assertTrue(any(message.startswith("Stock vocabulary:") for message in short_messages))
        self.assertTrue(any(message.startswith("Em dashes:") for message in short_messages))
        self.assertTrue(any(message.startswith("Negative parallelism:") for message in short_messages))
        self.assertTrue(any(message.startswith("Connectors and filler") for message in short_messages))
        social_long = lint.analyse(long_text, profile="social")
        self.assertTrue(
            any(marker in finding["message"] for finding in social_long["findings"] for marker in rhythm_markers)
        )

    def test_profile_cli_and_config(self):
        text = " ".join([
            "The team reviewed the survey data carefully and found that most respondents preferred shorter reports.",
            "The team reviewed the interview notes carefully and found that most managers preferred clearer summaries.",
            "The team reviewed the workshop feedback carefully and found that most clients preferred simpler updates.",
            "The team reviewed the monthly accounts carefully and found that most partners preferred earlier briefings.",
            "The team reviewed the support tickets carefully and found that most users preferred shorter replies.",
            "The team reviewed the project schedule carefully and found that most suppliers preferred firmer dates. We delve into it.",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "draft.md"
            draft.write_text(text, encoding="utf-8")
            rhythm = "run(s) of 3+ consecutive sentences"
            methods = run_lint(str(draft), "--json", "--profile", "methods")
            self.assertEqual(methods.returncode, 0, methods.stderr)
            data = json.loads(methods.stdout)
            self.assertFalse(any(rhythm in finding["message"] for finding in data["findings"]))
            self.assertTrue(any("Stock vocabulary" in finding["message"] for finding in data["findings"]))
            text_out = run_lint(str(draft), "--profile", "methods")
            self.assertEqual(text_out.returncode, 0, text_out.stderr)
            self.assertNotIn("similar-length sentences in a row", text_out.stdout)
            self.assertNotIn("In the 10 to 20 word band", text_out.stdout)
            (root / ".humaniserc.json").write_text(json.dumps({"profile": "legal"}), encoding="utf-8")
            config = run_lint(str(draft), "--json")
            self.assertEqual(config.returncode, 0, config.stderr)
            config_data = json.loads(config.stdout)
            self.assertFalse(any(rhythm in finding["message"] for finding in config_data["findings"]))


class LockedContextAndMeaningCarriers(unittest.TestCase):
    def test_swapped_numbers_same_multiset_are_flagged(self):
        before = "20% of men and 40% of women took part in the survey."
        after = "40% of men and 20% of women took part in the survey."
        diff = lint.compare_locked_tokens(before, after)
        self.assertEqual(diff["added"], [])
        self.assertEqual(diff["removed"], [])
        self.assertTrue(diff["context_changes"], diff)
        contexts = {(item["category"], item["text"]) for item in diff["context_changes"]}
        self.assertIn(("number", "20"), contexts)
        self.assertIn(("number", "40"), contexts)
        self.assertTrue(all("nearby context" in item["reason"] for item in diff["context_changes"]))

    def test_moved_citations_are_flagged(self):
        before = "Claim one holds here (Smith, 2020). Claim two holds there (Jones, 2021)."
        after = "Claim one holds here (Jones, 2021). Claim two holds there (Smith, 2020)."
        diff = lint.compare_locked_tokens(before, after)
        self.assertEqual(diff["added"], [])
        self.assertEqual(diff["removed"], [])
        self.assertTrue(any(item["category"] == "citation" for item in diff["context_changes"]), diff)
        self.assertTrue(any("attached claim" in item["reason"] for item in diff["context_changes"]))

    def test_quote_attribution_change_is_flagged(self):
        before = 'Smith said "the trial failed" in the meeting.'
        after = 'Jones said "the trial failed" in the meeting.'
        diff = lint.compare_locked_tokens(before, after)
        self.assertTrue(any(item["category"] == "quote" for item in diff["context_changes"]), diff)
        self.assertTrue(any("attribution" in item["reason"] for item in diff["context_changes"]))

    def test_legitimate_reordering_with_same_anchors_passes(self):
        examples = [
            (
                "The sample weighed 120 mg, and the batch was sealed on 3 March 2025.",
                "On 3 March 2025 the batch was sealed; the sample weighed 120 mg.",
            ),
            (
                "Only in exceptional cases may the committee waive the fee.",
                "The committee may waive the fee only in exceptional cases.",
            ),
            (
                "Group A took 10 mg, and Group B took 20 mg.",
                "Group B took 20 mg, and Group A took 10 mg.",
            ),
        ]
        for before, after in examples:
            diff = lint.compare_locked_tokens(before, after)
            self.assertEqual(diff["added"], [], (before, after, diff))
            self.assertEqual(diff["removed"], [], (before, after, diff))
            self.assertEqual(diff["context_changes"], [], (before, after, diff))

    def test_negations_and_modals_are_locked_tokens(self):
        tokens = lint.extract_locked_tokens("The vendor may not approve the refund unless the manager must confirm it.")
        self.assertIn("may", tokens["modal"])
        self.assertIn("must", tokens["modal"])
        self.assertIn("not", tokens["negation"])
        self.assertIn("unless", tokens["negation"])
        diff = lint.compare_locked_tokens("The vendor may approve the refund.", "The vendor must approve the refund.")
        self.assertIn({"category": "modal", "text": "must"}, diff["added"])
        self.assertIn({"category": "modal", "text": "may"}, diff["removed"])
        diff = lint.compare_locked_tokens("The vendor may approve the refund.", "The vendor may not approve the refund.")
        self.assertIn({"category": "negation", "text": "not"}, diff["added"])
        diff = lint.compare_locked_tokens("No refund is due to the client.", "A refund is due to the client.")
        self.assertIn({"category": "negation", "text": "no"}, diff["removed"])

    def test_negation_scope_move_is_flagged(self):
        before = "Only the manager may approve the refund."
        after = "The manager may approve only urgent refunds."
        diff = lint.compare_locked_tokens(before, after)
        flags = [item for item in diff["context_changes"] if item["category"] == "negation" and item["text"] == "only"]
        self.assertTrue(flags, diff)
        self.assertIn("scope or position", flags[0]["reason"])

    def test_before_after_cli_flags_context_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text("20% of men and 40% of women took part.", encoding="utf-8")
            after.write_text("40% of men and 20% of women took part.", encoding="utf-8")
            explicit = run_lint("--before", str(before), "--after", str(after), "--json")
            positional = run_lint(str(after), "--before", str(before), "--json")
            legacy = run_lint(str(after), "--locked-diff", str(before), "--json")
            for proc in (explicit, positional, legacy):
                self.assertEqual(proc.returncode, 0, proc.stderr)
                data = json.loads(proc.stdout)
                self.assertTrue(data["locked_diff"]["context_changes"], data["locked_diff"])
            self.assertEqual(json.loads(explicit.stdout)["locked_diff"], json.loads(legacy.stdout)["locked_diff"])
            proc = run_lint("--before", str(before), "--after", str(after), "--fail-on-findings")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("Context changes", proc.stdout)
            self.assertIn("review before accepting the edit", proc.stdout)

    def test_before_after_cli_argument_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.md"
            after = Path(tmp) / "after.md"
            before.write_text("1", encoding="utf-8")
            after.write_text("1", encoding="utf-8")
            self.assertEqual(run_lint("--after", str(after)).returncode, 2)
            self.assertEqual(run_lint(str(after), "--after", str(after), "--before", str(before)).returncode, 2)
            self.assertEqual(run_lint(str(after), str(after), "--before", str(before)).returncode, 2)


class ProjectAllowlist(unittest.TestCase):
    def test_project_allowlist_file_is_discovered_and_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".humanise-allow").write_text("# project terms\nrobust\nseamless\nin conclusion\n", encoding="utf-8")
            draft = root / "draft.md"
            draft.write_text("The robust tool helps. In conclusion, it is seamless.", encoding="utf-8")
            proc = run_lint(str(draft), "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("allowlist", proc.stderr.lower())
            self.assertIn("Allowlisting silences", proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["stock_words"], [])
            self.assertEqual(data["connectors"], [])
            self.assertEqual(data["allowlist"]["terms"], ["in conclusion", "robust", "seamless"])
            self.assertTrue(data["allowlist"]["files"][0].endswith(".humanise-allow"))

            ignored = run_lint(str(draft), "--json", "--no-allowlist")
            self.assertEqual(ignored.returncode, 0, ignored.stderr)
            self.assertNotIn("warning", ignored.stderr.lower())
            data = json.loads(ignored.stdout)
            self.assertTrue(data["stock_words"])
            self.assertTrue(data["connectors"])
            self.assertEqual(data["allowlist"]["files"], [])

    def test_explicit_allowlist_and_allow_term_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "draft.md"
            draft.write_text("The robust and seamless tool leverages data.", encoding="utf-8")
            allow = root / "terms.txt"
            allow.write_text("robust\nseamless\n", encoding="utf-8")
            proc = run_lint(str(draft), "--json", "--allowlist", str(allow), "--allow-term", "leverage")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["stock_words"], [])
            missing = run_lint(str(draft), "--allowlist", str(root / "missing.txt"))
            self.assertEqual(missing.returncode, 2)

    def test_allowlist_does_not_cross_git_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".humanise-allow").write_text("robust\n", encoding="utf-8")
            project = root / "project"
            (project / ".git").mkdir(parents=True)
            draft = project / "draft.md"
            draft.write_text("The robust tool works.", encoding="utf-8")
            found = lint.find_project_allowlist(draft, cwd=project)
            self.assertIsNone(found)


class LinterAuditRegressionTests(unittest.TestCase):
    def test_past_tense_zwsp_and_dash_variants_are_detected(self):
        for text in ("We delved into the archive.", "We util\u200bized the tool.", "We show\u200bcased it."):
            with self.subTest(text=text):
                data = lint.analyse(text)
                self.assertTrue(data["stock_words"], data)
        horizontal = "We \u2015 go."
        spaced_en = "We \u2013 go."
        numeric_en = "Pages 12\u201318."
        self.assertTrue(lint.analyse(horizontal)["em_dashes"])
        self.assertTrue(lint.analyse(spaced_en)["em_dashes"])
        self.assertFalse(lint.analyse(numeric_en)["em_dashes"])

    def test_curly_quotes_are_masked_and_code_fence_triads_are_ignored(self):
        self.assertFalse(lint.analyse("We \u201cdelve\u201d into it.")["stock_words"])
        self.assertFalse(lint.analyse("We \u2018delve\u2019 into it.")["stock_words"])
        fenced = lint.analyse("```\nFaster. Smarter. Better.\n```\n", profile="website")
        self.assertEqual(fenced["copywriting_checks"]["triad_slogans"], [])
        prose = lint.analyse("Faster. Smarter. Better.\n", profile="website")
        self.assertTrue(prose["copywriting_checks"]["triad_slogans"])

    def test_academic_profile_and_curly_negation_lock(self):
        result = lint.analyse("We delve into it.", profile="academic")
        self.assertTrue(any(item["message"].startswith("Stock vocabulary:") for item in result["findings"]))
        diff = lint.compare_locked_tokens("We don\u2019t store passwords.", "We store passwords.")
        self.assertIn({"category": "negation", "text": "don\u2019t"}, diff["removed"])

    def test_sarif_paths_are_relative_and_uri_encoded(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "draft with space.md"
            draft.write_text("One \u2014 two.\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-B", str(LINT_PATH), str(draft), "--format", "sarif"],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            uri = data["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"]
            self.assertEqual(uri, "draft%20with%20space.md")
            self.assertNotIn(":", uri)
            self.assertNotIn("\\", uri)


if __name__ == "__main__":
    unittest.main()
