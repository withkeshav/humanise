import importlib.util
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

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "humanise"
LINT_PATH = SKILL_DIR / "scripts" / "lint.py"
INSTALL_PATH = ROOT / "scripts" / "install.py"
FIXTURES = ROOT / "tests" / "fixtures"

sys.dont_write_bytecode = True  # keep __pycache__ out of the skill folder

spec = importlib.util.spec_from_file_location("humanise_lint", LINT_PATH)
lint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint)

install_spec = importlib.util.spec_from_file_location("humanise_install", INSTALL_PATH)
installer = importlib.util.module_from_spec(install_spec)
install_spec.loader.exec_module(installer)


def run_lint(*args: str) -> subprocess.CompletedProcess:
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


class SkillPackage(unittest.TestCase):
    def setUp(self):
        self.skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")

    def test_frontmatter_is_valid_for_portable_skills(self):
        self.assertTrue(self.skill_text.startswith("---\n"))
        frontmatter = self.skill_text.split("---", 2)[1]
        name = re.search(r"^name:\s*(\S+)\s*$", frontmatter, re.M)
        self.assertIsNotNone(name)
        self.assertEqual(name.group(1), "humanise")
        self.assertEqual(SKILL_DIR.name, name.group(1))
        self.assertRegex(name.group(1), r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        desc = re.search(r"^description:\s*(.+)$", frontmatter, re.M)
        self.assertIsNotNone(desc)
        self.assertLessEqual(
            len(desc.group(1)),
            500,
            "keep the description at 500 characters or fewer so Claude Desktop converted uploads do not truncate it",
        )
        self.assertLessEqual(len(desc.group(1)), 1024)
        self.assertIn("humanise", desc.group(1).lower())
        self.assertNotIn("humanize", desc.group(1).lower())
        self.assertIn("writing and language voice", desc.group(1).lower())
        self.assertIn("not audio or speech", desc.group(1).lower())
        self.assertIn("Keshav Maheshwari", desc.group(1))
        self.assertIn("withkeshav.com", desc.group(1))
        self.assertIn("x.com/withkeshav", desc.group(1))

    def test_skill_body_is_concise(self):
        self.assertLess(len(self.skill_text.splitlines()), 500)
        body = re.sub(r"^---\n.*?\n---\n", "", self.skill_text, count=1, flags=re.S)
        self.assertLessEqual(len(body.encode("utf-8")), 23_500, "keep the body under the 23.5 KB budget, leaving a 500-byte margin below Antigravity's 24 KB preload limit")

    def test_license_metadata_and_commands(self):
        frontmatter = self.skill_text.split("---", 2)[1]
        self.assertRegex(frontmatter, r"(?m)^license: MIT$")
        self.assertIn("website: https://www.withkeshav.com", frontmatter)
        self.assertIn("twitter: https://x.com/withkeshav", frontmatter)
        self.assertIn("| `init` |", self.skill_text)
        self.assertIn("| `voice` |", self.skill_text)
        self.assertIn("| `checklist` |", self.skill_text)
        self.assertIn("`VOICE.md`", self.skill_text)
        self.assertIn("### 1. Read and plan", self.skill_text)
        self.assertIn("## Commands and modes", self.skill_text)
        self.assertIn("## Specialists", self.skill_text)
        self.assertIn("references/triage.md", self.skill_text)
        self.assertIn("references/specialists/legal-writing.md", self.skill_text)
        self.assertIn("references/specialists/finance-writing.md", self.skill_text)
        self.assertIn("never change the soul of the writing", self.skill_text.lower())
        self.assertIn("meaning lock", self.skill_text.lower())

    def test_referenced_files_exist(self):
        refs = set(re.findall(r"`((?:references|assets|scripts)/[A-Za-z0-9_.\-/]+)`", self.skill_text))
        self.assertGreaterEqual(len(refs), 6, refs)
        for ref in refs:
            target = SKILL_DIR / ref
            self.assertTrue(target.is_file() or target.is_dir(), f"missing referenced file: {ref}")

    def test_catalogue_has_36_numbered_patterns(self):
        text = (SKILL_DIR / "references" / "patterns.md").read_text(encoding="utf-8")
        numbers = [int(n) for n in re.findall(r"^### (\d+)\. ", text, re.M)]
        self.assertEqual(numbers, list(range(1, 37)))

    def test_no_em_dashes_in_skill_prose(self):
        # patterns.md deliberately shows one em dash as the "before" example for pattern 30.
        for rel in [
            "SKILL.md",
            "references/integrity-audit.md",
            "references/research.md",
            "references/submit-checklist.md",
            "references/triage.md",
            "assets/voice-profile-template.md",
        ]:
            text = (SKILL_DIR / rel).read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash found in {rel}")
        for path in sorted((SKILL_DIR / "references" / "specialists").glob("*.md")):
            self.assertNotIn("\u2014", path.read_text(encoding="utf-8"), f"em dash found in {path.name}")

    def test_specialist_playbooks_exist(self):
        expected = {
            "academic-writing", "social-media", "copywriting", "blog-website", "email-workplace",
            "fiction-narrative", "technical-docs", "voice-rhythm", "source-integrity",
            "legal-writing", "finance-writing",
        }
        found = {p.stem for p in (SKILL_DIR / "references" / "specialists").glob("*.md")}
        self.assertEqual(found, expected)
        self.assertEqual({s["id"] for s in installer.SPECIALISTS}, expected)
        for spec in installer.SPECIALISTS:
            playbook = (SKILL_DIR / "references" / "specialists" / f"{spec['id']}.md").read_text(encoding="utf-8")
            self.assertIn("## Subagent brief", playbook, spec["id"])
            self.assertNotIn("\u2014", playbook, spec["id"])

    def test_no_detector_promises(self):
        lowered = self.skill_text.lower()
        self.assertIn("does not evade ai detectors", lowered)
        self.assertIn("never describe output as", lowered)

    def test_rhythm_guidance_balances_variety_against_choppy_prose(self):
        lowered = self.skill_text.lower()
        self.assertIn("cue to inspect, not a quota", lowered)
        self.assertIn("never chop prose or force fragments", lowered)
        rhythm = (SKILL_DIR / "references" / "specialists" / "voice-rhythm.md").read_text(encoding="utf-8").lower()
        self.assertIn("cue to inspect, not an automatic fault", rhythm)
        self.assertIn("never chop prose into fragments", rhythm)
        patterns = (SKILL_DIR / "references" / "patterns.md").read_text(encoding="utf-8")
        self.assertIn("Uniformity there is clarity, not a tell.", patterns)
        academic = (SKILL_DIR / "references" / "specialists" / "academic-writing.md").read_text(encoding="utf-8")
        self.assertIn("do not chop prose or force fragments to break a run", academic)

    def test_optional_onboarding_and_provenance_rules(self):
        lowered = self.skill_text.lower()
        self.assertIn("never block help on voice setup", lowered)
        self.assertIn("run `/humanise init` when you want", lowered)
        self.assertIn("never strip provenance", lowered)
        self.assertIn("watermarks, content credentials, metadata", lowered)
        self.assertIn("writing voice skill", lowered)
        self.assertIn("voice here means writing voice and language voice", lowered)
        self.assertIn("does not mean audio, speech, or voice cloning", lowered)
        self.assertIn("does not disguise ai-written text", lowered)

    def test_research_covers_turnitin_and_other_detection_systems(self):
        research = (SKILL_DIR / "references" / "research.md").read_text(encoding="utf-8")
        for needle in (
            "Turnitin AI writing detection",
            "SynthID-Text",
            "Anthropic Claude text watermark",
            "textGrain",
            "Grok text watermark",
            "C2PA Content Credentials",
            "Hadra",
            "Article 50",
            "Never strip, hide, or alter watermarks",
        ):
            self.assertIn(needle, research)

    def test_openai_interface_metadata(self):
        text = (SKILL_DIR / "agents" / "openai.yaml").read_text(encoding="utf-8")
        self.assertIn('display_name: "Humanise"', text)
        self.assertIn("short_description:", text)
        self.assertIn("default_prompt:", text)
        self.assertIn("not audio", text.lower())
        self.assertNotIn("\u2014", text)

    def test_launch_version_is_0_1_3(self):
        frontmatter = self.skill_text.split("---", 2)[1]
        self.assertIn('version: "0.1.3"', frontmatter)
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["version"], "0.1.3")
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertRegex(citation, r"(?m)^version: 0\.1\.3$")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [0.1.3] - 2026-12-20", changelog)
        self.assertIn("## [0.1.2] - 2026-12-20", changelog)
        self.assertIn("## [0.1.1] - 2026-12-20", changelog)
        self.assertIn("## [0.1.0] - 2026-12-20", changelog)
        self.assertIn("[Unreleased]: https://github.com/withkeshav/humanise/compare/v0.1.3...HEAD", changelog)
        self.assertIn("[0.1.3]: https://github.com/withkeshav/humanise/releases/tag/v0.1.3", changelog)
        self.assertNotIn("## [1.0.0]", changelog)

    def test_repo_license_and_claude_plugin_manifests(self):
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Copyright (c) 2026 Keshav Maheshwari", license_text)
        self.assertEqual(license_text, (SKILL_DIR / "LICENSE").read_text(encoding="utf-8"))

        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "humanise")
        self.assertEqual(plugin["displayName"], "Humanise")
        self.assertEqual(plugin["license"], "MIT")
        self.assertEqual(plugin["repository"], "https://github.com/withkeshav/humanise")
        self.assertEqual(plugin["author"]["url"], "https://www.withkeshav.com")
        self.assertTrue((SKILL_DIR / "SKILL.md").is_file())
        icon_path = ROOT / ".claude-plugin" / "icon.png"
        self.assertTrue(icon_path.is_file(), "plugin icon.png is required to clear the validator icon warning")
        icon = icon_path.read_bytes()
        self.assertTrue(icon.startswith(b"\x89PNG\r\n\x1a\n"), "plugin icon must be a PNG")
        width, height = struct.unpack(">II", icon[16:24])
        self.assertEqual(width, height, "plugin icon must be square")
        self.assertGreaterEqual(width, 512)
        self.assertLessEqual(width, 2048)
        self.assertLess(len(icon), 2 * 1024 * 1024, "plugin icon must be under 2 MB")
        self.assertLessEqual(len(plugin["description"]), 500)
        self.assertIn("Keshav Maheshwari", plugin["description"])
        self.assertIn("Not for disguising AI-written text", plugin["description"])
        self.assertIn("not audio or speech", plugin["description"].lower())

        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(market["name"], "humanise")
        self.assertEqual(market["owner"]["name"], "Keshav Maheshwari")
        self.assertEqual(market["owner"]["url"], "https://www.withkeshav.com")
        self.assertLessEqual(len(market["description"]), 500)
        self.assertIn("Keshav Maheshwari", market["description"])
        self.assertIn("Not for disguising AI-written text", market["description"])
        self.assertEqual(len(market["plugins"]), 1)
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], "humanise")
        self.assertEqual(entry["source"], "./")
        self.assertLessEqual(len(entry["description"]), 500)
        self.assertIn("Keshav Maheshwari", entry["description"])
        self.assertIn("Not for disguising AI-written text", entry["description"])
        self.assertIn("not audio or speech", entry["description"].lower())
        self.assertTrue((ROOT / "skills" / "humanise" / "SKILL.md").is_file())

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        install = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        self.assertIn("github.com/withkeshav/humanise", readme)
        self.assertIn("npx skills add withkeshav/humanise", readme)
        self.assertIn("/plugin marketplace add withkeshav/humanise", readme)
        self.assertIn("/plugin install humanise --marketplace withkeshav/humanise", readme)
        self.assertIn("Add marketplace", readme)
        self.assertIn("Sync automatically", readme)
        self.assertIn("dist/humanise-plugin.zip", readme)
        self.assertIn("platforms/README.md", readme)
        self.assertIn("platforms/gemini-web-app/SKILL.md", readme)
        self.assertIn("platforms/grok-web-app/SKILL.md", readme)
        self.assertIn("platforms/claude-desktop/humanise-plugin.zip", readme)
        self.assertIn("gh skill install withkeshav/humanise", readme)
        self.assertIn("Add marketplace", install)
        self.assertIn("Sync automatically", install)
        self.assertIn("dist/humanise-plugin.zip", install)
        self.assertIn("platforms/README.md", install)
        self.assertIn("platforms/gemini-web-app/SKILL.md", install)
        self.assertIn("platforms/grok-web-app/SKILL.md", install)
        self.assertIn("platforms/claude-desktop/humanise-plugin.zip", install)
        self.assertIn("/plugin install humanise --marketplace withkeshav/humanise", install)
        for text in (readme, install):
            self.assertNotIn("platforms/gemini-cli", text)
            self.assertNotIn("platforms/github-copilot", text)
            self.assertNotIn("Gemini CLI", text)
            self.assertNotIn("GitHub Copilot", text)
        self.assertNotIn("You cannot install from a repo URL alone there", readme)
        self.assertNotIn("You cannot install from a repo URL alone there", install)
        self.assertIn("https://www.withkeshav.com", readme)
        self.assertIn("https://x.com/withkeshav", readme)
        self.assertNotIn("humanise-by-keshav", readme)
        self.assertNotIn("withkeshav/humanize", readme)
        self.assertNotIn("humanize", plugin["keywords"])
        self.assertNotIn("humanize", market["name"])
        self.assertNotIn("Licence not yet chosen", readme)


