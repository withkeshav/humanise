#!/usr/bin/env python3
"""Unified, zero-dependency CLI for Humanise.

Use:
    python humanise.py lint draft.md
    python humanise.py diff --before before.md --after after.md --level 2
    python humanise.py audit --draft draft.md --source source.md
    python humanise.py disclose --origin ai-draft --changes "edited section 3"
    python humanise.py redline --original in.docx --revised revised.md --out redlined.docx
    python humanise.py mcp
    python humanise.py doctor
    python humanise.py doctor --json

Every subcommand delegates to the existing standalone script and keeps its
original flags and output unchanged. The standalone scripts remain available
for backwards compatibility.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

CORE_SCRIPTS = {
    "lint": "lint.py",
    "diff": "meaning_diff.py",
    "audit": "integrity_check.py",
    "disclose": "disclosure.py",
    "redline": "docx_redline.py",
}
MCP_SCRIPT = SCRIPT_DIR / "humanise_mcp.py"
MIN_PYTHON = (3, 9)
MIN_PYTHON_TEXT = "3.9"
MODULES = {
    "lint": "lint",
    "diff": "meaning_diff",
    "audit": "integrity_check",
    "disclose": "disclosure",
    "redline": "docx_redline",
}

HELP_TEXT = """Unified Humanise command line.

Usage:
  python humanise.py lint draft.md
  python humanise.py lint draft.md --format sarif
  python humanise.py diff --before before.md --after after.md --level 2
  python humanise.py audit --draft draft.md --source source.md
  python humanise.py disclose --origin ai-draft --changes "edited section 3"
  python humanise.py redline --original in.docx --revised revised.md --out redlined.docx
  python humanise.py mcp
  python humanise.py doctor
  python humanise.py doctor --json

