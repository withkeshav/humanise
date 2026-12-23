import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import INSTALL_PATH, LINT_PATH, ROOT, SKILL_DIR, sizes


def run_lint(*args):
    return subprocess.run(
        [sys.executable, str(LINT_PATH), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class ExamplesAndBenchmarkDocs(unittest.TestCase):
    def test_example_after_texts_pass_linter_and_have_no_placeholders(self):
        for rel in (
            "examples/academic/after.md",
            "examples/social/after.md",
            "examples/legal-meaning-lock/after.md",
        ):
            path = ROOT / rel
            self.assertTrue(path.is_file(), rel)
            proc = run_lint(str(path), "--fail-on-findings")
            self.assertEqual(proc.returncode, 0, f"{rel}: {proc.stdout}\n{proc.stderr}")
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"\[[A-Z ]{3,}:[^\]]*\]", f"placeholder left in {rel}")
            self.assertNotIn("\u2014", text)

    def test_examples_include_inputs_command_audit_and_log(self):
        for folder in ("academic", "social", "legal-meaning-lock"):
            run_record = (ROOT / "examples" / folder / "run.md").read_text(encoding="utf-8")
            for needle in ("Status: illustrative", "Date:", "Command:", "Output", "AI-use log"):
                self.assertIn(needle, run_record, f"{folder} missing {needle}")
            self.assertIn("fictional", run_record.lower() + (ROOT / "examples" / folder / "input-notes.md").read_text(encoding="utf-8").lower())
            after = (ROOT / "examples" / folder / "after.md").read_text(encoding="utf-8")
            self.assertGreater(len(after.split()), 30)
        academic = (ROOT / "examples" / "academic" / "run.md").read_text(encoding="utf-8")
        self.assertIn("Integrity audit", academic)
        self.assertIn("Source manifest", academic)
        self.assertIn("AI writing assistant", academic)

    def test_example_commands_match_output_type_and_platform_dates(self):
        expectations = {
            "academic": "/humanise full",
            "social": "/humanise quick",
            "legal-meaning-lock": "/humanise quick",
        }
        for folder, command in expectations.items():
            notes = (ROOT / "examples" / folder / "input-notes.md").read_text(encoding="utf-8")
            record = (ROOT / "examples" / folder / "run.md").read_text(encoding="utf-8")
            self.assertIn(f"Command: `{command}`", notes, folder)
            self.assertIn(f"Command: `{command}`", record, folder)
            self.assertNotIn("Command: `/humanise review`", notes + record, folder)
            self.assertTrue((ROOT / "examples" / folder / "after.md").is_file(), folder)
        picker = (ROOT / "platforms" / "README.md").read_text(encoding="utf-8")
        self.assertIn("ChatGPT on the web", picker)
        self.assertIn("Any chat without skill support", picker)
        for readme in sorted((ROOT / "platforms").glob("*/README.md")):
            text = readme.read_text(encoding="utf-8")
            self.assertNotIn("checked on 2026-12-20", text, readme)
            self.assertNotIn("checked 2026-12-20", text, readme)
            self.assertNotIn("Official docs checked 2026-12-20", text, readme)

    def test_readme_example_is_short_fictional_and_install_first(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Humanise humanises the prose, not the provenance.", readme)
        self.assertLess(readme.index("## Install it"), readme.index("## See it work"))
        self.assertLess(readme.index("## See it work"), readme.index("## Use it"))
        self.assertIn("Copy this line and paste it into the chat", readme)
        self.assertIn("https://raw.githubusercontent.com/withkeshav/humanise/main/docs/AGENT-INSTALL.md", readme)
        self.assertIn("[AGENT-INSTALL.md](docs/AGENT-INSTALL.md)", readme)
        self.assertIn("fictional and illustrative, not measured results", readme)
        self.assertIn("| Context and supplied notes | Before (AI draft) | After Humanise |", readme)
        for snippet in ("In today's fast-paced world", "We changed delivery routes for 12 shops in Pune", "After Humanise"):
            self.assertIn(snippet, readme)
        self.assertNotIn("[CITATION NEEDED", readme)
        self.assertNotIn("dual-licen", readme.lower())
        self.assertNotIn("CC BY 4.0", readme)
        self.assertIn("Voice consent", readme)
        self.assertIn("Confidentiality and privacy", readme)
        self.assertIn("Language scope", readme)
        for phrase in ("Fits:", "examples/README.md", "plugin.json", "Portable Agent Plugins 1.1.0 clients", "docs/INSTALL.md"):
            self.assertIn(phrase, readme)
        install = (ROOT / "docs" / "INSTALL.md").read_text(encoding="utf-8")
        self.assertIn("--target DIR", install)

    def test_repository_root_keeps_only_required_files(self):
        for rel in (
            "PLUGINS.md", "INSTALL.md", "AGENT-INSTALL.md", "CONTRIBUTING.md",
            "SECURITY.md", "humanise.json", "release-manifest.json",
            "human-writing-and-integrity-protocol.pdf",
        ):
            self.assertFalse((ROOT / rel).exists(), f"{rel} should live in a subfolder")
        for rel in (
            "docs/INSTALL.md", "docs/AGENT-INSTALL.md", "docs/PLUGINS.md",
            "docs/PLUGIN-AUTHORING.md", "docs/MARKETPLACE-SPEC.md",
            "docs/FEATURE-ROUTING.md", "docs/COMPARISON.md", "docs/COMPLIANCE.md",
            "docs/human-writing-and-integrity-protocol.pdf",
            ".github/CONTRIBUTING.md", ".github/SECURITY.md",
            "config/humanise.json", "config/release-manifest.json",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"missing moved file: {rel}")

    def test_public_front_docs_stay_quiet_on_detector_topics(self):
        banned = ("detector", "evasion", "evade", "turnitin", "undetect")
        fronts = [
            "README.md",
            "docs/AGENT-INSTALL.md",
            "docs/INSTALL.md",
            ".github/CONTRIBUTING.md",
            ".github/SECURITY.md",
            "benchmark/README.md",
            "platforms/README.md",
            "examples/README.md",
        ]
        for rel in fronts:
            text = (ROOT / rel).read_text(encoding="utf-8").lower()
            for term in banned:
                self.assertNotIn(term, text, f"{rel} should stay quiet on {term}")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").lower()
        for term in banned:
            self.assertNotIn(term, changelog, f"CHANGELOG should stay quiet on {term}")

    def test_agent_install_file_is_a_complete_decision_guide(self):
        guide = (ROOT / "docs" / "AGENT-INSTALL.md").read_text(encoding="utf-8")
        self.assertIn("SHA256SUMS.txt", guide)
        self.assertIn("latest release asset", guide)
        for needle in (
            "Which app or coding tool",
            "Confirm scope before writing",
            "explicit consent",
            "--project",
            "--target DIR",
            "--dry-run",
            "--uninstall",
            "platforms/claude-desktop/humanise-plugin.zip",
            "platforms/gemini-web-app/SKILL.md",
            "platforms/grok-web-app/SKILL.md",
            "dist/humanise-prompt.md",
            "skills/humanise",
            "~/.codex/agents/",
            "npx skills add withkeshav/humanise",
            "gh skill install withkeshav/humanise humanise",
            "github.com/withkeshav/humanise",
            "do not claim the skill is installed",
        ):
            self.assertIn(needle, guide, needle)
        self.assertNotIn("\u2014", guide)

    def test_links_in_public_docs_resolve(self):
        docs = [
            "README.md",
            "docs/AGENT-INSTALL.md",
            "docs/INSTALL.md",
            ".github/CONTRIBUTING.md",
            ".github/SECURITY.md",
            "CHANGELOG.md",
            "docs/PLUGINS.md",
            "docs/PLUGIN-AUTHORING.md",
            "docs/MARKETPLACE-SPEC.md",
            "docs/FEATURE-ROUTING.md",
            "docs/COMPARISON.md",
            "docs/COMPLIANCE.md",
            "platforms/README.md",
            "examples/README.md",
            "benchmark/README.md",
            "benchmark/DATASET-DESIGN.md",
            "benchmark/RATING-PROTOCOL.md",
            "benchmark/evidence-base.md",
            "benchmark/results/TEMPLATE.md",
        ]
        docs += [str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "platforms").glob("*/README.md")]
        link_re = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
        missing = []
        for rel in docs:
            path = ROOT / rel
            text = path.read_text(encoding="utf-8")
            for target in link_re.findall(text):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                clean = target.split("#", 1)[0]
                if not clean:
                    continue
                resolved = (path.parent / clean).resolve()
                if not resolved.exists():
                    missing.append((rel, target))
        self.assertEqual(missing, [], f"broken relative links: {missing}")

    def test_skill_and_docs_cover_unified_cli_and_install_simplicity(self):
        install = (ROOT / "docs" / "INSTALL.md").read_text(encoding="utf-8")
        agent_install = (ROOT / "docs" / "AGENT-INSTALL.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## Choose Your 30-Second Setup", install)
        for persona in ("Web Chat", "Coding Agent", "CLI/Word Writer", "Team CI"):
            self.assertIn(persona, install)
        for needle in (
            "humanise.py doctor",
            "humanise.py lint",
            "--print-mcp-config",
            "--doctor",
            "dist/core/SKILL.md",
            "dist/packs/",
            "single command token `python`",
        ):
            self.assertIn(needle, install, needle)
        self.assertIn("humanise.py doctor --json", agent_install)
        self.assertIn("--print-mcp-config", agent_install)
        self.assertIn("humanise.py doctor", readme)
        self.assertIn("dist/core/SKILL.md", readme)
        self.assertIn("dist/packs/academic-research.md", readme)
        for needle in (
            "### Fast routes",
            "docs/PLUGINS.md",
            "docs/COMPARISON.md",
            "docs/COMPLIANCE.md",
            "docs/INSTALL.md",
            "74+ compatible agents",
            "npx skills add withkeshav/humanise",
            "python scripts/install.py --print-mcp-config opencode",
        ):
            self.assertIn(needle, readme, needle)
        comparison = (ROOT / "docs" / "COMPARISON.md").read_text(encoding="utf-8")
        for needle in (
            "## Measured deterministic benchmark",
            "benchmark/results/deterministic-baseline.md",
            "python -B benchmark/scripts/run_deterministic_eval.py",
        ):
            self.assertIn(needle, comparison, needle)
        compliance = (ROOT / "docs" / "COMPLIANCE.md").read_text(encoding="utf-8")
        for needle in ("EU AI Act Article 50", "not legal advice", "self-attested"):
            self.assertIn(needle, compliance, needle)
        platforms = (ROOT / "platforms" / "README.md").read_text(encoding="utf-8")
        for needle in (
            "## Compatibility matrix",
            "OpenCode",
            "Claude Code",
            "Antigravity",
            "Codex",
            "Cursor / Grok Build",
            "Hermes",
            "Gemini & Grok Web",
            "CLI and Word `.docx`",
            "GitHub Actions SARIF",
        ):
            self.assertIn(needle, platforms, needle)

    def test_no_em_dashes_in_source_docs_and_data(self):
        skip_parts = {".git", ".progress", "dist", "__pycache__"}
        checked = []
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT).as_posix()
            if any(part in skip_parts for part in path.relative_to(ROOT).parts):
                continue
            if rel == "skills/humanise/references/patterns.md" or rel.endswith("references/patterns.md"):
                continue
            if rel == "skills/humanise/scripts/lint.py":
                continue  # contains the em dash character on purpose to detect it
            if rel.startswith("tests/fixtures/"):
                continue  # fixtures include deliberate bad prose for linter tests
            if rel.startswith("platforms/") and ("/humanise/" in rel or rel.endswith("/SKILL.md")):
                continue  # generated copies are checked from source
            if path.suffix not in {".md", ".json", ".csv", ".py", ".sh", ".ps1", ".yml", ".yaml", ".toml", ".cff"} and path.name not in {"LICENSE", ".gitignore", ".gitattributes"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            checked.append(rel)
            self.assertNotIn("\u2014", text, f"em dash in {rel}")
        self.assertGreater(len(checked), 40)

    def test_platform_claims_register_and_scope_warning(self):
        install = (ROOT / "docs" / "INSTALL.md").read_text(encoding="utf-8")
        self.assertIn("Platform claims register", install)
        self.assertIn("2026-12-21", install)
        self.assertIn("Confirm install scope with the user", install)
        self.assertIn("gh skill install withkeshav/humanise humanise", install)
        self.assertIn("Node.js 22.20", install)
        self.assertIn("2.90.0", install)
        self.assertIn("Codex custom agents are standalone TOML files", install)
        self.assertNotIn("Codex discovers the TOML specialist subagents", install)
        self.assertNotIn("claude.ai/plugins", install)
        self.assertIn("https://claude.com/docs/plugins/overview", install)
        self.assertIn("https://code.claude.com/docs/en/plugins/install", install)
        self.assertIn("https://developers.openai.com/codex/skills", install)
        self.assertIn("https://help.openai.com/en/articles/20001066-skills-in-chatgpt", install)
        self.assertIn("https://support.google.com/gemini/answer/17094296", install)
        self.assertIn("https://grok.com/news/grok-skills", install)
        self.assertIn("https://antigravity.google/docs/skills", install)
        self.assertIn("https://agentskills.io/specification", install)
        self.assertIn("https://agent-plugins.org/plugin-authors/manifest", install)
        self.assertIn("https://agent-plugins.org/schemas/1.1.0/plugin.schema.json", install)
        self.assertIn("Portable Agent Plugins 1.1.0 clients", install)
        codex = (ROOT / "platforms" / "codex" / "README.md").read_text(encoding="utf-8")
        self.assertIn("~/.codex/agents/", codex)
        self.assertNotIn("discovers the TOML specialist subagents in `agents/` automatically", codex)
        self.assertIn("humanise --agent codex", codex)
        grok_web = (ROOT / "platforms" / "grok-web-app" / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://grok.com/news/grok-skills", grok_web)
        self.assertNotIn("Official sources checked 2026-12-20", grok_web)

    def test_readme_install_routes_are_short_and_linked(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "platforms/README.md",
            "platforms/claude-desktop/humanise-plugin.zip",
            "platforms/gemini-web-app/SKILL.md",
            "platforms/grok-web-app/SKILL.md",
            "dist/humanise-prompt.md",
            "npx skills add withkeshav/humanise",
            "gh skill install withkeshav/humanise humanise",
            "Add marketplace",
            "Sync automatically",
        ):
            self.assertIn(needle, readme)
        self.assertNotIn("Gemini CLI", readme)
        self.assertNotIn("GitHub Copilot", readme)

    def test_release_check_helpers(self):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("humanise_release_check", ROOT / "scripts" / "release_check.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.check_versions(), "0.1.7")
        self.assertGreaterEqual(module.check_packages(), 5)
        self.assertTrue(module._bad_archive_name("humanise/AGENTS.md"))
        self.assertTrue(module._bad_archive_name("../escape.txt"))
        self.assertFalse(module._bad_archive_name("humanise/skills/humanise/SKILL.md"))
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "source"
            installed = tmp_path / "installed"
            source.mkdir()
            installed.mkdir()
            (source / "SKILL.md").write_text("same", encoding="utf-8")
            (installed / "SKILL.md").write_text("same", encoding="utf-8")
            self.assertEqual(module.compare_installed(source, installed), [])
            (installed / "SKILL.md").write_text("old", encoding="utf-8")
            self.assertEqual(module.compare_installed(source, installed), ["outdated: SKILL.md"])
            (installed / "extra.txt").write_text("extra", encoding="utf-8")
            self.assertIn("extra: extra.txt", module.compare_installed(source, installed))

    def test_release_workflow_staged_sources_exist_after_build(self):
        workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        staged_sources = re.findall(r"cp\s+(\S+)\s+release-assets/", workflow)
        self.assertEqual(len(staged_sources), 11)
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "build.py"), "--check"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for source in staged_sources:
            self.assertTrue((ROOT / source).is_file(), f"release.yml stages missing source: {source}")
        for source, asset in (
            ("dist/core/SKILL.md", "humanise-core-SKILL.md"),
            ("dist/packs/academic-research.md", "humanise-pack-academic-research.md"),
            ("dist/packs/legal-finance.md", "humanise-pack-legal-finance.md"),
            ("dist/packs/comms-content.md", "humanise-pack-comms-content.md"),
        ):
            self.assertIn(source, staged_sources)
            self.assertIn(asset, workflow)

    def test_size_budget_script(self):
        body = re.sub(r"^---\n.*?\n---\n", "", (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"), count=1, flags=re.S)
        self.assertLessEqual(len(body.encode("utf-8")), sizes.BODY_BUDGET_BYTES)
        self.assertLess(sizes.BODY_BUDGET_BYTES, sizes.PLATFORM_CAP_BYTES)
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "check_sizes.py")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("portable SKILL.md body", proc.stdout)
        self.assertIn("single-file web edition", proc.stdout)
        self.assertIn("core edition SKILL.md", proc.stdout)
        self.assertIn("domain pack academic-research.md", proc.stdout)
        self.assertIn("domain pack legal-finance.md", proc.stdout)
        self.assertIn("domain pack comms-content.md", proc.stdout)


if __name__ == "__main__":
    unittest.main()
