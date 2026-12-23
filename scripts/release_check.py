#!/usr/bin/env python3
"""Run the local release gate for Humanise.

Use before closing a release or installing a new version:
    python -B scripts/release_check.py
    python -B scripts/release_check.py --check-installed

Checks version fields, size budgets, generated packages, tests, example
after-texts, package privacy, and optionally all existing installed skill copies.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "config" / "humanise.json").read_text(encoding="utf-8"))
SKILL = ROOT / MANIFEST["skill_path"]
WEB_SKILL = ROOT / "dist" / "gemini" / "humanise" / "SKILL.md"
FORBIDDEN_ZIP = re.compile(r"(^|/)(AGENTS\.md|\.progress/|benchmark/|examples/|tests/|\.git/)")


def versions() -> dict[str, str]:
    skill_text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    skill_match = re.search(r"^\s+version:\s*\"?([0-9][^\"\s]*)\"?\s*$", skill_text, re.M)
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    portable_plugin = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    cursor_plugin = json.loads((ROOT / ".cursor-plugin" / "plugin.json").read_text(encoding="utf-8"))
    opencode_package = json.loads((ROOT / "platforms" / "opencode" / "plugin" / "package.json").read_text(encoding="utf-8"))
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    cite_match = re.search(r"^version:\s*([0-9][^\s]*)\s*$", citation, re.M)
    if not skill_match or not cite_match:
        raise ValueError("could not read one or more version fields")
    return {
        "config/humanise.json": str(MANIFEST.get("version", "")),
        "skills/humanise/SKILL.md": skill_match.group(1),
        ".claude-plugin/plugin.json": str(plugin.get("version", "")),
        ".cursor-plugin/plugin.json": str(cursor_plugin.get("version", "")),
        "plugin.json": str(portable_plugin.get("version", "")),
        "platforms/opencode/plugin/package.json": str(opencode_package.get("version", "")),
        "CITATION.cff": cite_match.group(1),
    }


def check_versions() -> str:
    found = versions()
    values = set(found.values())
    if "" in values or len(values) != 1:
        detail = ", ".join(f"{path}={value!r}" for path, value in found.items())
        raise ValueError(f"version fields disagree: {detail}")
    return next(iter(values))


def _bad_archive_name(name: str) -> bool:
    normalized = name.replace("\\", "/")
    parts = [part for part in normalized.split("/") if part]
    return (
        normalized.startswith("/")
        or ".." in parts
        or bool(FORBIDDEN_ZIP.search(normalized))
    )


def check_packages() -> int:
    zips = sorted(list((ROOT / "dist").rglob("*.zip")) + list((ROOT / "platforms").rglob("*.zip")))
    tars = sorted((ROOT / "dist").rglob("*.tar.gz"))
    if not zips or not tars:
        raise ValueError("no ZIP or tar.gz packages found under dist/ or platforms/")
    for archive in zips:
        import zipfile
        with zipfile.ZipFile(archive) as handle:
            bad = [name for name in handle.namelist() if _bad_archive_name(name)]
        if bad:
            raise ValueError(f"{archive.relative_to(ROOT)} contains forbidden paths: {bad[:3]}")
    for archive in tars:
        import tarfile
        with tarfile.open(archive, "r:gz") as handle:
            bad = [
                member.name for member in handle.getmembers()
                if _bad_archive_name(member.name) or member.issym() or member.islnk()
            ]
        if bad:
            raise ValueError(f"{archive.relative_to(ROOT)} contains forbidden paths or links: {bad[:3]}")
    if not WEB_SKILL.is_file():
        raise ValueError("missing compact web edition")
    return len(zips) + len(tars)


def file_hashes(folder: Path) -> dict[str, str]:
    files = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        files[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def compare_installed(source: Path, installed: Path) -> list[str]:
    if installed.is_symlink():
        installed = installed.resolve()
    if not installed.is_dir():
        return [f"missing installed folder: {installed}"]
    source_files = file_hashes(source)
    installed_files = file_hashes(installed)
    issues = []
    for rel in sorted(set(source_files) | set(installed_files)):
        if rel not in installed_files:
            issues.append(f"missing: {rel}")
        elif rel not in source_files:
            issues.append(f"extra: {rel}")
        elif source_files[rel] != installed_files[rel]:
            issues.append(f"outdated: {rel}")
    return issues


def run_step(name: str, command: list[str], tail: int = 4, summary: str | None = None) -> None:
    print(f"[release_check] {name} ...", flush=True)
    proc = subprocess.run(
        command,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        raise RuntimeError(f"{name} failed with exit code {proc.returncode}")
    lines = [line for line in (proc.stdout + "\n" + proc.stderr).splitlines() if line.strip()]
    if summary:
        selected = [line for line in lines if re.search(summary, line)]
        for line in selected[-4:]:
            print(f"  {line}")
    elif tail > 0:
        for line in lines[-tail:]:
            print(f"  {line}")


def default_installed_dirs() -> list[Path]:
    import os
    home = Path.home()
    env = os.environ
    xdg_config = Path(env.get("XDG_CONFIG_HOME") or (home / ".config"))
    configured_hermes = env.get("HERMES_HOME")
    if configured_hermes:
        hermes_home = Path(configured_hermes).expanduser()
    elif os.name == "nt":
        hermes_home = home / "AppData" / "Local" / "hermes"
    else:
        hermes_home = home / ".hermes"
    candidates = [
        home / ".agents" / "skills" / "humanise",
        home / ".claude" / "skills" / "humanise",
        xdg_config / "opencode" / "skills" / "humanise",
        home / ".gemini" / "config" / "skills" / "humanise",
        home / ".cursor" / "skills" / "humanise",
        home / ".grok" / "skills" / "humanise",
        hermes_home / "skills" / "humanise",
    ]
    return [path for path in candidates if path.exists() or path.is_symlink()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Humanise release gate.")
    parser.add_argument(
        "--check-installed",
        action="store_true",
        help="Also compare existing installed skill copies with skills/humanise",
    )
    args = parser.parse_args(argv)
    try:
        print(f"[release_check] version fields agree: {check_versions()}")
        run_step("size budgets", [sys.executable, "-B", "scripts/check_sizes.py"], tail=3)
        run_step(
            "build freshness and hashes",
            [sys.executable, "-B", "scripts/build.py", "--check"],
            summary=r"^\[build\]",
        )
        run_step(
            "unit tests",
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
            summary=r"^(Ran |OK|FAILED|ERROR|FAIL:)",
        )
        run_step(
            "example after-texts",
            [
                sys.executable, "-B", "skills/humanise/scripts/lint.py",
                "examples/academic/after.md",
                "examples/social/after.md",
                "examples/legal-meaning-lock/after.md",
                "--fail-on-findings",
            ],
            summary=r"no countable findings",
        )
        count = check_packages()
        print(f"[release_check] package privacy: {count} archives clean")
        if args.check_installed:
            targets = default_installed_dirs()
            if not targets:
                print("[release_check] installed check: no OpenCode or shared skill copy found")
            for target in targets:
                issues = compare_installed(SKILL, target)
                if issues:
                    print(f"[release_check] INSTALLED COPY OUTDATED: {target}")
                    for issue in issues[:20]:
                        print(f"  {issue}")
                    if len(issues) > 20:
                        print(f"  ... and {len(issues) - 20} more")
                    return 1
                print(f"[release_check] installed copy matches source: {target}")
        print("[release_check] PASS")
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"[release_check] FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
