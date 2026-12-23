#!/usr/bin/env python3
"""Build, verify, and hash Humanise artifacts from config/humanise.json.

Use:
    python -B scripts/build.py --check
    python -B scripts/build.py --write-manifest

--check builds every generated artifact in a temporary directory and compares
it with the working tree and config/release-manifest.json without changing the tree.
--write-manifest records hashes for a clean, up-to-date tree. Run
`python scripts/install.py --gemini --zip` first after editing source files,
including the generated Hermes Agent Plugins 1.0.0 compatibility package. The
source hash covers the complete skill tree, so new scripts such as
humanise.py, disclosure.py, docx_redline.py, and humanise_mcp.py are tracked and
packaged automatically. The core edition and focused domain packs are built
from the same source skill and specialist playbooks as the web edition.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
import install  # noqa: E402

MANIFEST = install.MANIFEST
SKILL_NAME = install.SKILL_NAME
RELEASE_MANIFEST = ROOT / MANIFEST["release_manifest"]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def content_hash(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for rel in sorted(files):
        data = files[rel]
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(len(data)).encode("ascii"))
        digest.update(b"\0")
        digest.update(data)
    return digest.hexdigest()


def source_tree_files() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    skill_root = ROOT / MANIFEST["skill_path"]
    for path in sorted(skill_root.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    for rel in (
        "config/humanise.json",
        "plugin.json",
        ".claude-plugin/plugin.json",
        ".claude-plugin/icon.png",
        ".mcp.json",
        "mcp.json",
        "hooks.json",
        "hooks/hooks.json",
        ".cursor-plugin/plugin.json",
        ".cursor-plugin/mcp.json",
        "mcp/humanise_mcp.py",
        "README.md",
        "LICENSE",
    ):
        files[rel] = (ROOT / rel).read_bytes()
    return files


def collect_generated(base: Path) -> dict[str, bytes]:
    """Collect only generated output paths from a base tree."""
    files: dict[str, bytes] = {}
    agents = base / "agents"
    if agents.exists():
        for path in sorted(agents.glob("humanise-*.md")):
            files[path.relative_to(base).as_posix()] = path.read_bytes()
    codex_agents = base / "skills" / SKILL_NAME / "agents"
    if codex_agents.exists():
        for path in sorted(codex_agents.glob("humanise_*.toml")):
            files[path.relative_to(base).as_posix()] = path.read_bytes()
    dist = base / "dist"
    if dist.exists():
        for path in sorted(dist.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                files[path.relative_to(base).as_posix()] = path.read_bytes()
    for app_id in install.PLATFORM_WEB_APPS:
        path = base / "platforms" / app_id / "SKILL.md"
        if path.is_file():
            files[path.relative_to(base).as_posix()] = path.read_bytes()
    plugin_copy = base / "platforms" / "claude-desktop" / f"{SKILL_NAME}-plugin.zip"
    if plugin_copy.is_file():
        files[plugin_copy.relative_to(base).as_posix()] = plugin_copy.read_bytes()
    hermes_plugin = base / "platforms" / "hermes" / "plugin"
    if hermes_plugin.exists():
        for path in sorted(hermes_plugin.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                files[path.relative_to(base).as_posix()] = path.read_bytes()
    return files


def build_expected() -> dict[str, bytes]:
    with tempfile.TemporaryDirectory() as tmp_name:
        temp = Path(tmp_name)
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            install.build_specialist_manifests(temp / "agents", temp / "skills" / SKILL_NAME / "agents", quiet=True)
            folder, zip_path, prompt_path = install.build_gemini_package(temp / "dist")
            install.build_core_package(temp / "dist")
            install.build_domain_packs(temp / "dist")
            install.build_zip(temp / "dist" / f"{SKILL_NAME}.zip")
            install.build_tar_gz(temp / "dist" / f"{SKILL_NAME}.tar.gz")
            install.build_plugin_zip(temp / "dist" / f"{SKILL_NAME}-plugin.zip")
            web_text = (temp / "dist" / "gemini" / SKILL_NAME / "SKILL.md").read_text(encoding="utf-8")
            install.build_platform_bundles(
                temp,
                web_skill_md=web_text,
                plugin_zip_source=temp / "dist" / f"{SKILL_NAME}-plugin.zip",
            )
            install.build_hermes_plugin(temp)
        return collect_generated(temp)


def check_tree(expected: dict[str, bytes]) -> list[str]:
    issues: list[str] = []
    actual = collect_generated(ROOT)
    for rel in sorted(expected):
        if rel not in actual:
            issues.append(f"missing: {rel}")
        elif actual[rel] != expected[rel]:
            issues.append(f"outdated: {rel}")
    for rel in sorted(actual):
        if rel not in expected:
            issues.append(f"extra: {rel}")
    for app_id, skill_rel in install.PLATFORM_LOCAL_DIRS:
        legacy = ROOT / "platforms" / app_id / Path(skill_rel) / SKILL_NAME
        if legacy.is_symlink() or legacy.exists():
            issues.append(f"extra: {legacy.relative_to(ROOT).as_posix()} (legacy platform copy)")
    return issues


def manifest_payload(expected: dict[str, bytes]) -> dict:
    source = source_tree_files()
    return {
        "schema_version": 1,
        "name": SKILL_NAME,
        "version": MANIFEST["version"],
        "algorithm": "SHA-256 over sorted POSIX path, NUL, byte length, NUL, content",
        "source_sha256": content_hash(source),
        "generated_sha256": content_hash(expected),
        "artifacts": {rel: sha256_bytes(expected[rel]) for rel in sorted(expected)},
    }


def verify_release_manifest(expected: dict[str, bytes]) -> list[str]:
    if not RELEASE_MANIFEST.is_file():
        return [f"missing: {RELEASE_MANIFEST.name}"]
    try:
        recorded = json.loads(RELEASE_MANIFEST.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid {RELEASE_MANIFEST.name}: {exc}"]
    expected_record = manifest_payload(expected)
    issues: list[str] = []
    for key in ("version", "source_sha256", "generated_sha256", "artifacts"):
        if recorded.get(key) != expected_record.get(key):
            issues.append(f"{RELEASE_MANIFEST.name} {key} differs from source")
    return issues


def write_release_manifest(expected: dict[str, bytes]) -> None:
    payload = manifest_payload(expected)
    with RELEASE_MANIFEST.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {RELEASE_MANIFEST.name} for {len(payload['artifacts'])} artifacts")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build-verify and hash Humanise artifacts from config/humanise.json.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Compare a fresh temporary build with the working tree and release manifest")
    mode.add_argument("--write-manifest", action="store_true", help="Write release-manifest.json for an up-to-date working tree")
    args = parser.parse_args(argv)
    expected = build_expected()
    tree_issues = check_tree(expected)
    if args.write_manifest:
        if tree_issues:
            for issue in tree_issues[:20]:
                print(f"[build] {issue}", file=sys.stderr)
            if len(tree_issues) > 20:
                print(f"[build] ... and {len(tree_issues) - 20} more", file=sys.stderr)
            print("[build] FAIL: workspace is stale; run python -B scripts/install.py --gemini --zip first", file=sys.stderr)
            return 1
        write_release_manifest(expected)
        return 0
    manifest_issues = verify_release_manifest(expected)
    issues = tree_issues + manifest_issues
    if issues:
        for issue in issues[:30]:
            print(f"[build] {issue}", file=sys.stderr)
        if len(issues) > 30:
            print(f"[build] ... and {len(issues) - 30} more", file=sys.stderr)
        print("[build] FAIL", file=sys.stderr)
        return 1
    print(f"[build] PASS: {len(expected)} generated artifacts match source and config/release-manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
