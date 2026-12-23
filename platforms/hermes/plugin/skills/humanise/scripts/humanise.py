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
    "hygiene": "hygiene.py",
    "metadata": "metadata_check.py",
    "similarity": "similarity.py",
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
    "hygiene": "hygiene",
    "metadata": "metadata_check",
    "similarity": "similarity",
}
HOST_AWARE_MODULES = {"lint", "meaning_diff", "integrity_check"}

HELP_TEXT = """Unified Humanise command line.

Usage:
  python humanise.py lint draft.md
  python humanise.py lint draft.md --format sarif
  python humanise.py diff --before before.md --after after.md --level 2
  python humanise.py audit --draft draft.md --source source.md
  python humanise.py disclose --origin ai-draft --changes "edited section 3"
  python humanise.py redline --original in.docx --revised revised.md --out redlined.docx
  python humanise.py hygiene draft.md --report-only
  python humanise.py metadata paper.docx --json
  python humanise.py similarity query-pack --draft draft.md
  python humanise.py plugin list
  python humanise.py mcp
  python humanise.py doctor
  python humanise.py doctor --json
  python humanise.py --no-plugins lint draft.md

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


UPDATE_HINT = (
    "Copied folders are not auto-updated by npm or npx. "
    "Refresh detected copies with `python scripts/install.py --update`, `sh install.sh --update`, "
    "or `powershell -ExecutionPolicy Bypass -File .\\install.ps1 -Update`. "
    "If you installed with `npx skills add withkeshav/humanise`, run `npx skills add withkeshav/humanise` again "
    "and copy `humanise_*.toml` to `~/.codex/agents/` for Codex specialist agents."
)


def _hermes_home(home: Path, env: dict) -> Path:
    configured = env.get("HERMES_HOME")
    if configured:
        return Path(configured).expanduser()
    if os.name == "nt":
        return home / "AppData" / "Local" / "hermes"
    return home / ".hermes"


def _codex_home(home: Path, env: dict) -> Path:
    configured = env.get("CODEX_HOME")
    if configured:
        return Path(configured).expanduser()
    return home / ".codex"


def _legacy_gemini_skill_paths(home: Path) -> list[Path]:
    return [
        home / ".gemini" / "skills" / "humanise",
        home / ".gemini" / "antigravity" / "skills" / "humanise",
    ]


def _manual_remove_command(path: Path) -> str:
    if os.name == "nt":
        return f'Remove-Item -Recurse -Force "{path}"'
    return f'rm -rf "{path}"'


def _find_git_repo_root(path: Path) -> Path | None:
    current = Path(path).expanduser().absolute()
    while not current.exists() and current != current.parent:
        current = current.parent
    while True:
        if (current / ".git").exists():
            return current
        if current == current.parent:
            return None
        current = current.parent


def _git_dir(repo_root: Path) -> Path:
    dot_git = repo_root / ".git"
    if dot_git.is_dir():
        return dot_git
    if dot_git.is_file():
        try:
            text = dot_git.read_text(encoding="utf-8").strip()
            if text.startswith("gitdir:"):
                target = Path(text.split(":", 1)[1].strip())
                return target if target.is_absolute() else (repo_root / target).resolve()
        except OSError:
            pass
    return dot_git


def _git_exclude_command(destination: Path, repo_root: Path) -> str:
    try:
        relative = destination.absolute().relative_to(repo_root.absolute()).as_posix()
    except ValueError:
        relative = destination.name
    exclude = _git_dir(repo_root) / "info" / "exclude"
    if os.name == "nt":
        return f'Add-Content -LiteralPath "{exclude}" -Value "{relative}"'
    return f"printf '%s\\n' '{relative}' >> \"{exclude}\""


def _installed_copy_roots(home: Path | None = None, env: dict | None = None) -> list[Path]:
    home = Path.home() if home is None else home
    env = os.environ if env is None else env
    xdg_config = Path(env.get("XDG_CONFIG_HOME") or (home / ".config")).expanduser()
    hermes = _hermes_home(home, env)
    return [
        home / ".agents" / "skills" / "humanise",
        home / ".claude" / "skills" / "humanise",
        xdg_config / "opencode" / "skills" / "humanise",
        home / ".gemini" / "config" / "skills" / "humanise",
        home / ".cursor" / "skills" / "humanise",
        home / ".grok" / "skills" / "humanise",
        hermes / "skills" / "humanise",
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
        env = dict(os.environ)
        env["HUMANISE_NO_PLUGINS"] = "1"
        proc = subprocess.run(
            [sys.executable, "-B", str(path)],
            input="",
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=5,
            env=env,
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


def _codex_agents_report(home: Path, env: dict) -> dict:
    codex_base = _codex_home(home, env)
    root = codex_base / "agents"
    detected = codex_base.exists() or bool(shutil.which("codex"))
    expected_dir = SKILL_ROOT / "agents"
    expected_names = sorted(path.name for path in expected_dir.glob("humanise_*.toml"))
    present_names = sorted(path.name for path in root.glob("humanise_*.toml")) if root.is_dir() else []
    missing = [name for name in expected_names if name not in present_names]
    outdated = [
        name for name in expected_names
        if name in present_names and (root / name).read_bytes() != (expected_dir / name).read_bytes()
    ]
    unexpected = [name for name in present_names if name not in expected_names]
    healthy = (not detected) or (not missing and not outdated and not unexpected)
    fix = None
    if not healthy:
        source = str(expected_dir)
        if os.name == "nt":
            fix = (
                f'New-Item -ItemType Directory -Force "{root}" | Out-Null; '
                f'Copy-Item "{source}\\humanise_*.toml" "{root}\\" -Force'
            )
        else:
            fix = f'mkdir -p "{root}" && cp "{source}"/humanise_*.toml "{root}/"'
    return {
        "detected": detected,
        "root": str(root),
        "expected": expected_names,
        "present": present_names,
        "missing": missing,
        "outdated": outdated,
        "unexpected": unexpected,
        "healthy": healthy,
        "fix": fix,
    }


def doctor_report(
    home: Path | None = None,
    env: dict | None = None,
    cwd: Path | None = None,
    no_plugins: bool = False,
) -> dict:
    home = Path.home() if home is None else Path(home)
    env = os.environ if env is None else env
    cwd = Path.cwd() if cwd is None else Path(cwd)
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    import plugin_host  # noqa: PLC0415
    plugin_status = plugin_host.report_for_doctor(plugin_host.load_host(env=env, home=home, no_plugins=no_plugins))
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
    canonical_path = (home / ".agents" / "skills" / "humanise").absolute()
    installed_copies = []
    for root in _installed_copy_roots(home, env):
        if root.exists() or root.is_symlink():
            is_link = root.is_symlink()
            installed_copies.append({
                "path": str(root),
                "version": _copy_version(root),
                "kind": "symlink" if is_link else "copy",
                "canonical": root.absolute() == canonical_path if not is_link else False,
                "resolved_path": str(root.resolve()) if is_link else str(root),
            })
    cwd = Path(cwd)
    workspace = {
        "cwd": str(cwd),
        "humaniserc_json": (cwd / ".humaniserc.json").is_file(),
        "voice_md": (cwd / "VOICE.md").is_file(),
    }
    fixes = []
    warnings: list[str] = []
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
    version_drift = False
    if installed_copies:
        current_version = current["version"]
        versions = [copy["version"] for copy in installed_copies]
        if len(set(versions)) > 1 or any(value != current_version for value in versions):
            version_drift = True
            detail = ", ".join(
                f"{copy['path']}={copy['version'] or 'unknown'}" for copy in installed_copies
            )
            warnings.append(
                f"Installed copy version drift detected ({detail}); current skill is {current_version or 'unknown'}."
            )
            fixes.append(
                "Refresh every detected copy with `python scripts/install.py --update`, `sh install.sh --update`, "
                "or `powershell -ExecutionPolicy Bypass -File .\\install.ps1 -Update`."
            )
    legacy_paths = []
    for path in _legacy_gemini_skill_paths(home):
        if path.exists() or path.is_symlink():
            legacy_paths.append({"path": str(path), "version": _copy_version(path)})
            warnings.append(
                f"Legacy Gemini/Antigravity copy found at {path}; it may shadow or duplicate "
                f"~/.gemini/config/skills/humanise. Remove manually: {_manual_remove_command(path)}"
            )
            fixes.append(
                f"Remove legacy copy: {_manual_remove_command(path)} (or run python scripts/install.py --clean-legacy)."
            )
    git_repositories = []
    for copy in installed_copies:
        repo_root = _find_git_repo_root(Path(copy["path"]))
        if repo_root is None:
            continue
        destination = Path(copy["path"])
        try:
            relative = destination.absolute().relative_to(repo_root.absolute()).as_posix()
        except ValueError:
            relative = destination.name
        command = _git_exclude_command(destination, repo_root)
        git_repositories.append({
            "path": copy["path"],
            "repo_root": str(repo_root),
            "relative_path": relative,
            "exclude_command": command,
        })
        warnings.append(
            f"Installed copy {destination} is inside git repository {repo_root}; never stage, commit, or push it "
            f"automatically. Add '{relative}' to {repo_root}/.git/info/exclude (exclude command: {command}) "
            f"or rerun install.py with --skip-git-repos."
        )
    codex_agents = _codex_agents_report(home, env)
    if codex_agents["detected"] and not codex_agents["healthy"]:
        problems = []
        if codex_agents["missing"]:
            problems.append(f"missing {len(codex_agents['missing'])}")
        if codex_agents["outdated"]:
            problems.append(f"outdated {len(codex_agents['outdated'])}")
        if codex_agents["unexpected"]:
            problems.append(f"unexpected {len(codex_agents['unexpected'])}")
        warnings.append(
            f"Codex custom agents need attention at {codex_agents['root']}: {', '.join(problems)}. "
            "The npx skills route installs the skill only and skips humanise_*.toml agents."
        )
        if codex_agents["fix"]:
            fixes.append(codex_agents["fix"])
    codex_blocks_healthy = (
        codex_agents["detected"] and not codex_agents["healthy"] and _codex_home(home, env).exists()
    )
    if plugin_status.get("skipped"):
        warnings.extend(plugin_status.get("warnings", []))
        fixes.append("Run `python humanise.py plugin doctor` to inspect invalid plugin packs, or use `--no-plugins`.")
    if plugin_status.get("enabled") and plugin_status.get("loaded"):
        warnings.append("Declarative plugins loaded: " + ", ".join(plugin_status["loaded"]))
    healthy = (
        supported
        and not missing_scripts
        and mcp_present
        and mcp_reachable
        and not plugin_status.get("skipped")
    )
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
        "codex_agents": codex_agents,
        "legacy_paths": legacy_paths,
        "git_repositories": git_repositories,
        "warnings": warnings,
        "workspace": workspace,
        "plugins": plugin_status,
        "fixes": fixes,
        "update_hint": UPDATE_HINT,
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
        if copy.get("kind") == "symlink":
            kind = f"symlink -> {copy.get('resolved_path', '?')}"
        elif copy.get("canonical"):
            kind = "canonical copy"
        else:
            kind = "copy"
        lines.append(f"  - {copy['path']} (version {copy['version'] or 'unknown'}, {kind})")
    codex = report.get("codex_agents", {})
    if codex.get("detected"):
        if codex.get("healthy"):
            codex_status = f"ok ({len(codex.get('present', []))} humanise_*.toml files)"
        else:
            codex_status = (
                f"needs attention (missing {len(codex.get('missing', []))}, "
                f"outdated {len(codex.get('outdated', []))}, "
                f"unexpected {len(codex.get('unexpected', []))})"
            )
        lines.append(f"Codex custom agents: {codex_status} in {codex.get('root')}")
    for legacy in report.get("legacy_paths", []):
        lines.append(
            f"Legacy Gemini/Antigravity copy: {legacy['path']} (version {legacy.get('version') or 'unknown'}); "
            f"remove manually: {_manual_remove_command(Path(legacy['path']))}"
        )
    workspace = report["workspace"]
    lines.append(
        f"Workspace: {workspace['cwd']}; .humaniserc.json={'yes' if workspace['humaniserc_json'] else 'no'}; "
        f"VOICE.md={'yes' if workspace['voice_md'] else 'no'}"
    )
    plugins = report.get("plugins", {})
    lines.append(
        f"Plugins: enabled={'yes' if plugins.get('enabled') else 'no'}; "
        f"loaded={', '.join(plugins.get('loaded', [])) or 'none'}; skipped={len(plugins.get('skipped', []))}"
    )
    if report.get("warnings"):
        lines.append("Warnings:")
        for warning in report["warnings"]:
            lines.append(f"  - {warning}")
    if report["fixes"]:
        lines.append("Fixes:")
        for fix in report["fixes"]:
            lines.append(f"  - {fix}")
    else:
        lines.append("Fixes: none needed.")
    if report.get("update_hint"):
        lines.append(f"Updates: {report['update_hint']}")
    return "\n".join(lines)


def run_doctor(argv: list[str], no_plugins: bool = False) -> int:
    parser = argparse.ArgumentParser(prog="humanise.py doctor", description="Check the local Humanise installation.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    args = parser.parse_args(argv)
    report = doctor_report(no_plugins=no_plugins)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(render_doctor_text(report))
    return 0 if report["healthy"] else 1


def _delegate(module_name: str, argv: list[str], host=None) -> int:
    module = importlib.import_module(module_name)
    try:
        if module_name in HOST_AWARE_MODULES:
            result = module.main(argv, host=host)
        else:
            result = module.main(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 1
    if result is None:
        return 0
    return int(result)


def _run_mcp(argv: list[str], host=None) -> int:
    if argv:
        print("humanise.py mcp takes no arguments", file=sys.stderr)
        return 2
    try:
        mcp = importlib.import_module("humanise_mcp")
    except Exception as exc:
        print(f"humanise.py mcp: cannot load MCP server: {exc}", file=sys.stderr)
        return 1
    try:
        result = mcp.main(host=host)
    except TypeError:
        result = mcp.main()
    return 0 if result is None else int(result)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    no_plugins = False
    filtered: list[str] = []
    for token in args:
        if token == "--no-plugins":
            no_plugins = True
        else:
            filtered.append(token)
    args = filtered
    if not args or args[0] in ("-h", "--help"):
        print(HELP_TEXT.rstrip())
        return 0
    command = args[0]
    rest = args[1:]
    if command == "plugin":
        import plugin_host  # noqa: PLC0415
        host = plugin_host.load_host(no_plugins=no_plugins)
        if rest and rest[0] == "verify" and len(rest) > 1 and not rest[1].startswith("-"):
            return plugin_host.run_plugin_command(rest)
        return plugin_host.run_plugin_command(rest, host=host)
    host = None
    if command in ("doctor", "mcp") or command in MODULES:
        import plugin_host  # noqa: PLC0415
        host = plugin_host.load_host(no_plugins=no_plugins)
    if command == "doctor":
        return run_doctor(rest, no_plugins=no_plugins)
    if command == "mcp":
        return _run_mcp(rest, host=host)
    if command in MODULES:
        return _delegate(MODULES[command], rest, host=host)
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
