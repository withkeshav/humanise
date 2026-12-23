import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import ROOT, load_module

SIM_PATH = ROOT / "skills" / "humanise" / "scripts" / "similarity.py"
DOC_PATH = ROOT / "skills" / "humanise" / "references" / "similarity-precheck.md"
similarity = load_module("humanise_similarity", SIM_PATH)

PHRASE = (
    "Lantern keepers measured coastal fog density every quiet November dawn "
    "beside granite"
)
PHRASE_WORDS = PHRASE.split()
UNIQUE_WORDS = (
    "acorn badger cobalt dahlia ember falcon ginger harbor indigo jasmine "
    "kernel lantern meadow nectar orchard pebble quartz ripple saffron tenant "
    "velvet walnut yarrow zephyr"
).split()


class SimilarityTestBase(unittest.TestCase):
    def copied_draft(self, phrase=PHRASE):
        return "Opening context words here. " + phrase + " Closing context words there."


class OfflineMatchTests(SimilarityTestBase):
    def test_winnowing_guarantees_k_plus_w_minus_one(self):
        parts = PHRASE_WORDS
        copied = " ".join(parts[:8])
        draft = "Unrelated opening here. " + copied + " trailing words elsewhere."
        result = similarity.check_overlap(draft, {"source.md": PHRASE})
        self.assertEqual(result["count"], 1, result)
        match = result["matches"][0]
        self.assertEqual(match["text"], copied)
        self.assertEqual(match["words"], 8)
        self.assertEqual(result["tool"], "humanise_similarity")
        self.assertEqual(result["schema_version"], 1)
        self.assertFalse(result["passed"])

        result_not_enough = similarity.check_overlap(
            draft, {"source.md": PHRASE}, min_match=12
        )
        self.assertEqual(result_not_enough["count"], 0)
        self.assertTrue(result_not_enough["passed"])

        shorter_k = " ".join(parts[:6])
        short_draft = "Intro words here. " + shorter_k + " ending words follow."
        result_other_params = similarity.check_overlap(
            short_draft,
            {"source.md": PHRASE},
            shingle_size=4,
            window=3,
            min_match=6,
        )
        self.assertEqual(result_other_params["count"], 1, result_other_params)
        self.assertEqual(result_other_params["matches"][0]["text"], shorter_k)

    def test_token_normalization_preserves_original_text(self):
        draft = (
            "Earlier note. The caf\u00e9\u2019s financial report shows "
            "1,000,000 users in well\u2013known markets during 2024."
        )
        source = (
            "The cafe\u0301's financial report shows 1000000 users in "
            "well-known markets during 2024."
        )
        result = similarity.check_overlap(draft, [{"name": "source.txt", "text": source}])
        self.assertEqual(result["count"], 1, result)
        match = result["matches"][0]
        self.assertIn("caf\u00e9\u2019s", match["text"])
        self.assertIn("well\u2013known", match["text"])
        self.assertIn("1,000,000", match["text"])
        self.assertEqual(match["char_start"], draft.index("The caf"))
        self.assertEqual(match["char_end"], match["char_start"] + len(match["text"]))
        self.assertEqual(match["sources"][0]["label"], "source.txt")

    def test_multi_source_identical_span_merges_and_sorts_sources(self):
        draft = self.copied_draft()
        sources = {"zeta.md": PHRASE, "alpha.md": PHRASE}
        result = similarity.check_overlap(draft, sources)
        self.assertEqual(result["count"], 1, result)
        labels = [entry["label"] for entry in result["matches"][0]["sources"]]
        self.assertEqual(labels, ["alpha.md", "zeta.md"])
        self.assertEqual(result["summary"]["sources_matched"], 2)
        self.assertEqual(result["summary"]["matched_draft_words"], len(PHRASE_WORDS))
        self.assertEqual(result, similarity.check_overlap(draft, sources))

        listed = similarity.check_overlap(
            draft,
            [{"name": "zeta.md", "text": PHRASE}, {"name": "alpha.md", "text": PHRASE}],
        )
        self.assertEqual(listed["matches"][0]["sources"][0]["label"], "alpha.md")
        self.assertEqual(listed["matches"][0]["sources"][1]["label"], "zeta.md")

    def test_partial_non_contained_overlaps_stay_separate(self):
        draft = " ".join(UNIQUE_WORDS)
        source_a = " ".join(UNIQUE_WORDS[0:12]) + " extra context words follow."
        source_b = "different preface words here " + " ".join(UNIQUE_WORDS[8:20])
        result = similarity.check_overlap(
            draft, {"a.md": source_a, "b.md": source_b}
        )
        self.assertEqual(result["count"], 2, result)
        spans = sorted(
            (match["char_start"], match["char_end"]) for match in result["matches"]
        )
        expected = sorted(
            [
                (
                    draft.index(UNIQUE_WORDS[0]),
                    draft.index(UNIQUE_WORDS[11]) + len(UNIQUE_WORDS[11]),
                ),
                (
                    draft.index(UNIQUE_WORDS[8]),
                    draft.index(UNIQUE_WORDS[19]) + len(UNIQUE_WORDS[19]),
                ),
            ]
        )
        self.assertEqual(spans, sorted(expected))
        labels = [match["sources"][0]["label"] for match in result["matches"]]
        self.assertEqual(labels, ["a.md", "b.md"])

    def test_quotes_code_blockquotes_and_references_are_excluded(self):
        draft = (
            'He wrote "' + PHRASE + '".\n\n'
            "\u201c" + PHRASE + "\u201d\n\n"
            "> " + PHRASE + "\n\n"
            "```\n" + PHRASE + "\n```\n\n"
            "    " + PHRASE + "\n\n"
            "`" + PHRASE + "`\n\n"
            "References\n\n" + PHRASE + "\n"
        )
        result = similarity.check_overlap(draft, {"source.md": PHRASE})
        self.assertEqual(result["count"], 0, result)
        excluded = result["excluded"]
        self.assertGreaterEqual(excluded["quote_spans"], 2)
        self.assertGreaterEqual(excluded["blockquote_lines"], 1)
        self.assertGreaterEqual(excluded["code_blocks"], 3)
        self.assertTrue(excluded["reference_section"])

    def test_unclosed_quote_does_not_mask_rest_of_paragraph(self):
        draft = 'He said "unfinished wording and then ' + PHRASE + " continues."
        result = similarity.check_overlap(draft, {"source.md": PHRASE})
        self.assertEqual(result["count"], 1, result)
        self.assertEqual(result["matches"][0]["text"], PHRASE)
        self.assertEqual(result["excluded"]["quote_spans"], 0)

    def test_source_quotes_are_not_masked(self):
        source = 'The guide states, "' + PHRASE + '" in chapter two.'
        draft = "Original lead in. " + PHRASE + " Then writer adds commentary."
        result = similarity.check_overlap(draft, {"guide.md": source})
        self.assertEqual(result["count"], 1, result)
        self.assertEqual(result["matches"][0]["text"], PHRASE)

    def test_source_code_and_references_are_excluded(self):
        draft = self.copied_draft()
        source_code = "Intro.\n\n```\n" + PHRASE + "\n```\n"
        result_code = similarity.check_overlap(draft, {"code.md": source_code})
        self.assertEqual(result_code["count"], 0)
        source_refs = "Intro.\n\nReferences\n\n" + PHRASE + "\n"
        result_refs = similarity.check_overlap(draft, {"refs.md": source_refs})
        self.assertEqual(result_refs["count"], 0)

    def test_citation_boundaries_do_not_bridge_tokens(self):
        parts = PHRASE_WORDS
        self.assertEqual(len(parts), 12)
        boundaries = [
            "(Smith, 2020)",
            "Smith (2020)",
            "[1]",
            "[2, 3]",
            "10.1234/abcd.5678",
            "https://example.invalid/library/page",
            "[CITATION NEEDED: source]",
        ]
        source = " ".join(parts)
        for boundary in boundaries:
            with self.subTest(boundary=boundary):
                draft = (
                    " ".join(parts[:5])
                    + " "
                    + boundary
                    + " "
                    + " ".join(parts[5:])
                )
                result = similarity.check_overlap(draft, {"source.md": source})
                self.assertEqual(result["count"], 0, (boundary, result["matches"]))
        # The same text without a citation boundary does match.
        result = similarity.check_overlap(" ".join(parts), {"source.md": source})
        self.assertEqual(result["count"], 1)

    def test_offsets_lines_and_multiline_matches(self):
        first = "First line with ordinary words here."
        second = "Second line with ordinary words here."
        third = "Third line includes " + PHRASE + " for review."
        draft = first + "\n" + second + "\n\n" + third
        source = "Source lead words. " + PHRASE + " tail words."
        result = similarity.check_overlap(draft, {"source.md": source})
        self.assertEqual(result["count"], 1, result)
        match = result["matches"][0]
        start = draft.index(PHRASE)
        self.assertEqual(match["char_start"], start)
        self.assertEqual(match["char_end"], start + len(PHRASE))
        self.assertEqual(match["line"], 4)
        self.assertEqual(match["end_line"], 4)
        self.assertEqual(match["words"], len(PHRASE_WORDS))
        self.assertEqual(match["content_words"], 10)
        self.assertEqual(match["text"], PHRASE)
        self.assertEqual(match["snippet"], PHRASE)
        source_entry = match["sources"][0]
        self.assertEqual(source_entry["char_start"], source.index(PHRASE))
        self.assertEqual(
            source_entry["char_end"], source.index(PHRASE) + len(PHRASE)
        )
        self.assertEqual(source_entry["line"], 1)
        self.assertEqual(source_entry["words"], len(PHRASE_WORDS))

        parts = PHRASE_WORDS
        multiline = (
            "Lead words before.\n"
            + " ".join(parts[:6])
            + "\n"
            + " ".join(parts[6:])
            + " trailing words."
        )
        result_ml = similarity.check_overlap(multiline, {"source.md": PHRASE})
        self.assertEqual(result_ml["count"], 1, result_ml)
        ml_match = result_ml["matches"][0]
        self.assertEqual(ml_match["line"], 2)
        self.assertEqual(ml_match["end_line"], 3)
        self.assertIn("\n", ml_match["text"])
        self.assertEqual(ml_match["snippet"], PHRASE)

    def test_empty_sources_and_no_match_warnings(self):
        result = similarity.check_overlap("Some ordinary draft words here.", {})
        self.assertEqual(result["count"], 0)
        self.assertTrue(result["passed"])
        self.assertEqual(result["summary"]["sources_checked"], 0)
        joined = " ".join(result["warnings"]).lower()
        self.assertIn("offline", joined)
        self.assertIn("not proof of originality", joined)
        self.assertIn("no sources", joined)

    def test_determinism_repeated_calls(self):
        draft = self.copied_draft()
        sources = {"b.md": PHRASE, "a.md": PHRASE}
        first = similarity.check_overlap(draft, sources)
        second = similarity.check_overlap(draft, sources)
        self.assertEqual(first, second)