Run `python humanise.py <command> --help` for every flag on a command.
The standalone scripts keep working with the same flags.
"""


def _read_version() -> str | None:
    skill_md = SKILL_ROOT / "SKILL.md"
    try:
        text = skill_md.read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines():
        match = line.strip()
        if match.startswith("version:"):
            return match.split(":", 1)[1].strip().strip("\"'")
    return None


def _installed_copy_roots() -> list[Path]:
    home = Path.home()
    env = os.environ
    xdg_config = Path(env.get("XDG_CONFIG_HOME") or (home / ".config"))
    hermes_home = Path(env.get("HERMES_HOME") or (home / ".hermes"))
    return [
        home / ".agents" / "skills" / "humanise",
        home / ".claude" / "skills" / "humanise",
        xdg_config / "opencode" / "skills" / "humanise",
        home / ".gemini" / "config" / "skills" / "humanise",
        home / ".cursor" / "skills" / "humanise",
        home / ".grok" / "skills" / "humanise",
        hermes_home / "skills" / "humanise",
    ]


def _copy_version(path: Path) -> str | None:
    try:
        text = (path / "SKILL.md").read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("version:"):
            return stripped.split(":", 1)[1].strip().strip("\"'")
    return None


def _mcp_reachable(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        proc = subprocess.run(
            [sys.executable, "-B", str(path)],
            input="",
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


def _is_windows_store_alias(path: str) -> bool:
    parts = path.replace("\\", "/").lower().split("/")
    return "windowsapps" in parts


def probe_python_command(name: str, path: str | None) -> dict:
    if not path:
        other = "python3" if name == "python" else "python"
        return {
            "path": None,
            "resolved": False,
            "working": False,
            "status": "missing",
            "windows_store_alias": False,
            "fix": (
                f"Make Python {MIN_PYTHON_TEXT}+ available as `{name}` on PATH, or run "
                f"`{other} scripts/install.py --print-mcp-config <app>` to use the resolved interpreter."
            ),
        }
    if _is_windows_store_alias(path):
        return {
            "path": path,
            "resolved": True,
            "working": False,
            "status": "windows_store_alias",
            "windows_store_alias": True,
            "fix": (
                f"`{name}` at {path} is a Windows Store alias, not a runnable Python. Install Python "
                f"{MIN_PYTHON_TEXT}+ from python.org with 'Add python.exe to PATH', or run "
                "`python scripts/install.py --print-mcp-config <app>` with a working interpreter."
            ),
        }
    try:
        proc = subprocess.run(
            [path, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=3,
        )
        working = proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        working = False
    if working:
        return {
            "path": path,
            "resolved": True,
            "working": True,
            "status": "ok",
            "windows_store_alias": False,
            "fix": None,
        }
    return {
        "path": path,
        "resolved": True,
        "working": False,
        "status": "not_runnable",
        "windows_store_alias": False,
        "fix": (
            f"`{name}` at {path} failed `--version` and is not runnable. Install Python {MIN_PYTHON_TEXT}+ "
            "from python.org, or run `python scripts/install.py --print-mcp-config <app>` with a working interpreter."
        ),
    }


def doctor_report() -> dict:
    version = platform.python_version()
    supported = sys.version_info >= MIN_PYTHON
    commands = {name: shutil.which(name) for name in ("python", "python3")}
    command_checks = {name: probe_python_command(name, path) for name, path in commands.items()}
    scripts = {}
    missing_scripts = []
    for name, filename in CORE_SCRIPTS.items():
        path = SCRIPT_DIR / filename
        present = path.is_file()
        scripts[name] = {"path": str(path), "present": present}
        if not present:
            missing_scripts.append(filename)
    mcp_present = MCP_SCRIPT.is_file()
    mcp_reachable = _mcp_reachable(MCP_SCRIPT)
    current = {"path": str(SKILL_ROOT.resolve()), "version": _read_version()}
    installed_copies = []
    for root in _installed_copy_roots():
        if root.exists():
            installed_copies.append({"path": str(root), "version": _copy_version(root)})
    cwd = Path.cwd()
    workspace = {
        "cwd": str(cwd),
        "humaniserc_json": (cwd / ".humaniserc.json").is_file(),
        "voice_md": (cwd / "VOICE.md").is_file(),
    }
    fixes = []
    if not supported:
        fixes.append(f"Install Python {MIN_PYTHON_TEXT} or newer, then rerun `python humanise.py doctor`.")
    for check in command_checks.values():
        if check["fix"] and check["fix"] not in fixes:
            fixes.append(check["fix"])
    if missing_scripts:
        fixes.append(
            "Reinstall Humanise from a checkout with `python scripts/install.py --project` "
            "or rerun your one-line installer."
        )
    if not mcp_present or not mcp_reachable:
        fixes.append(
            "Reinstall Humanise, then test `python skills/humanise/scripts/humanise_mcp.py` "
            "for the startup error."
        )
    healthy = supported and not missing_scripts and mcp_present and mcp_reachable
    return {
        "healthy": healthy,
        "python": {
            "version": version,
            "minimum_version": MIN_PYTHON_TEXT,
            "executable": sys.executable,
            "supported": supported,
            "commands": commands,
            "command_checks": command_checks,
        },
        "scripts": scripts,
        "mcp_server": {
            "path": str(MCP_SCRIPT),
            "present": mcp_present,
            "reachable": mcp_reachable,
        },
        "current_skill": current,
        "installed_copies": installed_copies,
        "workspace": workspace,
        "fixes": fixes,
    }


def render_doctor_text(report: dict) -> str:
    commands = report["python"]["commands"]
    checks = report["python"]["command_checks"]
    status_labels = {
        "ok": "ok",
        "missing": "not found",
        "windows_store_alias": "Windows Store alias, not runnable",
        "not_runnable": "not runnable",
    }
    command_line = "; ".join(
        f"{name}={checks[name]['path']} ({status_labels.get(checks[name]['status'], checks[name]['status'])})"
        if checks[name]["resolved"]
        else f"{name}=not found"
        for name in ("python", "python3")
    )
    lines = [
        "Humanise doctor",
        f"Healthy: {'yes' if report['healthy'] else 'no'}",
        (
            f"Python: {report['python']['version']} at {report['python']['executable']} "
            f"({'supported; minimum ' + report['python'].get('minimum_version', MIN_PYTHON_TEXT) if report['python']['supported'] else 'needs ' + report['python'].get('minimum_version', MIN_PYTHON_TEXT) + ' or newer'})"
        ),
        f"Commands: {command_line}",
        "Scripts: " + ", ".join(
            f"{name}={'ok' if item['present'] else 'missing'}"
            for name, item in report["scripts"].items()
        ),
        (
            f"MCP server: {'reachable' if report['mcp_server']['reachable'] else 'not reachable'} "
            f"({report['mcp_server']['path']})"
        ),
        f"Current skill: {report['current_skill']['path']} (version {report['current_skill']['version'] or 'unknown'})",
        f"Installed copies: {len(report['installed_copies'])} found",
    ]
    for copy in report["installed_copies"]:
        lines.append(f"  - {copy['path']} (version {copy['version'] or 'unknown'})")
    workspace = report["workspace"]
    lines.append(
        f"Workspace: {workspace['cwd']}; .humaniserc.json={'yes' if workspace['humaniserc_json'] else 'no'}; "
        f"VOICE.md={'yes' if workspace['voice_md'] else 'no'}"
    )
    if report["fixes"]:
        lines.append("Fixes:")
        for fix in report["fixes"]:
            lines.append(f"  - {fix}")
    else:
        lines.append("Fixes: none needed.")
    return "\n".join(lines)


def run_doctor(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="humanise.py doctor", description="Check the local Humanise installation.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    args = parser.parse_args(argv)
    report = doctor_report()
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(render_doctor_text(report))
    return 0 if report["healthy"] else 1


def _delegate(module_name: str, argv: list[str]) -> int:
    module = importlib.import_module(module_name)
    try:
        result = module.main(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 1
    if result is None:
        return 0
    return int(result)


def _run_mcp(argv: list[str]) -> int:
    if argv:
        print("humanise.py mcp takes no arguments", file=sys.stderr)
        return 2
    try:
        mcp = importlib.import_module("humanise_mcp")
    except Exception as exc:
        print(f"humanise.py mcp: cannot load MCP server: {exc}", file=sys.stderr)
        return 1
    result = mcp.main()
    return 0 if result is None else int(result)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        print(HELP_TEXT.rstrip())
        return 0
    command = args[0]
    rest = args[1:]
    if command == "doctor":
        return run_doctor(rest)
    if command == "mcp":
        return _run_mcp(rest)
    if command in MODULES:
        return _delegate(MODULES[command], rest)
    print(f"humanise.py: unknown command: {command}", file=sys.stderr)
    print(HELP_TEXT.rstrip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
