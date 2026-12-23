import json
import os
import re
import shutil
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
            self.assertTrue((installed / "scripts" / "disclosure.py").is_file())
            self.assertTrue((installed / "scripts" / "docx_redline.py").is_file())
            self.assertTrue((installed / "scripts" / "humanise.py").is_file())
            self.assertTrue((installed / "scripts" / "humanise_mcp.py").is_file())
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
            self.assertIn("humanise/scripts/disclosure.py", names)
            self.assertIn("humanise/scripts/docx_redline.py", names)
            self.assertIn("humanise/scripts/humanise.py", names)
            self.assertIn("humanise/scripts/humanise_mcp.py", names)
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

    def test_tar_gz_asset_is_deterministic_and_complete(self):
        import tarfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            first = tmp_path / "a" / "humanise.tar.gz"
            second = tmp_path / "b" / "humanise.tar.gz"
            installer.build_tar_gz(first)
            installer.build_tar_gz(second)
            self.assertEqual(first.read_bytes(), second.read_bytes(), "tar.gz must be byte-identical")
            self.assertEqual(first.read_bytes()[:2], b"\x1f\x8b")
            with tarfile.open(first, "r:gz") as tf:
                names = tf.getnames()
            self.assertIn("humanise/SKILL.md", names)
            self.assertIn("humanise/references/patterns.md", names)
            self.assertIn("humanise/scripts/lint.py", names)
            self.assertIn("humanise/scripts/disclosure.py", names)
            self.assertIn("humanise/scripts/docx_redline.py", names)
            self.assertIn("humanise/LICENSE", names)
            self.assertTrue(all(name.startswith("humanise/") for name in names))
            self.assertFalse(any("__pycache__" in name for name in names))
            self.assertEqual(names, sorted(names), "tar entries sorted by POSIX path")
            committed = ROOT / "dist" / "humanise.tar.gz"
            self.assertTrue(committed.is_file(), "missing dist/humanise.tar.gz; run scripts/install.py --zip")
            self.assertEqual(committed.read_bytes(), first.read_bytes(), "dist/humanise.tar.gz is stale")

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
                portable_manifest = zf.read("humanise/plugin.json")
                icon = zf.read("humanise/.claude-plugin/icon.png")
                readme = zf.read("humanise/README.md")
                license_text = zf.read("humanise/LICENSE")
                skill_md = zf.read("humanise/skills/humanise/SKILL.md")

            self.assertTrue(all(n.startswith("humanise/") for n in names), names)
            required = {
                "humanise/.claude-plugin/plugin.json",
                "humanise/.claude-plugin/icon.png",
                "humanise/.cursor-plugin/plugin.json",
                "humanise/.cursor-plugin/mcp.json",
                "humanise/.mcp.json",
                "humanise/hooks/hooks.json",
                "humanise/hooks.json",
                "humanise/mcp.json",
                "humanise/mcp/humanise_mcp.py",
                "humanise/plugin.json",
                "humanise/README.md",
                "humanise/LICENSE",
                "humanise/skills/humanise/SKILL.md",
                "humanise/skills/humanise/LICENSE",
                "humanise/skills/humanise/references/patterns.md",
                "humanise/skills/humanise/scripts/lint.py",
                "humanise/skills/humanise/scripts/meaning_diff.py",
                "humanise/skills/humanise/scripts/integrity_check.py",
                "humanise/skills/humanise/scripts/hook_runner.py",
                "humanise/skills/humanise/scripts/disclosure.py",
                "humanise/skills/humanise/scripts/docx_redline.py",
                "humanise/skills/humanise/scripts/humanise.py",
                "humanise/skills/humanise/scripts/humanise_mcp.py",
                "humanise/skills/humanise/scripts/plugin_host.py",
                "humanise/skills/humanise/scripts/hygiene.py",
                "humanise/skills/humanise/scripts/metadata_check.py",
                "humanise/skills/humanise/scripts/similarity.py",
                "humanise/skills/humanise/scripts/humanise_api.py",
                "humanise/skills/humanise/schemas/plugin.schema.json",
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
            self.assertEqual(portable_manifest, (ROOT / "plugin.json").read_bytes())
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
            legacy = ROOT / "platforms" / app_id / Path(skill_rel) / "humanise"
            self.assertFalse(legacy.exists(), f"legacy platform copy must not be committed: {app_id}")
            self.assertFalse(legacy.is_symlink(), f"legacy platform link must not be committed: {app_id}")

        plugin_zip = (ROOT / "dist" / "humanise-plugin.zip").read_bytes()
        self.assertEqual((ROOT / "platforms" / "claude-desktop" / "humanise-plugin.zip").read_bytes(), plugin_zip)

        for removed in ("gemini-cli", "github-copilot"):
            self.assertFalse((ROOT / "platforms" / removed).exists(), f"removed platform folder still exists: {removed}")
            self.assertNotIn(f"platforms/{removed}", index)

        antigravity = ROOT / "platforms" / "antigravity"
        self.assertFalse((antigravity / ".agents").exists(), "Antigravity local copy must come from skills/humanise")
        antigravity_readme = (antigravity / "README.md").read_text(encoding="utf-8")
        self.assertIn(".agents/skills", antigravity_readme)
        self.assertIn("legacy `.agent/skills`", antigravity_readme)
        self.assertIn("skills/humanise", antigravity_readme)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            outputs = installer.build_platform_bundles(
                tmp_path,
                web_skill_md=web_raw.decode("utf-8"),
                plugin_zip_source=ROOT / "dist" / "humanise-plugin.zip",
            )
            self.assertEqual(len(outputs), len(installer.PLATFORM_WEB_APPS) + 1)
            for app_id, skill_rel in installer.PLATFORM_LOCAL_DIRS:
                built = tmp_path / "platforms" / app_id / Path(skill_rel) / "humanise"
                self.assertFalse(built.exists())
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
            codex_dir = Path(tmp) / ".codex" / "agents"
            expected = sorted(f"{spec['codex']}.toml" for spec in installer.SPECIALISTS)
            self.assertEqual(sorted(p.name for p in codex_dir.glob("humanise_*.toml")), expected)
            self.assertTrue((codex_dir / "humanise_academic.toml").is_file())

    def test_codex_agents_detection_dry_run_backup_and_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = tmp_path / "home"
            codex_dir = home / ".codex" / "agents"
            codex_dir.mkdir(parents=True)
            (codex_dir / "custom.toml").write_text("keep me", encoding="utf-8")
            (codex_dir / "humanise_academic.toml").write_text("old agent", encoding="utf-8")
            (codex_dir / "humanise_stale.toml").write_text("stale", encoding="utf-8")
            backup_root = tmp_path / "backups"
            env = {
                **os.environ,
                "HOME": str(home),
                "USERPROFILE": str(home),
                "HUMANISE_BACKUP_DIR": str(backup_root),
            }
            project = tmp_path / "project"
            project.mkdir()
            base = [sys.executable, str(INSTALL_PATH)]
            dry = subprocess.run(base + ["--dry-run"], cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(dry.returncode, 0, dry.stderr + dry.stdout)
            self.assertIn("would install", dry.stdout)
            self.assertIn("Codex custom agents", dry.stdout)
            self.assertFalse((home / ".agents").exists(), "dry run must not write skill folders")
            self.assertEqual((codex_dir / "humanise_academic.toml").read_text(encoding="utf-8"), "old agent")
            proc = subprocess.run(base + ["--backup"], cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertTrue((home / ".agents" / "skills" / "humanise" / "SKILL.md").is_file())
            expected = sorted(f"{spec['codex']}.toml" for spec in installer.SPECIALISTS)
            self.assertEqual(sorted(p.name for p in codex_dir.glob("humanise_*.toml")), expected)
            self.assertEqual((codex_dir / "custom.toml").read_text(encoding="utf-8"), "keep me")
            self.assertEqual(
                (codex_dir / "humanise_academic.toml").read_bytes(),
                (SKILL_DIR / "agents" / "humanise_academic.toml").read_bytes(),
            )
            backups = sorted(backup_root.glob("humanise-codex-agents-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / "humanise_academic.toml").read_text(encoding="utf-8"), "old agent")
            self.assertEqual((backups[0] / "humanise_stale.toml").read_text(encoding="utf-8"), "stale")
            proc = subprocess.run(base + ["--uninstall"], cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertFalse((home / ".agents" / "skills" / "humanise").exists())
            self.assertEqual(list(codex_dir.glob("humanise_*.toml")), [])
            self.assertEqual((codex_dir / "custom.toml").read_text(encoding="utf-8"), "keep me")

    def test_manifest_drives_build_and_release_hashes(self):
        manifest = json.loads((ROOT / "config" / "humanise.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "humanise")
        self.assertEqual(manifest["version"], "0.1.7")
        self.assertEqual(len(manifest["specialists"]), 11)
        self.assertEqual(manifest["skill_path"], "skills/humanise")
        release = json.loads((ROOT / "config" / "release-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(release["version"], manifest["version"])
        self.assertIn("dist/humanise.zip", release["artifacts"])
        self.assertIn("dist/humanise.tar.gz", release["artifacts"])
        self.assertIn("dist/humanise-plugin.zip", release["artifacts"])
        self.assertIn("skills/humanise/agents/humanise_academic.toml", release["artifacts"])
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "build.py"), "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("[build] PASS", proc.stdout)

    def test_portable_agent_plugin_manifest(self):
        manifest = json.loads((ROOT / "config" / "humanise.json").read_text(encoding="utf-8"))
        portable = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        allowed = {
            "$schema", "name", "version", "displayName", "description", "author",
            "homepage", "repository", "license", "privacyPolicyUrl", "termsOfServiceUrl",
            "keywords", "extensions",
        }
        self.assertEqual(set(portable), {
            "$schema", "name", "version", "displayName", "description", "author",
            "homepage", "repository", "license", "keywords",
        })
        self.assertTrue(set(portable).issubset(allowed))
        self.assertEqual(portable["$schema"], "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json")
        self.assertEqual(portable["name"], manifest["name"])
        self.assertEqual(portable["version"], manifest["version"])
        self.assertEqual(portable["displayName"], manifest["display_name"])
        self.assertEqual(portable["author"], manifest["author"])
        self.assertEqual(portable["license"], manifest["license"])
        self.assertEqual(portable["keywords"], manifest["keywords"])
        self.assertTrue((ROOT / "skills" / portable["name"] / "SKILL.md").is_file())

    def test_release_workflow_stages_unique_assets_after_release_gate(self):
        workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn('tags:', workflow)
        self.assertIn("scripts/release_check.py", workflow)
        self.assertIn("sha256sum", workflow)
        staged = re.findall(r"release-assets/([A-Za-z0-9._-]+)", workflow)
        self.assertEqual(len(staged), 11)
        self.assertEqual(len(staged), len(set(staged)), "release asset names must be unique")
        for asset in (
            "humanise.zip",
            "humanise.tar.gz",
            "humanise-plugin.zip",
            "humanise-gemini.zip",
            "humanise-gemini-SKILL.md",
            "humanise-prompt.md",
            "humanise-core-SKILL.md",
            "humanise-pack-academic-research.md",
            "humanise-pack-legal-finance.md",
            "humanise-pack-comms-content.md",
            "release-manifest.json",
        ):
            self.assertIn(asset, workflow)
        self.assertIn("SHA256SUMS.txt", workflow)

    def test_project_install_copy_mode_and_link_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            env = {**os.environ, "HOME": str(Path(tmp) / "home"), "USERPROFILE": str(Path(tmp) / "home")}
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--project", "--copy"],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            claude = project / ".claude" / "skills" / "humanise"
            self.assertTrue((claude / "SKILL.md").is_file())
            self.assertFalse(claude.is_symlink(), "--copy must create real directories")
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--project"],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            canonical = (project / ".agents" / "skills" / "humanise").resolve()
            self.assertTrue((canonical / "SKILL.md").is_file())
            if os.name != "nt" or claude.is_symlink():
                self.assertTrue(claude.is_symlink(), "default install links to .agents/skills when supported")
                self.assertEqual(claude.resolve(), canonical)
            else:
                self.assertTrue((claude / "SKILL.md").is_file(), "Windows without link support falls back to copy")
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--project", "--uninstall"],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertFalse(canonical.exists())
            self.assertFalse(claude.exists() or claude.is_symlink())

    def test_codex_agents_not_installed_when_codex_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = tmp_path / "home"
            home.mkdir()
            project = tmp_path / "project"
            project.mkdir()
            empty_bin = tmp_path / "empty-bin"
            empty_bin.mkdir()
            env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "PATH": str(empty_bin)}
            proc = subprocess.run([sys.executable, str(INSTALL_PATH)], cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertFalse((home / ".codex" / "agents").exists(), "must not invent a Codex install when Codex is absent")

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
            for archive in (dist_skill, dist_plugin):
                with zipfile.ZipFile(archive) as zf:
                    bad = [name for name in zf.namelist() if not name.endswith((".png", ".pdf")) and b"\r\n" in zf.read(name)]
                    self.assertEqual(bad, [], f"ZIP text entries must use LF: {archive.name}")

    def test_committed_web_packages_are_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            folder, zip_path, prompt_path = installer.build_gemini_package(dist)
            committed = ROOT / "dist" / "gemini" / "humanise" / "SKILL.md"
            self.assertTrue(committed.is_file(), "missing dist/gemini/humanise/SKILL.md; run scripts/install.py --gemini --zip")
            self.assertEqual(committed.read_bytes(), (folder / "SKILL.md").read_bytes(), "dist/gemini single file is stale")
            self.assertEqual((ROOT / "dist" / "gemini" / "humanise.zip").read_bytes(), zip_path.read_bytes(), "dist/gemini/humanise.zip is stale")
            self.assertEqual((ROOT / "dist" / "humanise-prompt.md").read_bytes(), prompt_path.read_bytes(), "dist/humanise-prompt.md is stale")

    def test_core_edition_and_domain_packs_are_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            core_path = installer.build_core_package(dist)
            pack_paths = installer.build_domain_packs(dist)
            committed_core = ROOT / "dist" / "core" / "SKILL.md"
            self.assertTrue(committed_core.is_file(), "missing dist/core/SKILL.md; run scripts/install.py --gemini --zip")
            self.assertEqual(committed_core.read_bytes(), core_path.read_bytes(), "dist/core/SKILL.md is stale")
            self.assertLessEqual(len(committed_core.read_bytes()), sizes.CORE_EDITION_BYTE_CAP)
            committed_packs = sorted((ROOT / "dist" / "packs").glob("*.md"))
            self.assertEqual({p.name for p in committed_packs}, {"academic-research.md", "legal-finance.md", "comms-content.md"})
            self.assertEqual({p.name for p in pack_paths}, {p.name for p in committed_packs})
            for path in pack_paths:
                committed = ROOT / "dist" / "packs" / path.name
                self.assertEqual(committed.read_bytes(), path.read_bytes(), f"dist/packs/{path.name} is stale")
                self.assertLessEqual(len(committed.read_bytes()), sizes.PACK_BYTE_CAP)
                text = committed.read_text(encoding="utf-8")
                self.assertNotIn("\u2014", text)
            core_text = committed_core.read_text(encoding="utf-8")
            for needle in ("Rule number one: never invent anything", "## Commands and modes", "| `init` |", "| `checklist` |", "## Triage and meaning lock", "## Integrity audit", "## Voice profile template", "## Message layout and names"):
                self.assertIn(needle, core_text)
            academic = (ROOT / "dist" / "packs" / "academic-research.md").read_text(encoding="utf-8")
            legal = (ROOT / "dist" / "packs" / "legal-finance.md").read_text(encoding="utf-8")
            comms = (ROOT / "dist" / "packs" / "comms-content.md").read_text(encoding="utf-8")
            self.assertIn("Academic writing specialist", academic)
            self.assertIn("Source integrity specialist", academic)
            self.assertIn("Voice and rhythm specialist", academic)
            self.assertIn("Legal writing specialist", legal)
            self.assertIn("Finance writing specialist", legal)
            for title in ("Social media specialist", "Copywriting specialist", "Blog and website specialist", "Email and workplace specialist", "Technical documentation specialist", "Fiction and narrative specialist"):
                self.assertIn(title, comms)

    def test_print_mcp_config_and_doctor_passthrough(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            expected_python = str(Path(sys.executable).resolve())
            expected_server = str((ROOT / "mcp" / "humanise_mcp.py").resolve())
            env = {**os.environ, "HERMES_HOME": str(cwd / "hermes-home")}
            for app in ("opencode", "claude", "cursor", "codex", "antigravity", "hermes"):
                with self.subTest(app=app):
                    proc = subprocess.run(
                        [sys.executable, str(INSTALL_PATH), "--print-mcp-config", app],
                        cwd=str(cwd),
                        env=env,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        check=False,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
                    if app == "hermes":
                        expected_app_server = str((cwd / "hermes-home" / "skills" / "humanise" / "scripts" / "humanise_mcp.py").resolve())
                    else:
                        expected_app_server = expected_server
                    self.assertIn(json.dumps(expected_python), proc.stdout)
                    self.assertIn(json.dumps(expected_app_server), proc.stdout)
                    self.assertNotIn('"python3"', proc.stdout)
                    if app == "codex":
                        self.assertIn("[mcp_servers.humanise]", proc.stdout)
                        self.assertIn("command =", proc.stdout)
                    else:
                        payload = json.loads(proc.stdout)
                        if app == "opencode":
                            server = payload["mcp"]["servers"]["humanise"]
                            self.assertEqual(server["command"], [expected_python, expected_app_server])
                        else:
                            server = payload["mcpServers"]["humanise"]
                            self.assertEqual(server["command"], expected_python)
                            self.assertEqual(server["args"], [expected_app_server])
            self.assertEqual(list(cwd.iterdir()), [], "--print-mcp-config must not write files")

            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--doctor", "--json"],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            report = json.loads(proc.stdout)
            self.assertTrue(report["healthy"])
            self.assertTrue(report["mcp_server"]["reachable"])
            self.assertEqual(set(report["scripts"]), {"lint", "diff", "audit", "disclose", "redline", "hygiene", "metadata", "similarity"})

    def test_user_skill_roots_cover_platforms(self):
        home = Path("/home/example")
        never = lambda name: False
        base = [home / ".agents" / "skills", home / ".claude" / "skills", installer.hermes_home(home, {}) / "skills"]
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
        self.assertNotIn(home / "AppData" / "Local" / "hermes" / "skills", override)
        expected_fallback = (
            home / "AppData" / "Local" / "hermes" if os.name == "nt" else home / ".hermes"
        )
        self.assertEqual(installer.hermes_home(home, {}), expected_fallback)
        if os.name == "nt":
            self.assertEqual(installer.hermes_home(home, {"LOCALAPPDATA": str(home / "Local")}), home / "AppData" / "Local" / "hermes")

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
            expected_claude = {f"{spec['claude']}.md" for spec in installer.SPECIALISTS}
            expected_codex = {f"{spec['codex']}.toml" for spec in installer.SPECIALISTS}
            self.assertEqual({path.name for path in (ROOT / "agents").glob("humanise-*.md")}, expected_claude)
            self.assertEqual({path.name for path in (SKILL_DIR / "agents").glob("humanise_*.toml")}, expected_codex)

    def test_core_rules_propagate_to_every_generated_target(self):
        shared = installer.shared_agent_rules()
        self.assertIn("Rule number one: never invent anything", shared)
        self.assertIn("Message layout and names", shared)
        text_paths = (
            list(sorted((ROOT / "agents").glob("humanise-*.md")))
            + list(sorted((SKILL_DIR / "agents").glob("humanise_*.toml")))
            + [
                ROOT / "dist" / "humanise-prompt.md",
                ROOT / "dist" / "core" / "SKILL.md",
                ROOT / "dist" / "gemini" / "humanise" / "SKILL.md",
                *sorted((ROOT / "dist" / "packs").glob("*.md")),
                ROOT / "platforms" / "gemini-web-app" / "SKILL.md",
                ROOT / "platforms" / "grok-web-app" / "SKILL.md",
            ]
        )
        self.assertGreaterEqual(len(text_paths), 25)
        for path in text_paths:
            text = path.read_text(encoding="utf-8")
            self.assertIn("Rule number one: never invent anything", text, path.as_posix())
            self.assertIn("Message layout and names", text, path.as_posix())
            if path in (
                ROOT / "platforms" / "gemini-web-app" / "SKILL.md",
                ROOT / "platforms" / "grok-web-app" / "SKILL.md",
            ):
                self.assertIn("# Appendix G: Message layout and names", path.read_text(encoding="utf-8"), path.as_posix())
        self.assertTrue((SKILL_DIR / "references" / "formatting.md").is_file())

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
            self.assertLess(len(text), 120_000, "compact web edition stays under the maintained 120,000-character budget")
            self.assertLess(len(raw), 10 * 1024 * 1024)
            self.assertNotIn("**Before:**", text, "web edition drops full pattern examples")
            self.assertNotIn("Subagent brief", text, "web edition drops subagent briefs")
            self.assertIn("compact single-file edition", text)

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
                "# Appendix G: Message layout and names", "Rule number one: never invent anything",
                "Message layout and names", "one blank line around blocks",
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
            "README.md", "docs/INSTALL.md", "CHANGELOG.md", ".github/CONTRIBUTING.md", ".github/SECURITY.md", "CITATION.cff",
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
            "/.cursor/", "/.grok/", "/.hermes/", "VOICE.md", "benchmark/held-out/", "benchmark/results/private/",
        ):
            self.assertIn(entry, lines, f"{entry} must be ignored")
        platform_samples = [
            "platforms/gemini-web-app/SKILL.md",
            "platforms/grok-web-app/SKILL.md",
            "platforms/claude-desktop/humanise-plugin.zip",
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
        self.assertIn("## [0.1.7] - 2026-12-23", changelog)
        self.assertIn("## [0.1.5] - 2026-12-22", changelog)
        self.assertIn("## [0.1.4] - 2026-12-21", changelog)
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
            self.assertIn("humanise.py", text)
            self.assertIn("doctor", text)
            self.assertIn("--update" if text is sh else "-Update", text)
            self.assertIn("HERMES_HOME", text)
            self.assertIn("CODEX_HOME", text)
            self.assertIn("not auto-updated by npm or npx", text)
            self.assertNotIn("copilot", text.lower())
            self.assertNotIn("gemini cli", text.lower())



class InstallerFrictionPoints(unittest.TestCase):
    def base_env(self, home: Path, tmp: Path) -> dict:
        env = dict(os.environ)
        env.update({
            "HOME": str(home),
            "USERPROFILE": str(home),
            "HUMANISE_HOME": str(home),
            "XDG_CONFIG_HOME": str(tmp / "xdg"),
            "HERMES_HOME": str(tmp / "hermes-home"),
            "CODEX_HOME": str(tmp / "codex-home"),
            "LOCALAPPDATA": str(tmp / "AppData" / "Local"),
        })
        return env

    def test_hermes_home_install_uninstall_and_mcp_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = tmp_path / "home"
            home.mkdir()
            custom_hermes = tmp_path / "mnt" / "hermes-home"
            env = self.base_env(home, tmp_path)
            env["HERMES_HOME"] = str(custom_hermes)
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--all", "--copy"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertTrue((custom_hermes / "skills" / "humanise" / "SKILL.md").is_file())
            self.assertFalse((home / ".hermes" / "skills" / "humanise").exists())
            config = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--print-mcp-config", "hermes"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(config.returncode, 0, config.stderr + config.stdout)
            payload = json.loads(config.stdout)
            server = payload["mcpServers"]["humanise"]
            self.assertEqual(
                Path(server["args"][0]).resolve(),
                (custom_hermes / "skills" / "humanise" / "scripts" / "humanise_mcp.py").resolve(),
            )
            uninstall = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--all", "--uninstall"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(uninstall.returncode, 0, uninstall.stderr + uninstall.stdout)
            self.assertFalse((custom_hermes / "skills" / "humanise").exists())

    def test_codex_home_update_and_uninstall_only_humanise_agents(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = tmp_path / "home"
            home.mkdir()
            env = self.base_env(home, tmp_path)
            codex_agents = tmp_path / "codex-home" / "agents"
            codex_agents.mkdir(parents=True)
            (codex_agents / "custom.toml").write_text("keep me", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH)],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            expected = sorted(f"{spec['codex']}.toml" for spec in installer.SPECIALISTS)
            self.assertEqual(sorted(p.name for p in codex_agents.glob("humanise_*.toml")), expected)
            (codex_agents / "humanise_academic.toml").write_text("stale agent", encoding="utf-8")
            (codex_agents / "humanise_stale.toml").write_text("stale extra", encoding="utf-8")
            update = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--update"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(update.returncode, 0, update.stderr + update.stdout)
            self.assertEqual(
                (codex_agents / "humanise_academic.toml").read_bytes(),
                (SKILL_DIR / "agents" / "humanise_academic.toml").read_bytes(),
            )
            self.assertFalse((codex_agents / "humanise_stale.toml").exists())
            self.assertEqual((codex_agents / "custom.toml").read_text(encoding="utf-8"), "keep me")
            uninstall = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--uninstall"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(uninstall.returncode, 0, uninstall.stderr + uninstall.stdout)
            self.assertEqual(list(codex_agents.glob("humanise_*.toml")), [])
            self.assertEqual((codex_agents / "custom.toml").read_text(encoding="utf-8"), "keep me")

    def test_legacy_paths_warn_and_clean_legacy_removes_only_legacy_copies(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = tmp_path / "home"
            home.mkdir()
            env = self.base_env(home, tmp_path)
            legacy_one = home / ".gemini" / "skills" / "humanise"
            legacy_two = home / ".gemini" / "antigravity" / "skills" / "humanise"
            legacy_one.mkdir(parents=True)
            legacy_two.mkdir(parents=True)
            (legacy_one / "LOCAL.txt").write_text("old", encoding="utf-8")
            (legacy_two / "LOCAL.txt").write_text("old", encoding="utf-8")
            sibling = home / ".gemini" / "skills" / "other.txt"
            sibling.write_text("keep me", encoding="utf-8")
            dry = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--dry-run"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(dry.returncode, 0, dry.stderr + dry.stdout)
            self.assertIn("Legacy Gemini/Antigravity humanise folders found", dry.stdout)
            self.assertIn(str(legacy_one), dry.stdout)
            self.assertIn(str(legacy_two), dry.stdout)
            self.assertIn("--clean-legacy", dry.stdout)
            self.assertIn("Remove manually:", dry.stdout)
            self.assertTrue((legacy_one / "LOCAL.txt").is_file())
            self.assertTrue((legacy_two / "LOCAL.txt").is_file())
            clean = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--clean-legacy"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(clean.returncode, 0, clean.stderr + clean.stdout)
            self.assertIn("removed legacy copy", clean.stdout)
            self.assertFalse(legacy_one.exists())
            self.assertFalse(legacy_two.exists())
            self.assertEqual(sibling.read_text(encoding="utf-8"), "keep me")
            self.assertFalse((home / ".agents").exists(), "--clean-legacy must not install copies")

    def test_update_refreshes_all_detected_copies_and_prints_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = tmp_path / "home"
            home.mkdir()
            env = self.base_env(home, tmp_path)
            installed = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--all", "--copy"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(installed.returncode, 0, installed.stderr + installed.stdout)
            copies = [
                home / ".agents" / "skills" / "humanise",
                home / ".claude" / "skills" / "humanise",
                tmp_path / "hermes-home" / "skills" / "humanise",
                tmp_path / "xdg" / "opencode" / "skills" / "humanise",
                home / ".gemini" / "config" / "skills" / "humanise",
                home / ".grok" / "skills" / "humanise",
            ]
            for copy in copies:
                self.assertTrue((copy / "SKILL.md").is_file(), copy)
                (copy / "LOCAL-STALE.txt").write_text("stale", encoding="utf-8")
            codex_agents = tmp_path / "codex-home" / "agents"
            self.assertTrue((codex_agents / "humanise_academic.toml").is_file())
            (codex_agents / "humanise_academic.toml").write_text("stale", encoding="utf-8")
            update = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--update"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(update.returncode, 0, update.stderr + update.stdout)
            expected_skill = installer._normalized_bytes(SKILL_DIR / "SKILL.md")
            for copy in copies:
                self.assertEqual((copy / "SKILL.md").read_bytes(), expected_skill, copy)
                self.assertFalse((copy / "LOCAL-STALE.txt").exists(), copy)
            self.assertEqual(
                (codex_agents / "humanise_academic.toml").read_bytes(),
                (SKILL_DIR / "agents" / "humanise_academic.toml").read_bytes(),
            )
            self.assertIn("Updates:", update.stdout)
            self.assertIn("not auto-updated by npm or npx", update.stdout)
            self.assertIn("python scripts/install.py --update", update.stdout)
            self.assertIn("npx skills add withkeshav/humanise", update.stdout)
            self.assertIn("humanise_*.toml", update.stdout)

    def test_all_install_reports_target_reasons_and_links_when_supported(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = tmp_path / "home"
            home.mkdir()
            env = self.base_env(home, tmp_path)
            dry = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--all", "--dry-run"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(dry.returncode, 0, dry.stderr + dry.stdout)
            self.assertIn("shared canonical path read by Codex, OpenCode, Cursor, Grok, and Antigravity", dry.stdout)
            self.assertIn("tool-specific path for Claude Code", dry.stdout)
            self.assertIn("tool-specific path for Hermes Agent (HERMES_HOME)", dry.stdout)
            self.assertIn("tool-specific path for OpenCode", dry.stdout)
            conflict = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--all", "--copy", "--symlink", "--dry-run"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(conflict.returncode, 2)
            self.assertIn("--copy and --symlink/--link cannot be combined", conflict.stderr)
            actual = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--all", "--symlink"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(actual.returncode, 0, actual.stderr + actual.stdout)
            canonical = home / ".agents" / "skills" / "humanise"
            claude = home / ".claude" / "skills" / "humanise"
            self.assertTrue((canonical / "SKILL.md").is_file())
            if os.name != "nt":
                self.assertTrue(claude.is_symlink(), actual.stdout)
                self.assertEqual(claude.resolve(), canonical.resolve())
                self.assertIn("->", actual.stdout)
            else:
                self.assertTrue((claude / "SKILL.md").is_file(), actual.stdout)

    def test_git_tracked_config_warning_and_skip_git_repos(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "xdg" / "opencode"
            git_dir = repo / ".git"
            git_dir.mkdir(parents=True)
            (git_dir / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            before = {
                p.relative_to(repo).as_posix(): p.read_bytes()
                for p in sorted(repo.rglob("*")) if p.is_file()
            }
            home = tmp_path / "home"
            home.mkdir()
            env = self.base_env(home, tmp_path)
            proc = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--all"],
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertIn("inside git repository", proc.stdout)
            self.assertIn(".git/info/exclude", proc.stdout)
            self.assertIn("--skip-git-repos", proc.stdout)
            self.assertTrue((home / ".agents" / "skills" / "humanise" / "SKILL.md").is_file())
            self.assertTrue((repo / "skills" / "humanise" / "SKILL.md").is_file())
            after = {
                p.relative_to(repo).as_posix(): p.read_bytes()
                for p in sorted(repo.rglob("*"))
                if p.is_file() and ".git" in p.relative_to(repo).parts
            }
            self.assertEqual(
                before,
                after,
                "installer must never modify the user's git repository metadata",
            )
            self.assertFalse((repo / ".gitignore").exists())

            home2 = tmp_path / "home2"
            home2.mkdir()
            env2 = self.base_env(home2, tmp_path / "second")
            repo2 = tmp_path / "second" / "xdg" / "opencode"
            (repo2 / ".git").mkdir(parents=True)
            (repo2 / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            skip = subprocess.run(
                [sys.executable, str(INSTALL_PATH), "--all", "--skip-git-repos"],
                env=env2,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(skip.returncode, 0, skip.stderr + skip.stdout)
            self.assertIn("skipped", skip.stdout)
            self.assertIn("--skip-git-repos", skip.stdout)
            self.assertTrue((home2 / ".agents" / "skills" / "humanise" / "SKILL.md").is_file())
            self.assertFalse((repo2 / "skills" / "humanise").exists())
            self.assertEqual(
                (repo2 / ".git" / "HEAD").read_text(encoding="utf-8"),
                "ref: refs/heads/main\n",
            )


class InstallerTrust(unittest.TestCase):
    def test_installer_trust_and_scope_documented(self):
        install = (ROOT / "docs" / "INSTALL.md").read_text(encoding="utf-8")
        for needle in (
            "Confirm install scope with the user before writing outside the current project",
            "What is not verified",
            "no GPG signature",
            "different digests",
            "HUMANISE_REF",
            "HUMANISE_SHA256",
            "after download and before extraction",
            "SHA256SUMS.txt",
            "--allow-source-fallback",
            "HUMANISE_ALLOW_SOURCE_FALLBACK",
        ):
            self.assertIn(needle, install)
        sh = (ROOT / "install.sh").read_text(encoding="utf-8")
        ps = (ROOT / "install.ps1").read_text(encoding="utf-8")
        self.assertIn("--sha256", sh)
        self.assertIn("--ref", sh)
        self.assertIn(".tar.gz", sh)
        self.assertIn("SHA-256 mismatch", sh)
        self.assertIn("releases/latest/download", sh)
        self.assertIn("SHA256SUMS.txt", sh)
        self.assertIn("--allow-source-fallback", sh)
        self.assertIn('REF="${HUMANISE_REF:-latest}"', sh)
        self.assertIn("-Sha256", ps)
        self.assertIn("-Ref", ps)
        self.assertIn("-AllowSourceFallback", ps)
        self.assertIn(".zip", ps)
        self.assertIn("SHA-256 mismatch", ps)
        self.assertIn("releases/latest/download", ps)
        self.assertIn("SHA256SUMS.txt", ps)
        self.assertIn('else { "latest" }', ps)
        self.assertIn("source archive without a pinned SHA-256", sh)
        self.assertIn("unsafe member paths", sh)
        self.assertIn("links or special entries", sh)
        self.assertIn("source archive without a pinned SHA-256", ps)
        self.assertIn("System.IO.Compression.ZipFile", ps)
        self.assertIn("Refusing archive with unsafe member path", ps)

    @unittest.skipUnless(
        sys.platform != "win32" or (os.name == "nt" and shutil.which("sh")),
        "requires a POSIX sh shell for the shell installer test",
    )
    def test_install_sh_pinning_and_checksum_end_to_end(self):
        sh_bin = shutil.which("sh")
        if not sh_bin:
            self.skipTest("sh not available")
        for needed in ("curl", "tar"):
            if not shutil.which(needed):
                self.skipTest(f"{needed} not available")
        import tarfile
        import hashlib

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo_root = tmp_path / "archive" / "humanise-v9.9.9"
            target_skill = repo_root / "skills" / "humanise"
            shutil.copytree(SKILL_DIR, target_skill)
            archive = tmp_path / "fake.tar.gz"
            with tarfile.open(archive, "w:gz") as tf:
                tf.add(repo_root, arcname="humanise-v9.9.9")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            bin_dir = tmp_path / "installer" / "bin"
            bin_dir.mkdir(parents=True)
            url_log = tmp_path / "url.log"
            fake_curl = bin_dir / "curl"
            fake_curl.write_text(
                "#!/bin/sh\n"
                "out=\"\"\n"
                "url=\"\"\n"
                "while [ \"$#\" -gt 0 ]; do\n"
                "  case \"$1\" in\n"
                "    -o) shift; out=\"$1\" ;;\n"
                "    http*) url=\"$1\" ;;\n"
                "  esac\n"
                "  shift\n"
                "done\n"
                "printf '%s\\n' \"$url\" >> \"$URL_LOG\"\n"
                "if [ \"${FAIL_RELEASE:-0}\" = \"1\" ]; then\n"
                "  case \"$url\" in *\"/releases/\"*) exit 22 ;; esac\n"
                "fi\n"
                "case \"$url\" in\n"
                "  */SHA256SUMS.txt) printf '%s  humanise.tar.gz\\n' \"$FAKE_DIGEST\" > \"$out\" ;;\n"
                "  *) cp \"$FAKE_ARCHIVE\" \"$out\" ;;\n"
                "esac\n",
                encoding="utf-8",
            )
            fake_curl.chmod(0o755)
            wrapper = tmp_path / "installer" / "run.sh"
            wrapper.write_text(
                "#!/bin/sh\n"
                "HERE=$(CDPATH= cd -- \"$(dirname -- \"$0\")\" && pwd)\n"
                "PATH=\"$HERE/bin:$PATH\"\n"
                "export PATH\n"
                "exec sh \"$HERE/install.sh\" \"$@\"\n",
                encoding="utf-8",
            )
            wrapper.chmod(0o755)
            env = {
                **os.environ,
                "HOME": str(tmp_path / "home"),
                "HUMANISE_HOME": str(tmp_path / "home"),
                "FAKE_ARCHIVE": str(archive),
                "URL_LOG": str(url_log),
            }
            project = tmp_path / "project"
            project.mkdir()
            codex_dir = project / ".codex" / "agents"
            codex_dir.mkdir(parents=True)
            (codex_dir / "humanise_academic.toml").write_text("old agent", encoding="utf-8")
            (codex_dir / "custom.toml").write_text("keep me", encoding="utf-8")
            backup_root = tmp_path / "backups"
            env = {
                **os.environ,
                "HOME": str(tmp_path / "home"),
                "HUMANISE_HOME": str(tmp_path / "home"),
                "HUMANISE_BACKUP_DIR": str(backup_root),
                "FAKE_ARCHIVE": str(archive),
                "FAKE_DIGEST": digest,
                "URL_LOG": str(url_log),
            }
            script = tmp_path / "installer" / "install.sh"
            script.parent.mkdir(parents=True, exist_ok=True)
            script.write_text((ROOT / "install.sh").read_text(encoding="utf-8"), encoding="utf-8")
            wrong = "0" * 64
            proc = subprocess.run(
                [sh_bin, str(wrapper), "--project", "--ref", "v9.9.9", "--sha256", wrong],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("SHA-256 mismatch", proc.stderr)
            self.assertIn("/releases/download/v9.9.9/humanise.tar.gz", url_log.read_text(encoding="utf-8"))
            self.assertFalse((project / ".agents" / "skills" / "humanise").exists(), "mismatch must stop before extraction")
            self.assertEqual((codex_dir / "humanise_academic.toml").read_text(encoding="utf-8"), "old agent")

            proc = subprocess.run(
                [sh_bin, str(wrapper), "--project", "--ref", "v9.9.9", "--sha256", digest, "--backup"],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("Verified SHA-256", proc.stdout)
            for rel in (".agents/skills/humanise", ".claude/skills/humanise", ".grok/skills/humanise"):
                self.assertTrue((project / rel / "SKILL.md").is_file(), rel)
            self.assertTrue((project / ".codex" / "agents" / "humanise_academic.toml").is_file())
            self.assertEqual((codex_dir / "custom.toml").read_text(encoding="utf-8"), "keep me")
            backups = sorted(backup_root.glob("humanise-codex-agents-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / "humanise_academic.toml").read_text(encoding="utf-8"), "old agent")

            proc = subprocess.run(
                [sh_bin, str(wrapper), "--project", "--uninstall"],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertFalse((project / ".agents" / "skills" / "humanise").exists())
            self.assertEqual(list(codex_dir.glob("humanise_*.toml")), [])
            self.assertEqual((codex_dir / "custom.toml").read_text(encoding="utf-8"), "keep me")

            url_log.write_text("", encoding="utf-8")
            proc = subprocess.run(
                [sh_bin, str(wrapper), "--project"],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("Verified SHA-256", proc.stdout)
            urls = url_log.read_text(encoding="utf-8")
            self.assertIn("/releases/latest/download/humanise.tar.gz", urls)
            self.assertIn("/releases/latest/download/SHA256SUMS.txt", urls)
            self.assertTrue((project / ".agents" / "skills" / "humanise" / "SKILL.md").is_file())

            url_log.write_text("", encoding="utf-8")
            dry = subprocess.run(
                [sh_bin, str(wrapper), "--project", "--dry-run", "--ref", "v9.9.9"],
                cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertIn("would install", dry.stdout)
            self.assertEqual(url_log.read_text(encoding="utf-8"), "", "dry run must not download")

            fail_env = dict(env, FAIL_RELEASE="1")
            url_log.write_text("", encoding="utf-8")
            failed = subprocess.run(
                [sh_bin, str(wrapper), "--project", "--ref", "v9.9.9"],
                cwd=project, env=fail_env, capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("refusing an unverified source-archive fallback", failed.stderr)
            self.assertNotIn("/archive/", url_log.read_text(encoding="utf-8"))

            url_log.write_text("", encoding="utf-8")
            opted_in = subprocess.run(
                [sh_bin, str(wrapper), "--project", "--ref", "v9.9.9", "--allow-source-fallback"],
                cwd=project, env=fail_env, capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(opted_in.returncode, 0, opted_in.stdout + opted_in.stderr)
            self.assertIn("warning", opted_in.stderr.lower())
            self.assertIn("/archive/v9.9.9.tar.gz", url_log.read_text(encoding="utf-8"))

    @unittest.skipUnless(sys.platform == "win32", "Windows PowerShell installer test")
    def test_powershell_installer_local_source_dry_run_and_project_install(self):
        if not shutil.which("powershell"):
            self.skipTest("powershell not available")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            project = tmp_path / "project"
            project.mkdir()
            env = {**os.environ, "HOME": str(tmp_path / "home"), "USERPROFILE": str(tmp_path / "home"), "HUMANISE_BACKUP_DIR": str(tmp_path / "backups")}
            codex_dir = project / ".codex" / "agents"
            codex_dir.mkdir(parents=True)
            (codex_dir / "humanise_academic.toml").write_text("old agent", encoding="utf-8")
            (codex_dir / "custom.toml").write_text("keep me", encoding="utf-8")
            cmd = [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(ROOT / "install.ps1"),
                "-Source",
                str(ROOT),
                "-Project",
                "-DryRun",
            ]
            proc = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("would install", proc.stdout)
            self.assertFalse((project / ".agents").exists(), "dry run must not write")
            self.assertEqual((codex_dir / "humanise_academic.toml").read_text(encoding="utf-8"), "old agent")
            cmd = cmd[:-1] + ["-Backup"]
            proc = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            for rel in (".agents/skills/humanise", ".claude/skills/humanise", ".grok/skills/humanise"):
                self.assertTrue((project / rel / "SKILL.md").is_file(), rel)
            self.assertTrue((project / ".codex" / "agents" / "humanise_academic.toml").is_file())
            self.assertEqual((codex_dir / "custom.toml").read_text(encoding="utf-8"), "keep me")
            backups = sorted((tmp_path / "backups").glob("humanise-codex-agents-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / "humanise_academic.toml").read_text(encoding="utf-8"), "old agent")
            cmd = cmd[:-1] + ["-Uninstall"]
            proc = subprocess.run(cmd, cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertFalse((project / ".agents" / "skills" / "humanise").exists())
            self.assertEqual(list(codex_dir.glob("humanise_*.toml")), [])
            self.assertEqual((codex_dir / "custom.toml").read_text(encoding="utf-8"), "keep me")


if __name__ == "__main__":
    unittest.main()