class SimilarityBoundsTests(SimilarityTestBase):
    def test_pdf_magic_is_rejected_with_actionable_message(self):
        with self.assertRaises(ValueError) as ctx:
            similarity.check_overlap("%PDF-1.7 fake pdf bytes", {"source.md": PHRASE})
        message = str(ctx.exception)
        self.assertIn("PDF", message)
        self.assertIn("Convert", message)
        with self.assertRaises(ValueError) as ctx:
            similarity.check_overlap(self.copied_draft(), {"bad.pdf": "%PDF-1.4 data"})
        self.assertIn("source 'bad.pdf'", str(ctx.exception))

    def test_input_size_and_source_count_limits(self):
        too_big = "x" * (similarity.MAX_INPUT_BYTES + 1)
        with self.assertRaises(ValueError):
            similarity.check_overlap(too_big, {"source.md": PHRASE})
        with self.assertRaises(ValueError):
            similarity.check_overlap(self.copied_draft(), {"big.md": too_big})
        sources = {f"s{idx}.md": "small text" for idx in range(similarity.MAX_SOURCES + 1)}
        with self.assertRaises(ValueError) as ctx:
            similarity.check_overlap("small draft", sources)
        self.assertIn("200", str(ctx.exception))

    def test_patched_resource_limits_raise_or_truncate(self):
        with mock.patch.object(similarity, "MAX_TOTAL_SOURCE_BYTES", 20):
            with self.assertRaises(ValueError) as ctx:
                similarity.check_overlap(self.copied_draft(), {"s.md": PHRASE})
            self.assertIn("total source size", str(ctx.exception))

        with mock.patch.object(similarity, "MAX_TOTAL_TOKENS", 5):
            with self.assertRaises(ValueError) as ctx:
                similarity.check_overlap(
                    "one two three four five six", {"s.md": "one two three"}
                )
            self.assertIn("token count", str(ctx.exception))

        with mock.patch.object(similarity, "CANDIDATE_BUDGET", 1):
            with self.assertRaises(ValueError) as ctx:
                similarity.check_overlap(self.copied_draft(), {"s.md": PHRASE})
            self.assertIn("candidate comparison budget", str(ctx.exception))

        other12 = " ".join(UNIQUE_WORDS[12:24])
        draft = PHRASE + " entirely different separator words here " + other12
        source = PHRASE + " appendix alpha beta gamma delta epsilon zeta " + other12
        with mock.patch.object(similarity, "MAX_FINDINGS", 1):
            result = similarity.check_overlap(draft, {"s.md": source})
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["summary"]["matches"], 1)
        self.assertIn(
            "cap", " ".join(result["warnings"]).lower()
        )


