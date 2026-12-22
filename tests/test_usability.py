import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import HUMANISE_CLI_PATH, INSTALL_PATH, ROOT, load_module

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
W = f"{{{W_NS}}}"


def run_cli(cli_path, *args, cwd):
    return subprocess.run(
        [sys.executable, "-B", str(cli_path), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def make_docx(path, text):
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Types xmlns="{CT_NS}">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Relationships xmlns="{PKG_REL_NS}">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<w:document xmlns:w="{W_NS}"><w:body><w:p><w:r>'
        f'<w:t xml:space="preserve">{escape(text)}</w:t>'
        '</w:r></w:p><w:sectPr/></w:body></w:document>'
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document)


class FreshUserUsabilityTests(unittest.TestCase):
    def test_doctor_reports_health_and_workspace_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            proc = run_cli(HUMANISE_CLI_PATH, "doctor", "--json", cwd=cwd)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            report = json.loads(proc.stdout)
            self.assertTrue(report["healthy"], report)
            self.assertTrue(report["python"]["supported"])
            self.assertEqual(set(report["python"]["commands"]), {"python", "python3"})
            self.assertEqual(set(report["scripts"]), {"lint", "diff", "audit", "disclose", "redline"})
            self.assertTrue(all(item["present"] for item in report["scripts"].values()))
            self.assertTrue(report["mcp_server"]["reachable"])
            self.assertEqual(Path(report["workspace"]["cwd"]).resolve(), cwd.resolve())
            self.assertFalse(report["workspace"]["humaniserc_json"])
            self.assertFalse(report["workspace"]["voice_md"])

            (cwd / ".humaniserc.json").write_text('{"em_dash": "ban"}\n', encoding="utf-8")
            (cwd / "VOICE.md").write_text("# Voice profile\n\nMy voice notes.\n", encoding="utf-8")
            proc = run_cli(HUMANISE_CLI_PATH, "doctor", "--json", cwd=cwd)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            report = json.loads(proc.stdout)
            self.assertTrue(report["workspace"]["humaniserc_json"])
            self.assertTrue(report["workspace"]["voice_md"])

    def test_doctor_flags_windows_store_alias_and_failed_probe(self):
        cli = load_module("humanise_cli_doctor_test", HUMANISE_CLI_PATH)
        alias = r"C:\Users\Demo\AppData\Local\Microsoft\WindowsApps\python3.exe"
        check = cli.probe_python_command("python3", alias)
        self.assertTrue(check["windows_store_alias"])
        self.assertFalse(check["working"])
        self.assertEqual(check["status"], "windows_store_alias")
        self.assertIn("Windows Store alias", check["fix"])
        self.assertIn("3.9", check["fix"])
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "not-python"
            fake.write_text("not executable", encoding="utf-8")
            failed = cli.probe_python_command("python", str(fake))
            self.assertFalse(failed["working"])
            self.assertEqual(failed["status"], "not_runnable")
            self.assertIn("failed `--version`", failed["fix"])
        with mock.patch.object(
            cli.shutil,
            "which",
            side_effect=lambda name: alias if name == "python3" else sys.executable,
        ):
            report = cli.doctor_report()
            self.assertTrue(report["healthy"])
            self.assertEqual(report["python"]["minimum_version"], "3.9")
            self.assertTrue(report["python"]["command_checks"]["python3"]["windows_store_alias"])
            self.assertFalse(report["python"]["command_checks"]["python3"]["working"])
            self.assertEqual(report["python"]["command_checks"]["python"]["status"], "ok")
            self.assertTrue(any("Windows Store alias" in fix for fix in report["fixes"]))
            text = cli.render_doctor_text(report)
            self.assertIn("Windows Store alias, not runnable", text)
            self.assertIn("minimum 3.9", text)

    def test_minimum_python_version_is_consistent(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        install = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("Python 3.9 or newer", readme)
        self.assertIn("Python 3.9 or newer", install)
        self.assertIn('"3.9"', ci)
        self.assertIn('"3.12"', ci)
        import ast
        for path in sorted((ROOT / "skills" / "humanise" / "scripts").glob("*.py")):
            text = path.read_text(encoding="utf-8")
            self.assertIn("from __future__ import annotations", text, path.name)
            try:
                ast.parse(text, filename=str(path), feature_version=(3, 9))
            except TypeError:
                ast.parse(text, filename=str(path), feature_version=9)

    def test_unified_cli_runs_all_writer_commands_on_sample_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            lint_file = cwd / "draft.md"
            lint_file.write_text(
                "In today's fast-paced world, we delve into the robust tool and leverage seamless workflows.\n",
                encoding="utf-8",
            )
            lint_proc = run_cli(HUMANISE_CLI_PATH, "lint", str(lint_file), "--format", "json", cwd=cwd)
            self.assertEqual(lint_proc.returncode, 0, lint_proc.stderr)
            lint_data = json.loads(lint_proc.stdout)
            self.assertTrue(lint_data["findings"])
            self.assertTrue(lint_data["stock_words"] or lint_data["stock_phrases"])

            before = cwd / "before.md"
            after = cwd / "after.md"
            before.write_text("The sample was 120 mg on 4 May 2024.", encoding="utf-8")
            after.write_text("The sample was 150 mg on 4 May 2024.", encoding="utf-8")
            diff_proc = run_cli(
                HUMANISE_CLI_PATH,
                "diff",
                "--before",
                str(before),
                "--after",
                str(after),
                "--level",
                "2",
                "--domain",
                "general",
                "--format",
                "json",
                cwd=cwd,
            )
            self.assertIn(diff_proc.returncode, (0, 1), diff_proc.stderr)
            diff_data = json.loads(diff_proc.stdout)
            self.assertFalse(diff_data["passed"])
            self.assertGreaterEqual(diff_data["violations"], 1)

            audit_file = cwd / "audit.md"
            audit_file.write_text(
                "Claim one (Smith, 2024).\n\n## References\n\nJones, A. (2020). Title.\n",
                encoding="utf-8",
            )
            audit_proc = run_cli(HUMANISE_CLI_PATH, "audit", "--draft", str(audit_file), "--format", "json", cwd=cwd)
            self.assertEqual(audit_proc.returncode, 0, audit_proc.stderr)
            audit_data = json.loads(audit_proc.stdout)
            self.assertTrue(audit_data["citation_audit"]["missing_references"])
            self.assertTrue(audit_data["citation_audit"]["uncited_references"])

            disclose_proc = run_cli(
                HUMANISE_CLI_PATH,
                "disclose",
                "--origin",
                "ai-draft",
                "--changes",
                "edited section 2 and checked the supplied source",
                "--date",
                "2026-12-22",
                "--format",
                "json",
                cwd=cwd,
            )
            self.assertEqual(disclose_proc.returncode, 0, disclose_proc.stderr)
            disclose_data = json.loads(disclose_proc.stdout)
            self.assertEqual(disclose_data["template"], "generic")
            self.assertIn("[writer to confirm]", disclose_data["disclosure"])

            original = cwd / "original.docx"
            revised = cwd / "revised.md"
            redlined = cwd / "redlined.docx"
            make_docx(original, "The quick brown fox jumps over the lazy dog.")
            revised.write_text(
                "The quick red fox jumps over the lazy dog. [CITATION NEEDED: Smith 2024]\n",
                encoding="utf-8",
            )
            redline_proc = run_cli(
                HUMANISE_CLI_PATH,
                "redline",
                "--original",
                str(original),
                "--revised",
                str(revised),
                "--out",
                str(redlined),
                "--format",
                "json",
                cwd=cwd,
            )
            self.assertEqual(redline_proc.returncode, 0, redline_proc.stderr + redline_proc.stdout)
            redline_data = json.loads(redline_proc.stdout)
            self.assertEqual(redline_data["placeholders_stripped"], 1)
            self.assertEqual(len(redline_data["comments_added"]), 1)
            with zipfile.ZipFile(redlined) as archive:
                self.assertIsNone(archive.testzip())
                self.assertIn("word/comments.xml", archive.namelist())
                ET.fromstring(archive.read("word/document.xml"))
                ET.fromstring(archive.read("word/comments.xml"))

            help_proc = run_cli(HUMANISE_CLI_PATH, "--help", cwd=cwd)
            self.assertEqual(help_proc.returncode, 0, help_proc.stderr)
            for needle in ("lint draft.md", "diff --before", "audit --draft", "disclose --origin", "redline --original", "doctor --json", "mcp"):
                self.assertIn(needle, help_proc.stdout)

            ping = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}) + "\n"
            mcp_process = subprocess.run(
                [sys.executable, "-B", str(HUMANISE_CLI_PATH), "mcp"],
                cwd=str(cwd),
                input=ping,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(mcp_process.returncode, 0, mcp_process.stderr)
            self.assertEqual(json.loads(mcp_process.stdout)["result"], {})

    def test_installed_skill_works_standalone_from_isolated_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "skills"
            home = root / "home"
            home.mkdir()
            env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
            env.pop("PYTHONPATH", None)
            install = subprocess.run(
                [sys.executable, "-B", str(INSTALL_PATH), "--target", str(target), "--copy"],
                cwd=str(root),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(install.returncode, 0, install.stderr + install.stdout)
            self.assertIn("Verify:", install.stdout)
            installed = target / "humanise"
            for rel in (
                "SKILL.md",
                "scripts/humanise.py",
                "scripts/humanise_mcp.py",
                "scripts/lint.py",
                "scripts/meaning_diff.py",
                "scripts/integrity_check.py",
                "scripts/disclosure.py",
                "scripts/docx_redline.py",
            ):
                self.assertTrue((installed / rel).is_file(), rel)

            standalone_cli = installed / "scripts" / "humanise.py"
            empty = root / "workspace"
            empty.mkdir()
            doctor = subprocess.run(
                [sys.executable, "-B", str(standalone_cli), "doctor", "--json"],
                cwd=str(empty),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(doctor.returncode, 0, doctor.stderr + doctor.stdout)
            report = json.loads(doctor.stdout)
            self.assertTrue(report["healthy"], report)
            self.assertEqual(Path(report["current_skill"]["path"]).resolve(), installed.resolve())
            self.assertTrue(all(item["present"] for item in report["scripts"].values()))
            self.assertTrue(report["mcp_server"]["reachable"])

            draft = empty / "draft.md"
            draft.write_text("In today's fast-paced world, we delve into robust tools.\n", encoding="utf-8")
            lint_proc = subprocess.run(
                [sys.executable, "-B", str(standalone_cli), "lint", str(draft), "--format", "json"],
                cwd=str(empty),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(lint_proc.returncode, 0, lint_proc.stderr)
            self.assertTrue(json.loads(lint_proc.stdout)["findings"])

            ping = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}) + "\n"
            mcp_proc = subprocess.run(
                [sys.executable, "-B", str(installed / "scripts" / "humanise_mcp.py")],
                cwd=str(empty),
                env=env,
                input=ping,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(mcp_proc.returncode, 0, mcp_proc.stderr)
            self.assertEqual(json.loads(mcp_proc.stdout)["result"], {})

    def test_sarif_smoke_script(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "sarif_smoke.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("SARIF 2.1.0 smoke OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