class Installer(unittest.TestCase):
    def test_install_to_target_and_build_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            target = tmp_path / "skills"
            zip_path = tmp_path / "dist" / "humanise.zip"
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--target", str(target), "--zip", str(zip_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            installed = target / "humanise"
            self.assertTrue((installed / "SKILL.md").is_file())
            self.assertTrue((installed / "references" / "patterns.md").is_file())
            self.assertTrue((installed / "scripts" / "lint.py").is_file())
            self.assertTrue((installed / "agents" / "openai.yaml").is_file())
            self.assertTrue((installed / "LICENSE").is_file())
            self.assertFalse(any("__pycache__" in str(p) for p in installed.rglob("*")))

            with zipfile.ZipFile(zip_path) as zf:
                infos = zf.infolist()
                names = zf.namelist()
            self.assertIn("humanise/SKILL.md", names)
            self.assertIn("humanise/references/patterns.md", names)
            self.assertIn("humanise/references/triage.md", names)
            self.assertIn("humanise/references/specialists/legal-writing.md", names)
            self.assertIn("humanise/references/specialists/finance-writing.md", names)
            self.assertIn("humanise/scripts/lint.py", names)
            self.assertIn("humanise/agents/openai.yaml", names)
            self.assertIn("humanise/agents/humanise_academic.toml", names)
            self.assertIn("humanise/agents/humanise_legal_writing.toml", names)
            self.assertIn("humanise/LICENSE", names)
            self.assertTrue(all(n.startswith("humanise/") for n in names), names)
            self.assertFalse(any("__pycache__" in n for n in names))
            relative_order = [n.split("/", 1)[1] for n in names]
            self.assertEqual(relative_order, sorted(relative_order), "ZIP entries sorted by POSIX path for cross-OS reproducibility")
            self.assertTrue(all(info.date_time == (2026, 1, 1, 0, 0, 0) for info in infos), "fixed ZIP timestamps")
            self.assertTrue(all(info.compress_type == zipfile.ZIP_STORED for info in infos), "stored ZIP for byte-identical rebuilds")

    def test_plugin_zip_has_authored_plugin_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            zip_path = tmp_path / "dist" / "humanise-plugin.zip"
            env = {**os.environ, "HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--plugin-zip", str(zip_path)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertFalse((tmp_path / ".agents").exists(), "--plugin-zip must not install into user folders")
            with zipfile.ZipFile(zip_path) as zf:
                infos = zf.infolist()
                names = zf.namelist()
                manifest = zf.read("humanise/.claude-plugin/plugin.json")
                icon = zf.read("humanise/.claude-plugin/icon.png")
                readme = zf.read("humanise/README.md")
                license_text = zf.read("humanise/LICENSE")
                skill_md = zf.read("humanise/skills/humanise/SKILL.md")

            self.assertTrue(all(n.startswith("humanise/") for n in names), names)
            required = {
                "humanise/.claude-plugin/plugin.json",
                "humanise/.claude-plugin/icon.png",
                "humanise/README.md",
                "humanise/LICENSE",
                "humanise/skills/humanise/SKILL.md",
                "humanise/skills/humanise/LICENSE",
                "humanise/skills/humanise/references/patterns.md",
                "humanise/skills/humanise/scripts/lint.py",
                "humanise/skills/humanise/agents/openai.yaml",
                "humanise/skills/humanise/agents/humanise_academic.toml",
                "humanise/agents/humanise-academic.md",
                "humanise/agents/humanise-voice-rhythm.md",
            }
            for name in sorted(required):
                self.assertIn(name, names)
            for forbidden in (
                "humanise/.claude-plugin/marketplace.json",
                "/tests/",
                "/dist/",
                "/.github/",
                "/.progress/",
                "AGENTS.md",
                "humanise-writing-and-integrity-protocol.pdf",
                "/scripts/install.py",
                "__pycache__",
            ):
                self.assertFalse(any(forbidden in n for n in names), f"{forbidden} must not be in the plugin ZIP")
            agent_files = [n for n in names if n.startswith("humanise/agents/") and n.endswith(".md")]
            self.assertEqual(len(agent_files), len(installer.SPECIALISTS))
            expected_skill_files = len([
                p for p in SKILL_DIR.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
            ])
            skill_files = [n for n in names if n.startswith("humanise/skills/humanise/")]
            self.assertEqual(len(skill_files), expected_skill_files)
            self.assertEqual(manifest, (ROOT / ".claude-plugin" / "plugin.json").read_bytes())
            self.assertEqual(icon, (ROOT / ".claude-plugin" / "icon.png").read_bytes())
            self.assertEqual(readme, (ROOT / "README.md").read_bytes())
            self.assertEqual(license_text, (ROOT / "LICENSE").read_bytes())
            self.assertEqual(skill_md, (SKILL_DIR / "SKILL.md").read_bytes())
            relative_order = [n.split("/", 1)[1] for n in names]
            self.assertEqual(relative_order, sorted(relative_order), "ZIP entries sorted by POSIX path for cross-OS reproducibility")
            self.assertTrue(all(info.date_time == (2026, 1, 1, 0, 0, 0) for info in infos), "fixed ZIP timestamps")
            self.assertTrue(all(info.compress_type == zipfile.ZIP_STORED for info in infos), "stored ZIP for byte-identical rebuilds")

    def test_platform_bundles_are_current_and_documented(self):
        platform_ids = [app_id for app_id, _ in installer.PLATFORM_LOCAL_DIRS] + list(installer.PLATFORM_WEB_APPS)
        index = (ROOT / "platforms" / "README.md").read_text(encoding="utf-8")
        for app_id in platform_ids + ["claude-desktop", "claude-duet"]:
            self.assertIn(app_id, index, f"missing {app_id} in platforms/README.md")
            readme = ROOT / "platforms" / app_id / "README.md"
            self.assertTrue(readme.is_file(), f"missing platform README for {app_id}")
            self.assertNotIn("\u2014", readme.read_text(encoding="utf-8"), f"em dash in {readme}")

        web_raw = (ROOT / "dist" / "gemini" / "humanise" / "SKILL.md").read_bytes()
        for app_id in installer.PLATFORM_WEB_APPS:
            self.assertEqual((ROOT / "platforms" / app_id / "SKILL.md").read_bytes(), web_raw)

        for app_id, skill_rel in installer.PLATFORM_LOCAL_DIRS:
            committed = ROOT / "platforms" / app_id / Path(skill_rel) / "humanise"
            self.assertTrue((committed / "SKILL.md").is_file(), f"missing platform bundle: {app_id}")
            source_files = {
                p.relative_to(SKILL_DIR).as_posix(): p.read_bytes()
                for p in SKILL_DIR.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
            }
            committed_files = {
                p.relative_to(committed).as_posix(): p.read_bytes()
                for p in committed.rglob("*") if p.is_file()
            }
            self.assertEqual(committed_files, source_files, f"platform bundle is stale: {app_id}")
            self.assertFalse(any("__pycache__" in n or n.endswith(".pyc") for n in committed_files), app_id)

        plugin_zip = (ROOT / "dist" / "humanise-plugin.zip").read_bytes()
        self.assertEqual((ROOT / "platforms" / "claude-desktop" / "humanise-plugin.zip").read_bytes(), plugin_zip)

        for removed in ("gemini-cli", "github-copilot"):
            self.assertFalse((ROOT / "platforms" / removed).exists(), f"removed platform folder still exists: {removed}")
            self.assertNotIn(f"platforms/{removed}", index)

        antigravity = ROOT / "platforms" / "antigravity"
        self.assertTrue((antigravity / ".agents" / "skills" / "humanise" / "SKILL.md").is_file())
        self.assertFalse((antigravity / ".agent").exists(), "Antigravity defaults to .agents/skills; .agent is legacy")
        antigravity_readme = (antigravity / "README.md").read_text(encoding="utf-8")
        self.assertIn(".agents/skills", antigravity_readme)
        self.assertIn("legacy `.agent/skills`", antigravity_readme)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            outputs = installer.build_platform_bundles(
                tmp_path,
                web_skill_md=web_raw.decode("utf-8"),
                plugin_zip_source=ROOT / "dist" / "humanise-plugin.zip",
            )
            expected_count = len(installer.PLATFORM_LOCAL_DIRS) + len(installer.PLATFORM_WEB_APPS) + 1
            self.assertEqual(len(outputs), expected_count)
            for app_id, skill_rel in installer.PLATFORM_LOCAL_DIRS:
                built = tmp_path / "platforms" / app_id / Path(skill_rel) / "humanise" / "SKILL.md"
                self.assertEqual(built.read_bytes(), (SKILL_DIR / "SKILL.md").read_bytes())
            for app_id in installer.PLATFORM_WEB_APPS:
                self.assertEqual((tmp_path / "platforms" / app_id / "SKILL.md").read_bytes(), web_raw)
            self.assertEqual(
                (tmp_path / "platforms" / "claude-desktop" / "humanise-plugin.zip").read_bytes(),
                plugin_zip,
            )

        gemini_readme = (ROOT / "platforms" / "gemini-web-app" / "README.md").read_text(encoding="utf-8")
        self.assertIn("Customise > Skills", gemini_readme)
        self.assertIn("Replace skill", gemini_readme)
        self.assertIn("does not import a GitHub URL", gemini_readme)
        claude_readme = (ROOT / "platforms" / "claude-desktop" / "README.md").read_text(encoding="utf-8")
        self.assertIn("Add marketplace", claude_readme)
        self.assertIn("humanise-plugin.zip", claude_readme)

    def test_project_install_includes_grok_cli_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "HOME": tmp, "USERPROFILE": tmp}
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--project"],
                cwd=tmp,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            for rel in (".agents/skills/humanise", ".claude/skills/humanise", ".grok/skills/humanise"):
                self.assertTrue((Path(tmp) / rel / "SKILL.md").is_file(), rel)

    def test_dist_packages_are_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            skill_zip = tmp_path / "humanise.zip"
            plugin_zip = tmp_path / "humanise-plugin.zip"
            installer.build_zip(skill_zip)
            installer.build_plugin_zip(plugin_zip)
            dist_skill = ROOT / "dist" / "humanise.zip"
            dist_plugin = ROOT / "dist" / "humanise-plugin.zip"
            self.assertTrue(dist_skill.is_file(), "missing dist/humanise.zip; run scripts/install.py --zip")
            self.assertTrue(dist_plugin.is_file(), "missing dist/humanise-plugin.zip; run scripts/install.py --zip")
            self.assertEqual(dist_skill.read_bytes(), skill_zip.read_bytes(), "dist/humanise.zip is stale; rebuild with scripts/install.py --gemini --zip")
            self.assertEqual(dist_plugin.read_bytes(), plugin_zip.read_bytes(), "dist/humanise-plugin.zip is stale; rebuild with scripts/install.py --gemini --zip")

    def test_user_skill_roots_cover_platforms(self):
        home = Path("/home/example")
        never = lambda name: False
        base = [home / ".agents" / "skills", home / ".claude" / "skills", home / ".hermes" / "skills"]
        self.assertEqual(installer.user_skill_roots(home, which=never, env={}), base)
        native = [
            home / ".config" / "opencode" / "skills",
            home / ".gemini" / "config" / "skills",
            home / ".cursor" / "skills",
            home / ".grok" / "skills",
        ]
        self.assertEqual(installer.user_skill_roots(home, all_platforms=True, which=never, env={}), base + native)
        detected = installer.user_skill_roots(home, which=lambda name: name == "opencode", env={})
        self.assertEqual(detected, base + [home / ".config" / "opencode" / "skills"])
        env = {"XDG_CONFIG_HOME": str(home / "xdg"), "HERMES_HOME": str(home / "hermes-home")}
        override = installer.user_skill_roots(home, which=lambda name: name == "opencode", env=env)
        self.assertIn(home / "hermes-home" / "skills", override)
        self.assertIn(home / "xdg" / "opencode" / "skills", override)
        self.assertNotIn(home / ".hermes" / "skills", override)

    def test_backup_and_uninstall_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            target = tmp_path / "skills"
            backup_root = tmp_path / "backups"
            env = {**os.environ, "HUMANISE_BACKUP_DIR": str(backup_root)}
            base_cmd = [sys.executable, str(INSTALL_PATH), "--target", str(target)]
            proc = subprocess.run(base_cmd + ["--backup"], capture_output=True, text=True, encoding="utf-8", check=False, env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            installed = target / "humanise"
            self.assertTrue((installed / "SKILL.md").is_file())
            self.assertEqual(list(backup_root.glob("humanise-*")) if backup_root.exists() else [], [])

            local_edit = installed / "LOCAL-EDIT.txt"
            local_edit.write_text("my local note", encoding="utf-8")
            proc = subprocess.run(base_cmd + ["--backup"], capture_output=True, text=True, encoding="utf-8", check=False, env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            backups = sorted(backup_root.glob("humanise-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / "LOCAL-EDIT.txt").read_text(encoding="utf-8"), "my local note")
            self.assertFalse(local_edit.exists(), "update replaces the installed copy")

            proc = subprocess.run([sys.executable, str(INSTALL_PATH), "--target", str(target), "--uninstall"], capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertFalse(installed.exists())
            proc = subprocess.run([sys.executable, str(INSTALL_PATH), "--target", str(target), "--uninstall"], capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertIn("not installed", proc.stdout)

            proc = subprocess.run([sys.executable, str(INSTALL_PATH), "--uninstall", "--gemini"], capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 2)
            proc = subprocess.run([sys.executable, str(INSTALL_PATH), "--uninstall", "--plugin-zip"], capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 2)
            proc = subprocess.run([sys.executable, str(INSTALL_PATH), "--uninstall", "--platforms"], capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 2)

    def test_specialist_manifests_are_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            outputs = installer.build_specialist_manifests(tmp_path / "agents", tmp_path / "codex", quiet=True)
            self.assertEqual(len(outputs), 11)
            for out in outputs:
                committed_claude = ROOT / "agents" / out["claude_path"].name
                committed_codex = SKILL_DIR / "agents" / out["codex_path"].name
                self.assertTrue(committed_claude.is_file(), f"missing {committed_claude}")
                self.assertTrue(committed_codex.is_file(), f"missing {committed_codex}")
                self.assertEqual(committed_claude.read_bytes(), out["claude_path"].read_bytes())
                self.assertEqual(committed_codex.read_bytes(), out["codex_path"].read_bytes())
                self.assertEqual(out["claude_path"].read_bytes(), out["claude_text"].encode("utf-8"))
                self.assertEqual(out["codex_path"].read_bytes(), out["codex_text"].encode("utf-8"))
                self.assertNotIn("\u2014", out["claude_text"])
                self.assertNotIn("\u2014", out["codex_text"])
            self.assertIn('name = "humanise_academic"', outputs[0]["codex_text"])
            self.assertIn("developer_instructions = '''", outputs[0]["codex_text"])
            self.assertIn("name: humanise-academic", outputs[0]["claude_text"])
            self.assertIn("https://www.withkeshav.com", outputs[0]["claude_text"])
            try:
                import tomllib
            except ImportError:
                tomllib = None
            if tomllib is not None:
                for out in outputs:
                    parsed = tomllib.loads(out["codex_text"])
                    self.assertTrue(parsed["name"].startswith("humanise_"))
                    self.assertIn("developer_instructions", parsed)

    def test_gemini_package_is_single_file_and_meets_upload_rules(self):
        """The Gemini edition is one SKILL.md with a kebab-case name, all references
        inlined, no scripts or web addresses, and humanise/ as the ZIP's top folder."""
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            folder, zip_path, prompt_path = installer.build_gemini_package(dist)
            self.assertEqual(folder, (dist / "gemini" / "humanise").resolve())
            self.assertEqual(zip_path, (dist / "gemini" / "humanise.zip").resolve())
            self.assertEqual(prompt_path, (dist / "humanise-prompt.md").resolve())

            files = [p for p in folder.rglob("*") if p.is_file()]
            self.assertEqual([p.relative_to(folder).as_posix() for p in files], ["SKILL.md"])
            raw = (folder / "SKILL.md").read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), "no BOM")
            self.assertTrue(raw.startswith(b"---\n"), "frontmatter must start on line 1")
            self.assertNotIn(b"\r\n", raw, "use LF line endings")
            text = raw.decode("utf-8")
            self.assertLess(len(text), 500_000)
            self.assertLess(len(raw), 10 * 1024 * 1024)

            front = re.match(r"^---\n(.*?)\n---\n", text, re.S).group(1)
            keys = set(re.findall(r"^([a-z_]+):", front, re.M))
            self.assertEqual(keys, {"name", "description"}, "keep Gemini frontmatter minimal")
            name = re.search(r"^name:\s*(\S+)\s*$", front, re.M).group(1)
            self.assertEqual(name, "humanise")
            self.assertEqual(name, folder.name, "folder name must match the skill name")
            self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
            desc = re.search(r"^description:\s*(.+)$", front, re.M).group(1)
            self.assertLessEqual(len(desc), 500)

            # No external files, scripts, or web addresses: everything is inlined.
            for needle in ("scripts/lint.py", "scripts/", "references/", "assets/", "http://", "https://", "www."):
                self.assertNotIn(needle, text)
            self.assertGreater(len(text), len((SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")))
            catalogue = text.split("# Appendix A: Pattern catalogue", 1)[1].split("# Appendix B: Integrity audit", 1)[0]
            self.assertEqual(
                [int(n) for n in re.findall(r"^### (\d+)\. ", catalogue, re.M)],
                list(range(1, 37)),
                "all 36 patterns inlined",
            )
            for needle in (
                "[CITATION NEEDED", "[UNVERIFIED", "| H | Unsupported claim",
                "Rhythm plan", "Integrity audit table", "Source manifest", "AI use log entry",
                "Pattern catalogue", "Integrity audit", "Submission checklist",
                "# Appendix D: Voice profile template", "## Hard rules for me",
                "# Appendix C: Submission checklist", "# Appendix E: Triage and meaning lock",
                "# Appendix F: Specialist playbooks", "## Legal writing specialist", "## Finance writing specialist",
                "[LEGAL REVIEW NEEDED", "[FINANCE REVIEW NEEDED", "never change the soul of the writing",
                "## Commands and modes",
                "| `init` |", "| `checklist` |", "`VOICE.md`",
                "# License", "MIT License", "Copyright (c) 2026 Keshav Maheshwari",
                "Keshav Maheshwari", "withkeshav.com", "x.com/withkeshav",
                "does not evade AI detectors",
            ):
                self.assertIn(needle, text)

            with zipfile.ZipFile(zip_path) as zf:
                self.assertEqual(zf.namelist(), ["humanise/SKILL.md"])
                self.assertEqual(zf.read("humanise/SKILL.md"), raw)

            # Paste-ready body for chat tools without skill support: no frontmatter, same instructions.
            prompt = prompt_path.read_text(encoding="utf-8")
            expected = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S).lstrip("\n")
            self.assertEqual(prompt, expected)
            self.assertTrue(prompt.startswith("# Humanise\n"))
            self.assertNotIn("---\nname: humanise", prompt)
            self.assertNotIn("http://", prompt)
            self.assertNotIn("https://", prompt)
            self.assertIn("does not evade AI detectors", prompt)

    def test_source_skill_folder_has_no_cache(self):
        bad = [p for p in SKILL_DIR.rglob("*") if "__pycache__" in p.parts or p.suffix == ".pyc"]
        self.assertEqual(bad, [], "run python -B or delete __pycache__ before uploading")

    def test_public_docs_have_no_em_dashes(self):
        files = [
            "README.md", "INSTALL.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "CITATION.cff",
            "LICENSE", "install.sh", "install.ps1", ".gitignore", ".gitattributes",
            ".github/PULL_REQUEST_TEMPLATE.md", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
        ]
        files += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / ".github" / "ISSUE_TEMPLATE").glob("*.yml"))]
        files += ["platforms/README.md"]
        files += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "platforms").glob("*/README.md"))]
        for rel in files:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in public file: {rel}")
        # AGENTS.md is local-only and absent in CI checkouts; check it when present.
        if (ROOT / "AGENTS.md").exists():
            self.assertNotIn("\u2014", (ROOT / "AGENTS.md").read_text(encoding="utf-8"), "em dash in AGENTS.md")

    def test_local_only_files_are_ignored(self):
        lines = [line.strip() for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()]
        for entry in (
            "AGENTS.md", ".progress/", "/.agents/", "/.opencode/", "/.claude/skills/",
            "/.cursor/", "/.grok/", "/.hermes/", "VOICE.md",
        ):
            self.assertIn(entry, lines, f"{entry} must be ignored")
        platform_samples = [
            "platforms/codex/.agents/skills/humanise/SKILL.md",
            "platforms/cursor/.cursor/skills/humanise/SKILL.md",
            "platforms/grok-cli/.grok/skills/humanise/SKILL.md",
            "platforms/opencode/.opencode/skills/humanise/SKILL.md",
            "platforms/hermes/.hermes/skills/humanise/SKILL.md",
            "platforms/antigravity/.agents/skills/humanise/SKILL.md",
        ]
        if (ROOT / ".git").exists():
            for rel in platform_samples:
                proc = subprocess.run(
                    ["git", "check-ignore", "-q", rel],
                    cwd=str(ROOT),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(proc.returncode, 0, f"generated platform file must not be ignored: {rel}")
        self.assertTrue((ROOT / "CHANGELOG.md").is_file())
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [0.1.3] - 2026-12-20", changelog)
        self.assertIn("## [0.1.2] - 2026-12-20", changelog)
        self.assertIn("## [0.1.1] - 2026-12-20", changelog)
        self.assertIn("## [Unreleased]", changelog)

    def test_shell_and_powershell_installers_cover_grok_project_and_platform_hints(self):
        sh = (ROOT / "install.sh").read_text(encoding="utf-8")
        ps = (ROOT / "install.ps1").read_text(encoding="utf-8")
        self.assertIn('.grok/skills', sh)
        self.assertIn('platforms/gemini-web-app/SKILL.md', sh)
        self.assertIn('platforms/grok-web-app/SKILL.md', sh)
        self.assertIn('.grok', ps)
        self.assertIn('platforms\\gemini-web-app\\SKILL.md', ps)
        self.assertIn('platforms\\grok-web-app\\SKILL.md', ps)
        for text in (sh, ps):
            self.assertNotIn("copilot", text.lower())
            self.assertNotIn("gemini cli", text.lower())


if __name__ == "__main__":
    unittest.main()