class QueryPackTests(unittest.TestCase):
    DRAFT = (
        "# Heading With Rare Words Here\n\n"
        "The opening paragraph explains how coastal orchard keepers measured "
        "winter fog patterns across three islands in 2024. The second sentence "
        "in the same paragraph adds details about lantern maintenance and wind "
        "readings during storms.\n\n"
        "> Blockquote copied line that should never appear in any query pack output.\n\n"
        "| Metric | Value |\n| --- | --- |\n| Fog days | 42 |\n\n"
        '"Quoted passage should never appear in a query pack output at all."\n\n'
        "Inline citation sentence discusses results (Smith, 2020) and continues "
        "with enough words to be eligible for a query window today.\n\n"
        "```text\ncode block words should never appear in any query pack output\n```\n\n"
        "    indented code words should never appear in any query pack output\n\n"
        "## References\n\n"
        "References entry words should never appear in any query pack output either.\n"
    )

    def test_query_pack_fields_bounds_offsets_and_exclusions(self):
        draft = self.DRAFT
        result = similarity.build_query_pack(draft, limit=10, min_words=8, max_words=12)
        self.assertEqual(result["tool"], "humanise_query_pack")
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["params"]["ranking"], "heuristic_v1")
        self.assertGreater(result["count"], 0)
        self.assertLessEqual(result["count"], 10)
        self.assertEqual(result["count"], len(result["queries"]))
        queries = result["queries"]
        forbidden = [
            "heading",
            "blockquote",
            "quoted passage",
            "code block words",
            "indented code",
            "references entry",
            "fog days",
            "smith",
            "metric",
            "#",
            "|",
            "```",
        ]
        for index, item in enumerate(queries, 1):
            self.assertEqual(item["rank"], index)
            self.assertGreaterEqual(item["words"], 8)
            self.assertLessEqual(item["words"], 12)
            self.assertEqual(
                len(similarity.TOKEN_RE.findall(item["query"])), item["words"]
            )
            self.assertEqual(item["quoted_query"], '"' + item["query"] + '"')
            self.assertEqual(
                draft[item["char_start"] : item["char_end"]], item["query"]
            )
            self.assertEqual(
                draft[: item["char_start"]].count("\n") + 1, item["line"]
            )
            self.assertEqual(
                draft[: item["char_end"]].count("\n") + 1, item["end_line"]
            )
            self.assertIn(item["query"], item["context"])
            self.assertIsInstance(item["priority_score"], float)
            self.assertEqual(
                set(item["signals"]),
                {"distinctive_words", "rare_words", "claim_cue", "paragraph_lead"},
            )
            self.assertNotIn(". ", item["query"])
            self.assertNotIn('"', item["query"])
            self.assertNotIn("\u201c", item["query"])
            lowered = item["query"].lower()
            for bad in forbidden:
                self.assertNotIn(bad, lowered)
        warnings = " ".join(result["warnings"]).lower()
        self.assertIn("no network", warnings)
        self.assertIn("incomplete", warnings)
        self.assertIn("common phrase", warnings)
        self.assertIn("own earlier work", warnings)

    def test_query_pack_custom_bounds_and_invalid_params(self):
        result = similarity.build_query_pack(
            self.DRAFT, limit=4, min_words=5, max_words=7
        )
        self.assertGreater(result["count"], 0)
        for item in result["queries"]:
            self.assertGreaterEqual(item["words"], 5)
            self.assertLessEqual(item["words"], 7)
        self.assertEqual(
            result, similarity.build_query_pack(self.DRAFT, limit=4, min_words=5, max_words=7)
        )
        with self.assertRaises(ValueError):
            similarity.build_query_pack("some text", min_words=9, max_words=8)
        with self.assertRaises(ValueError):
            similarity.build_query_pack("some text", limit=-1)

    def test_query_pack_dedupe_and_repeat_sentences(self):
        repeated = (
            "Coastal orchard keepers measured winter fog patterns across three "
            "windswept islands in 2024."
        )
        other = (
            "Regional archivists catalogued fragile shipping ledgers inside cool "
            "stone warehouses during October."
        )
        one = similarity.build_query_pack(repeated + "\n\n" + other, limit=12)
        three = similarity.build_query_pack(
            repeated + "\n\n" + repeated + "\n\n" + repeated + "\n\n" + other,
            limit=12,
        )
        self.assertGreater(one["count"], 0)
        self.assertEqual(one["count"], three["count"])
        self.assertEqual(
            [item["query"] for item in one["queries"]],
            [item["query"] for item in three["queries"]],
        )
        for result in (one, three):
            queries = result["queries"]
            for i in range(len(queries)):
                for j in range(i + 1, len(queries)):
                    keys_a = tuple(
                        similarity.normalize_token(t)
                        for t in similarity.TOKEN_RE.findall(queries[i]["query"])
                    )
                    keys_b = tuple(
                        similarity.normalize_token(t)
                        for t in similarity.TOKEN_RE.findall(queries[j]["query"])
                    )
                    self.assertFalse(
                        similarity._queries_duplicate(keys_a, keys_b),
                        (queries[i]["query"], queries[j]["query"]),
                    )

    def test_query_pack_ranking_signals(self):
        draft = (
            "McKinsey 2024 analysis demonstrates that European manufacturers cut "
            "logistics spending by 18 percent after automation."
        )
        result = similarity.build_query_pack(draft, limit=5, min_words=8, max_words=12)
        self.assertGreater(result["count"], 0)
        self.assertTrue(
            any(
                item["signals"]["paragraph_lead"]
                and item["signals"]["claim_cue"] >= 1
                and item["signals"]["rare_words"] >= 2
                for item in result["queries"]
            ),
            result["queries"],
        )
        scores = [item["priority_score"] for item in result["queries"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_query_pack_empty_body_still_warns(self):
        result = similarity.build_query_pack("# Only A Heading\n\n## References\n\nText")
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["queries"], [])
        self.assertIn("no network", " ".join(result["warnings"]).lower())

    def test_query_pack_rejects_pdf_and_huge_draft(self):
        with self.assertRaises(ValueError) as ctx:
            similarity.build_query_pack("%PDF-1.5 data")
        self.assertIn("PDF", str(ctx.exception))
        with self.assertRaises(ValueError):
            similarity.build_query_pack("word " * (similarity.MAX_INPUT_BYTES // 4))


class WebIngestTests(unittest.TestCase):
    def sample_findings(self):
        return [
            {
                "query": '"coastal orchard keepers"',
                "url": "https://example.invalid/a",
                "title": "Field guide",
                "accessed": "2026-12-23",
                "snippet": '"Coastal orchard keepers measured winter fog"',
                "classification": "verbatim_match",
                "line": 4,
            },
            {
                "query": "lantern maintenance",
                "url": "https://example.invalid/b",
                "classification": "verbatim_match",
                "snippet": "lantern maintenance and wind readings",
                "line": 5,
            },
            {
                "query": "fog patterns",
                "url": "",
                "classification": "paraphrase_suspicion",
                "snippet": "fog patterns across islands",
                "note": "similar structure",
            },
            {
                "query": "the orchards",
                "url": None,
                "classification": "common_phrase",
            },
            {
                "query": "unique phrase xyz",
                "url": "https://example.invalid/c",
                "classification": "no_hit",
            },
        ]

    def test_ingest_mapping_fields_and_warnings(self):
        result = similarity.ingest_web_findings(
            self.sample_findings(), draft_name="essay.md"
        )
        self.assertEqual(result["tool"], "humanise_web_ingest")
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["draft"], "essay.md")
        self.assertEqual(result["count"], 5)
        findings = result["findings"]
        expected_keys = {
            "category",
            "kind",
            "classification",
            "query",
            "url",
            "title",
            "accessed",
            "snippet",
            "line",
            "message",
            "suggested_action",
        }
        for finding in findings:
            self.assertTrue(expected_keys.issubset(set(finding)))

        quoted, unquoted, paraphrase, common, no_hit = findings
        self.assertEqual(quoted["category"], "F")
        self.assertEqual(quoted["kind"], "finding")
        self.assertEqual(quoted["suggested_action"], "quote+cite")
        self.assertEqual(quoted["url"], "https://example.invalid/a")
        self.assertEqual(quoted["title"], "Field guide")
        self.assertEqual(quoted["accessed"], "2026-12-23")
        self.assertEqual(quoted["line"], 4)
        self.assertTrue(quoted["message"])

        self.assertEqual(unquoted["category"], "G")
        self.assertEqual(unquoted["kind"], "finding")
        self.assertEqual(unquoted["classification"], "verbatim_match")
        self.assertEqual(unquoted["suggested_action"], "quote+cite")

        self.assertEqual(paraphrase["category"], "G")
        self.assertEqual(paraphrase["kind"], "finding")
        self.assertEqual(paraphrase["suggested_action"], "rewrite+cite")
        self.assertIsNone(paraphrase["url"])
        self.assertEqual(paraphrase["note"], "similar structure")

        self.assertIsNone(common["category"])
        self.assertEqual(common["kind"], "info")
        self.assertEqual(common["suggested_action"], "review")
        self.assertIsNone(no_hit["category"])
        self.assertEqual(no_hit["kind"], "info")
        self.assertIsNone(no_hit["suggested_action"])

        warnings = " ".join(result["warnings"]).lower()
        self.assertIn("unverified", warnings)
        self.assertIn("did not search the web", warnings)
        self.assertIn("plagiarism-free", warnings)

    def test_ingest_url_validation(self):
        ok = similarity.ingest_web_findings(
            [
                {
                    "query": "q",
                    "url": "ht" + "tp://example.invalid/ok",
                    "classification": "no_hit",
                }
            ]
        )
        self.assertEqual(ok["findings"][0]["url"], "ht" + "tp://example.invalid/ok")
        bad_urls = [
            "ftp://example.invalid/x",
            "javascript:alert(1)",
            "example.invalid/no-scheme",
            "https://example.invalid/a b",
            "https://",
        ]
        for url in bad_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    similarity.ingest_web_findings(
                        [{"query": "q", "url": url, "classification": "no_hit"}]
                    )

    def test_ingest_validation_errors(self):
        with self.assertRaises(ValueError):
            similarity.ingest_web_findings({"not": "a list"})
        with self.assertRaises(ValueError):
            similarity.ingest_web_findings([{"query": "q", "classification": "other"}])
        with self.assertRaises(ValueError):
            similarity.ingest_web_findings([{"classification": "no_hit"}])
        with self.assertRaises(ValueError):
            similarity.ingest_web_findings(
                [{"query": "q", "classification": "no_hit", "line": 0}]
            )
        with self.assertRaises(ValueError):
            similarity.ingest_web_findings(
                [{"query": "q", "classification": "no_hit", "line": True}]
            )
        with self.assertRaises(ValueError):
            similarity.ingest_web_findings(
                [{"query": "q", "classification": "no_hit", "snippet": 3}]
            )
        with self.assertRaises(ValueError):
            similarity.ingest_web_findings([{"query": "q", "classification": "no_hit"}], draft_name=" ")

    def test_render_ingest_text_and_docx_comments(self):
        result = similarity.ingest_web_findings(
            self.sample_findings(), draft_name="essay.md"
        )
        text = similarity.render_ingest_text(result)
        self.assertIn("Humanise web findings ingest", text)
        self.assertIn("essay.md", text)
        self.assertIn("Category F", text)
        self.assertIn("coastal orchard keepers", text)
        self.assertIn("https://example.invalid/a", text)
        self.assertIn("unverified", text.lower())
        self.assertNotIn("\u2014", text)

        comments = similarity.comments_for_docx(result)
        self.assertEqual(len(comments), 3)
        categories = [comment["category"] for comment in comments]
        self.assertEqual(categories, ["F", "G", "G"])
        first = comments[0]
        self.assertEqual(first["marker"], "[WEB F: verbatim_match]")
        self.assertEqual(first["kind"], "web_verbatim_match")
        self.assertIn("Agent supplied and unverified.", first["text"])
        self.assertEqual(first["paragraph"], 4)
        self.assertEqual(first["paragraph_index"], 3)
        self.assertIn("https://example.invalid/a", first["text"])
        last = comments[-1]
        self.assertEqual(last["kind"], "web_paraphrase_suspicion")
        self.assertIsNone(last["paragraph"])
        self.assertNotIn("paragraph_index", last)
        with self.assertRaises(ValueError):
            similarity.comments_for_docx("not a result")


class CliTests(unittest.TestCase):
    def run_main(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                code = similarity.main(argv)
            except SystemExit as exc:
                code = exc.code
        return code, stdout.getvalue(), stderr.getvalue()

    def write_files(self, directory: Path):
        draft = directory / "draft.md"
        source = directory / "source.md"
        draft.write_text(
            "Opening context words here. " + PHRASE + " Closing words there.",
            encoding="utf-8",
        )
        source.write_text("Lead in. " + PHRASE + " Tail out.", encoding="utf-8")
        clean_draft = directory / "clean.md"
        clean_draft.write_text("# Heading Only\n\n## References\n\nText\n", encoding="utf-8")
        pdf = directory / "paper.pdf"
        pdf.write_bytes(b"%PDF-1.7 fake\n")
        findings = directory / "findings.json"
        findings.write_text(
            json.dumps(
                [
                    {
                        "query": "coastal orchard keepers",
                        "url": "https://example.invalid/a",
                        "classification": "verbatim_match",
                        "snippet": "coastal orchard keepers measured fog",
                        "line": 2,
                    },
                    {
                        "query": "other phrase",
                        "url": None,
                        "classification": "no_hit",
                    },
                ]
            ),
            encoding="utf-8",
        )
        bad_findings = directory / "bad_findings.json"
        bad_findings.write_text(
            json.dumps(
                [{"query": "q", "url": "ftp://example.invalid/x", "classification": "no_hit"}]
            ),
            encoding="utf-8",
        )
        bad_json = directory / "bad.json"
        bad_json.write_text("{not json", encoding="utf-8")
        return {
            "draft": draft,
            "source": source,
            "clean": clean_draft,
            "pdf": pdf,
            "findings": findings,
            "bad_findings": bad_findings,
            "bad_json": bad_json,
        }

    def test_cli_match_formats_and_fail_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = self.write_files(Path(tmp))
            code, out, err = self.run_main(
                [
                    "match",
                    "--draft",
                    str(files["draft"]),
                    "--source",
                    str(files["source"]),
                    "--format",
                    "json",
                ]
            )
            self.assertEqual(code, 0, err)
            data = json.loads(out)
            self.assertEqual(data["tool"], "humanise_similarity")
            self.assertEqual(data["draft"]["label"], "draft.md")
            self.assertEqual(data["sources"][0]["label"], "source.md")
            self.assertEqual(data["count"], 1)

            code, out, err = self.run_main(
                [
                    "match",
                    "--draft",
                    str(files["draft"]),
                    "--source",
                    str(files["source"]),
                    "--fail-on-matches",
                    "--format",
                    "json",
                ]
            )
            self.assertEqual(code, 1, err)
            self.assertEqual(json.loads(out)["count"], 1)

            code, out, err = self.run_main(
                [
                    "match",
                    "--draft",
                    str(files["draft"]),
                    "--source",
                    str(files["source"]),
                ]
            )
            self.assertEqual(code, 0, err)
            self.assertIn("Humanise offline similarity pre-check", out)
            self.assertIn("Match 1", out)
            self.assertIn("not proof of originality", out)

            code, out, err = self.run_main(
                ["match", "--draft", str(files["draft"]), "--source", str(files["clean"])]
            )
            self.assertEqual(code, 0, err)
            self.assertIn("No matches found", out)

    def test_cli_match_errors_return_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = self.write_files(Path(tmp))
            code, _out, err = self.run_main(
                ["match", "--draft", str(Path(tmp) / "missing.md"), "--source", str(files["source"])]
            )
            self.assertEqual(code, 2)
            self.assertIn("error", err.lower())

            code, _out, err = self.run_main(
                ["match", "--draft", str(files["pdf"]), "--source", str(files["source"])]
            )
            self.assertEqual(code, 2)
            self.assertIn("PDF", err)

            code, _out, _err = self.run_main(["match", "--draft", str(files["draft"])])
            self.assertEqual(code, 2)

    def test_cli_query_pack_formats_and_fail_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = self.write_files(Path(tmp))
            code, out, err = self.run_main(
                [
                    "query-pack",
                    "--draft",
                    str(files["draft"]),
                    "--limit",
                    "3",
                    "--min-words",
                    "6",
                    "--max-words",
                    "9",
                    "--format",
                    "json",
                ]
            )
            self.assertEqual(code, 0, err)
            data = json.loads(out)
            self.assertEqual(data["tool"], "humanise_query_pack")
            self.assertEqual(data["draft"]["label"], "draft.md")
            self.assertLessEqual(data["count"], 3)
            for item in data["queries"]:
                self.assertGreaterEqual(item["words"], 6)
                self.assertLessEqual(item["words"], 9)

            code, out, err = self.run_main(
                ["query-pack", "--draft", str(files["draft"])]
            )
            self.assertEqual(code, 0, err)
            self.assertIn("Humanise offline search query pack", out)
            self.assertIn("Warnings:", out)

            code, out, err = self.run_main(
                [
                    "query-pack",
                    "--draft",
                    str(files["clean"]),
                    "--fail-on-empty",
                    "--format",
                    "json",
                ]
            )
            self.assertEqual(code, 1, err)
            self.assertEqual(json.loads(out)["count"], 0)

            code, _out, err = self.run_main(
                [
                    "query-pack",
                    "--draft",
                    str(files["draft"]),
                    "--min-words",
                    "9",
                    "--max-words",
                    "8",
                ]
            )
            self.assertEqual(code, 2)
            self.assertIn("error", err.lower())

    def test_cli_ingest_formats_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = self.write_files(Path(tmp))
            code, out, err = self.run_main(
                [
                    "ingest",
                    "--findings",
                    str(files["findings"]),
                    "--draft-name",
                    "essay.md",
                    "--format",
                    "json",
                ]
            )
            self.assertEqual(code, 0, err)
            data = json.loads(out)
            self.assertEqual(data["tool"], "humanise_web_ingest")
            self.assertEqual(data["draft"], "essay.md")
            self.assertEqual(data["count"], 2)
            self.assertEqual(data["findings"][0]["category"], "G")

            code, out, err = self.run_main(
                ["ingest", "--findings", str(files["findings"])]
            )
            self.assertEqual(code, 0, err)
            self.assertIn("Humanise web findings ingest", out)
            self.assertIn("Category G", out)

            code, _out, err = self.run_main(
                ["ingest", "--findings", str(files["bad_findings"])]
            )
            self.assertEqual(code, 2)
            self.assertIn("error", err.lower())

            code, _out, err = self.run_main(
                ["ingest", "--findings", str(files["bad_json"])]
            )
            self.assertEqual(code, 2)
            self.assertIn("JSON", err)

    def test_cli_no_args_returns_usage_error(self):
        code, _out, _err = self.run_main([])
        self.assertEqual(code, 2)


class ModuleContractTests(unittest.TestCase):
    def test_module_is_offline_and_has_no_em_dash(self):
        source = SIM_PATH.read_text(encoding="utf-8")
        self.assertIn("from __future__ import annotations", source)
        self.assertNotIn("\u2014", source)
        self.assertNotIn("http://", source)
        self.assertNotIn("splitlines", source)
        self.assertNotIn("subprocess", source)
        self.assertNotIn("importlib", source)
        self.assertNotIn("eval(", source)
        self.assertNotIn("exec(", source)
        forbidden_imports = re.compile(
            r"^\s*(?:import|from)\s+(?:urllib|http|socket|subprocess|importlib|requests)\b",
            re.MULTILINE,
        )
        self.assertIsNone(forbidden_imports.search(source))

    def test_reference_doc_is_practical_and_offline(self):
        self.assertTrue(DOC_PATH.is_file())
        text = DOC_PATH.read_text(encoding="utf-8")
        self.assertNotIn("\u2014", text)
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)
        lowered = text.lower()
        for phrase in ("offline", "query-pack", "ingest", "match", "limit"):
            self.assertIn(phrase, lowered)
        for phrase in ("verbatim_match", "paraphrase_suspicion", "common_phrase", "no_hit"):
            self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
