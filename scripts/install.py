#!/usr/bin/env python3
"""Install Humanise for your AI agents, build upload packages, and refresh specialist manifests.

Examples:
    python scripts/install.py                 # user-wide: universal folders plus detected tool folders
    python scripts/install.py --all           # every known user-wide agent folder
    python scripts/install.py --project       # .agents/skills, .claude/skills, .grok/skills, and .codex/agents in the current folder
    python scripts/install.py --project --copy # write real copies instead of linking other targets to .agents/skills
    python scripts/install.py --target DIR    # custom skills folder: DIR/humanise
    python scripts/install.py --dry-run       # print target folders without writing or removing anything
    python scripts/install.py --gemini        # compact web single file, ZIP fallback, and paste-ready prompt
    python scripts/install.py --web           # alias for --gemini
    python scripts/install.py --zip           # skill ZIP, deterministic tar.gz, and authored plugin ZIP under dist/
    python scripts/install.py --plugin-zip    # authored Claude plugin ZIP (with icon) for manual uploads or sharing
    python scripts/install.py --platforms     # sync platforms/<app>/ bundles, upload files, and plugin ZIP copy
    python scripts/install.py --gemini --zip  # all packages and platform bundles
    python scripts/install.py --uninstall     # remove installed copies from selected user-wide folders
    python scripts/install.py --target DIR --uninstall
    python scripts/install.py --backup        # save the old installed copy under ~/.humanise/backups before updating
    python scripts/install.py --doctor        # verify the installed tools through humanise.py doctor
    python scripts/install.py --print-mcp-config claude  # print exact local MCP config for an app
    python scripts/install.py --print-mcp-config opencode

User-wide folders:
    ~/.agents/skills/humanise     Codex CLI and IDE extension, OpenCode, Cursor and Grok Build Agents Window,
                                  Grok CLI, Antigravity, and other Agent Skills tools
    ~/.claude/skills/humanise     Claude Code and OpenCode compatibility
    ~/.hermes/skills/humanise     Hermes Agent
    ~/.codex/agents/              eleven humanise_*.toml Codex custom agents, when Codex is detected or --all is used
    Native folders such as ~/.config/opencode/skills, ~/.gemini/config/skills, ~/.cursor/skills,
    and ~/.grok/skills are added automatically when that tool or its folder is already present.
    --all adds every known folder, including ~/.codex/agents.
    --project installs .agents/skills, .claude/skills, .grok/skills, and .codex/agents in the current folder.

Web uploads:
    Gemini web app: Customize > Skills > Create > Upload (or Replace skill), choose
        platforms/gemini-web-app/SKILL.md
    Grok web app: upload platforms/grok-web-app/SKILL.md or paste its instructions
        into a new skill
    claude.ai, Claude Desktop, and Claude Duet: Plugins (or Customize > Plugins) > Add > Add marketplace,
        enter withkeshav/humanise, install Humanise, then turn on Sync automatically or use Check for updates.
        For a manual upload, choose Plugins > Add > Upload plugin with
        platforms/claude-desktop/humanise-plugin.zip (authored plugin) or dist/humanise.zip (skill-only fallback).
    ChatGPT (where Skills is enabled): Plugins > Skills > Add > Upload from your computer

Generated per-app bundles:
    platforms/web-app/SKILL.md    Web upload files listed in platforms/README.md
    platforms/claude-desktop/humanise-plugin.zip  Copy of the authored plugin ZIP
    platforms/hermes/plugin/      Self-contained Agent Plugins 1.0.0 compatibility package for Hermes
    platforms/README.md           Static index of apps; platform READMEs are hand-written and never overwritten
    dist/core/SKILL.md            Fast single-file core edition with a 24,000-byte cap
    dist/packs/*.md               Focused academic-research, legal-finance, and comms-content domain packs

Generated specialist manifests:
    agents/humanise-*.md          Claude Code plugin specialist agents (from Claude Code plugin root)
    skills/humanise/agents/*.toml Codex custom-agent TOML files bundled in the skill; the installer copies them to
                                  ~/.codex/agents when Codex is detected or --all is used, or .codex/agents with --project

No third-party packages required. Works on Windows, macOS, and Linux.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "config" / "humanise.json"


def load_manifest() -> dict:
    with MANIFEST_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


MANIFEST = load_manifest()
SKILL_NAME = MANIFEST["name"]
SOURCE = ROOT / MANIFEST["skill_path"]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "Thumbs.db")
FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)  # fixed entry timestamp so rebuilds are byte-identical across systems
TEXT_FILE_SUFFIXES = {
    ".md", ".py", ".txt", ".json", ".toml", ".yaml", ".yml", ".sh", ".ps1", ".cff",
    ".jsonc", ".cfg", ".ini",
}
TEXT_FILE_NAMES = {"LICENSE", ".gitignore", ".gitattributes"}
UPDATE_HINT = (
    "Copied folders are not auto-updated by npm or npx. "
    "Refresh detected copies with `python scripts/install.py --update`, `sh install.sh --update`, "
    "or `powershell -ExecutionPolicy Bypass -File .\\install.ps1 -Update`. "
    "If you installed with `npx skills add withkeshav/humanise`, run `npx skills add withkeshav/humanise` again "
    "and copy `humanise_*.toml` to `~/.codex/agents/` for Codex specialist agents."
)


def _normalized_bytes(path: Path) -> bytes:
    """Read a file with LF line endings for deterministic archives, copies, and builds."""
    data = path.read_bytes()
    if path.suffix.lower() in TEXT_FILE_SUFFIXES or path.name in TEXT_FILE_NAMES:
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return data


def _remove_installed_path(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name[:24]}-", suffix=".tmp", dir=str(path.parent))
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except Exception:
        try:
            temp_path.unlink()
        except OSError:
            pass
        raise


def _replace_path(staged: Path, destination: Path) -> None:
    """Move staged onto destination, restoring the old path if the swap fails."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    backup: Path | None = None
    if destination.is_symlink() or destination.exists():
        fd, backup_name = tempfile.mkstemp(prefix=f".{destination.name}-old-", dir=str(destination.parent))
        os.close(fd)
        os.unlink(backup_name)
        backup = Path(backup_name)
        os.replace(destination, backup)
    try:
        os.replace(staged, destination)
    except Exception:
        if backup is not None and (backup.is_symlink() or backup.exists()):
            try:
                os.replace(backup, destination)
            except OSError:
                pass
        raise
    if backup is not None and (backup.is_symlink() or backup.exists()):
        _remove_installed_path(backup)


def _copy_skill_tree(source: Path, destination: Path) -> None:
    """Copy a skill tree with LF-normalized text files into a sibling staging folder, then swap it in."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}-", dir=str(destination.parent)))
    try:
        for path in sorted(source.rglob("*")):
            if any(part in {"__pycache__", ".DS_Store"} for part in path.relative_to(source).parts):
                continue
            if path.is_dir():
                continue
            if path.suffix == ".pyc":
                continue
            target = staging / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(_normalized_bytes(path))
        _replace_path(staging, destination)
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        raise

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL | re.MULTILINE)
URL_RE = re.compile(r"https?://[^\s)\]>\"'`]*|(?<![A-Za-z])www\.[^\s)\]>\"'`]*", re.IGNORECASE)
MAX_GEMINI_CHARS = int(MANIFEST["budgets"]["single_file_char_cap"])

# Per-app bundles and specialists are defined in config/humanise.json so every generator and test reads one registry.
PLATFORM_LOCAL_DIRS = [tuple(item) for item in MANIFEST["platforms"]["local"]]
PLATFORM_WEB_APPS = list(MANIFEST["platforms"]["web"])
SPECIALISTS = MANIFEST["specialists"]

SHARED_RULES_MARKER = MANIFEST["shared_rules"]["marker"]
SHARED_RULES_END = MANIFEST["shared_rules"]["end_heading"]


def shared_agent_rules() -> str:
    """Extract the core rules from SKILL.md so generated agents cannot drift from the source."""
    skill_text = (SOURCE / "SKILL.md").read_text(encoding="utf-8")
    if SHARED_RULES_MARKER not in skill_text:
        raise ValueError("SKILL.md: missing shared rules marker")
    after_marker = skill_text.split(SHARED_RULES_MARKER, 1)[1]
    if SHARED_RULES_END not in after_marker:
        raise ValueError("SKILL.md: missing shared rules end heading")
    block = after_marker.split(SHARED_RULES_END, 1)[0].strip()
    if not block.startswith("## Rules that override everything"):
        raise ValueError("SKILL.md: shared rules block must start with the override heading")
    block = block.replace("## Rules that override everything", "## Shared rules", 1)
    block = block.replace("Follow `references/formatting.md`.", "Apply these message layout rules directly.")
    extras = (
        "\n\n- Voice here means writing voice and language voice, not audio or speech."
        "\n- If a referenced references/ or assets/ file is not present beside this agent, use the installed Humanise skill copy or apply the shared rules above."
        "\n- The parent Humanise agent owns the final answer. Return your specialist work to the parent in the requested shape, and do not edit files unless the parent explicitly asks."
    )
    return block + extras

APPENDICES_AND_CREDITS = """## Appendices in this file

This compact web edition includes everything needed for most jobs in one upload. Read the relevant appendix when the task calls for it:

- **Pattern catalogue**: a quick list of all 36 machine-writing patterns with the Tell line for each. The full catalogue with before and after examples and the worked passage is in the repository skill.
- **Integrity audit**: categories A to H, placeholder conventions, citation checks, the close-paraphrase test, and output table templates.
- **Submission checklist**: what the writer should check before submitting, covering authorship, similarity, style, and disclosure.
- **Voice profile template**: the fill-in profile used by `voice` and `init`, and the sections every voice match follows.
- **Triage and meaning lock**: the stakes levels, routing rules, and meaning-lock checklist that run before any edit.
- **Specialist rules**: condensed rules for all eleven domains. Full specialist playbooks, worked examples, output notes, and subagent briefs are in the repository skill; use the matching specialist rules here as the working checklist.
- **Message layout and names**: greeting, paragraph, sign-off, name, and plain-message formatting rules.

## Credits

Humanise is a writing and language voice skill: voice means writing voice, not audio or speech. It gives a draft the writer's own voice; it is not a tool for disguising AI-written text.

Built by Keshav Maheshwari (withkeshav.com, x.com/withkeshav) from the *Human writing and integrity protocol* (December 2026).

Copyright (c) 2026 Keshav Maheshwari. Licensed under the MIT License; the full licence text is at the end of this file.
"""


def backup_dir_from_env() -> Path:
    return Path(os.environ.get("HUMANISE_BACKUP_DIR") or (Path.home() / ".humanise" / "backups")).expanduser()


def hermes_home(home: Path | None = None, env: dict | None = None) -> Path:
    env = os.environ if env is None else env
    home = Path.home() if home is None else home
    configured = env.get("HERMES_HOME")
    if configured:
        return Path(configured).expanduser()
    if os.name == "nt":
        return home / "AppData" / "Local" / "hermes"
    return home / ".hermes"


def codex_home(home: Path | None = None, env: dict | None = None) -> Path:
    env = os.environ if env is None else env
    home = Path.home() if home is None else home
    configured = env.get("CODEX_HOME")
    if configured:
        return Path(configured).expanduser()
    return home / ".codex"


def legacy_gemini_skill_paths(home: Path | None = None) -> list[Path]:
    home = Path.home() if home is None else home
    return [
        home / ".gemini" / "skills" / SKILL_NAME,
        home / ".gemini" / "antigravity" / "skills" / SKILL_NAME,
    ]


def manual_remove_command(path: Path) -> str:
    if os.name == "nt":
        return f'Remove-Item -Recurse -Force "{path}"'
    return f'rm -rf "{path}"'


def find_git_repo_root(path: Path) -> Path | None:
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


def git_exclude_command(destination: Path, repo_root: Path) -> str:
    try:
        relative = destination.absolute().relative_to(repo_root.absolute()).as_posix()
    except ValueError:
        relative = destination.name
    exclude = _git_dir(repo_root) / "info" / "exclude"
    if os.name == "nt":
        return f'Add-Content -LiteralPath "{exclude}" -Value "{relative}"'
    return f'printf \'%s\\n\' \'{relative}\' >> "{exclude}"'


def print_git_repo_warning(destination: Path, repo_root: Path, canonical: Path) -> None:
    print(f"  ! warning: {destination} is inside git repository {repo_root}; installed files will be untracked.")
    print("    Never stage, commit, or push them automatically.")
    try:
        relative = destination.absolute().relative_to(repo_root.absolute()).as_posix()
    except ValueError:
        relative = destination.name
    print(
        f"    Option 1 (keep the dotfiles repo clean): add '{relative}' to {repo_root}/.git/info/exclude "
        f"with: {git_exclude_command(destination, repo_root)}"
    )
    print(
        f"    Option 2 (skip covered tool folders in git repos): rerun with --skip-git-repos; "
        f"the shared canonical copy at {canonical} covers OpenCode, Cursor, Grok, and Antigravity."
    )


def existing_legacy_paths(home: Path | None = None) -> list[Path]:
    return [path for path in legacy_gemini_skill_paths(home) if path.exists() or path.is_symlink()]


def print_legacy_warnings(home: Path | None = None) -> list[Path]:
    legacy = existing_legacy_paths(home)
    if not legacy:
        return []
    print("Legacy Gemini/Antigravity humanise folders found:")
    for path in legacy:
        print(f"  ! {path} may shadow or duplicate ~/.gemini/config/skills/humanise.")
        print(f"    Remove manually: {manual_remove_command(path)}")
    print("    Or rerun with --clean-legacy to remove only these legacy humanise copies.")
    return legacy


def clean_legacy_paths(home: Path | None = None, dry_run: bool = False) -> list[Path]:
    legacy = existing_legacy_paths(home)
    if not legacy:
        print("  = no legacy Gemini/Antigravity humanise copies found")
        return []
    print("Cleaning legacy Gemini/Antigravity humanise copies:")
    removed: list[Path] = []
    for path in legacy:
        if dry_run:
            print(f"  would remove legacy copy {path}")
            continue
        _remove_installed_path(path)
        print(f"  - removed legacy copy {path}")
        removed.append(path)
    return removed


def print_update_hint() -> None:
    print("Updates:")
    print("  - Copied folders are not auto-updated by npm or npx.")
    print("  - Refresh every detected copy: python scripts/install.py --update")
    print("    (or: sh install.sh --update / powershell -ExecutionPolicy Bypass -File .\\install.ps1 -Update)")
    print("  - npx skills install: run `npx skills add withkeshav/humanise` again and copy `humanise_*.toml`")
    print("    to `~/.codex/agents/` for Codex specialist agents.")


def backup_existing(destination: Path, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup_path = backup_dir / f"{SKILL_NAME}-{stamp}"
    shutil.copytree(destination, backup_path, ignore=IGNORE)
    print(f"  backed up previous copy to {backup_path}")
    return backup_path


def codex_agent_names() -> list[str]:
    return sorted(f"{spec['codex']}.toml" for spec in SPECIALISTS)


def codex_agents_root(home: Path, env: dict | None = None) -> Path:
    return codex_home(home, env) / "agents"


def detected_codex_agents_root(home: Path, which=shutil.which, env: dict | None = None) -> Path | None:
    """Return the Codex agents folder when Codex is detected through its folder or command."""
    root = codex_agents_root(home, env)
    if codex_home(home, env).exists() or which("codex"):
        return root
    return None


def install_codex_agents(agents_root: Path, backup: bool = False, dry_run: bool = False) -> list[Path]:
    """Copy generated humanise_*.toml Codex custom agents into agents_root without touching other agents."""
    source_dir = SOURCE / "agents"
    names = codex_agent_names()
    missing = [name for name in names if not (source_dir / name).is_file()]
    if missing:
        raise ValueError(f"Missing generated Codex agent files: {missing}")
    destination_files = [agents_root / name for name in names]
    if dry_run:
        print(f"  would install Codex custom agents to {agents_root} ({len(names)} files)")
        return destination_files
    existing = sorted(p for p in agents_root.glob("humanise_*.toml") if p.is_file()) if agents_root.exists() else []
    if backup and existing:
        backup_dir = backup_dir_from_env()
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup_path = backup_dir / f"{SKILL_NAME}-codex-agents-{stamp}"
        backup_path.mkdir(parents=True, exist_ok=True)
        for path in existing:
            shutil.copy2(path, backup_path / path.name)
        print(f"  backed up previous Codex custom agents to {backup_path}")
    agents_root.mkdir(parents=True, exist_ok=True)
    expected = set(names)
    for name in names:
        _atomic_write_bytes(agents_root / name, _normalized_bytes(source_dir / name))
    for path in existing:
        if path.name not in expected:
            path.unlink()
    print(f"  + Codex custom agents in {agents_root} ({len(names)} files)")
    return destination_files


def uninstall_codex_agents(agents_root: Path, dry_run: bool = False) -> None:
    """Remove only humanise_*.toml custom agents from agents_root."""
    existing = sorted(p for p in agents_root.glob("humanise_*.toml") if p.is_file()) if agents_root.exists() else []
    if dry_run:
        if existing:
            print(f"  would remove {len(existing)} Codex custom agent file(s) from {agents_root}")
        else:
            print(f"  = not installed: Codex custom agents in {agents_root}")
        return
    if not existing:
        print(f"  = not installed: Codex custom agents in {agents_root}")
        return
    for path in existing:
        path.unlink()
    print(f"  - removed {len(existing)} Codex custom agent file(s) from {agents_root}")


def selected_codex_agents_roots(
    home: Path,
    cwd: Path,
    all_platforms: bool,
    user_wide: bool,
    project: bool,
    env: dict | None = None,
) -> list[Path]:
    roots: list[Path] = []
    if user_wide:
        if all_platforms:
            roots.append(codex_agents_root(home, env))
        else:
            detected = detected_codex_agents_root(home, env=env)
            if detected is not None:
                roots.append(detected)
    if project:
        roots.append(cwd / ".codex" / "agents")
    unique: list[Path] = []
    for root in roots:
        if root not in unique:
            unique.append(root)
    return unique


def install_to(
    skills_root: Path,
    backup: bool = False,
    dry_run: bool = False,
    copy_mode: bool = False,
    canonical: Path | None = None,
    reason: str | None = None,
) -> Path:
    """Install skills_root/humanise, linking to canonical when supported and falling back to a copy."""
    destination = (skills_root / SKILL_NAME).absolute()
    if destination == SOURCE.absolute() or (destination.exists() and destination.resolve() == SOURCE.resolve()):
        print(f"  = {destination} (source folder; skipped)")
        return destination
    use_link = bool(canonical is not None and not copy_mode and destination.absolute() != canonical.absolute())
    suffix = f" ({reason})" if reason else ""
    if dry_run:
        if use_link:
            print(f"  would install to {destination} (link to {canonical}){suffix}")
        else:
            print(f"  would install to {destination}{suffix}")
        return destination
    if destination.is_symlink() or destination.exists():
        if backup:
            backup_existing(destination, backup_dir_from_env())
    destination.parent.mkdir(parents=True, exist_ok=True)
    if use_link and canonical is not None and canonical.is_dir():
        staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}-link-", dir=str(destination.parent)))
        link_path = staging / destination.name
        try:
            relative_target = os.path.relpath(canonical, destination.parent)
            link_path.symlink_to(relative_target, target_is_directory=True)
            _replace_path(link_path, destination)
            print(f"  + {destination} -> {relative_target}{suffix}")
            return destination
        except OSError:
            pass
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
    _copy_skill_tree(SOURCE, destination)
    print(f"  + {destination}{suffix}")
    return destination


def uninstall_from(skills_root: Path, dry_run: bool = False) -> None:
    """Remove skills_root/humanise if it exists. Never remove the repository source folder."""
    destination = (skills_root / SKILL_NAME).absolute()
    if destination == SOURCE.absolute() or (destination.exists() and destination.resolve() == SOURCE.resolve()):
        print(f"  = {destination} (source folder; skipped)")
        return
    if dry_run:
        if destination.is_symlink() or destination.exists():
            print(f"  would remove {destination}")
        else:
            print(f"  = not installed: {destination}")
        return
    if destination.is_symlink():
        destination.unlink()
        print(f"  - removed {destination}")
    elif destination.exists():
        shutil.rmtree(destination)
        print(f"  - removed {destination}")
    else:
        print(f"  = not installed: {destination}")


def _write_reproducible_zip(zip_path: Path, entries: list[tuple[str, bytes]]) -> int:
    """Write stored ZIP entries under a single humanise/ top-level folder, reproducibly."""
    zip_path = zip_path.resolve()
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{zip_path.name[:24]}-", suffix=".tmp", dir=str(zip_path.parent))
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_STORED) as zf:
            for relative, data in sorted(entries, key=lambda item: item[0]):
                arcname = f"{SKILL_NAME}/{relative}"
                info = zipfile.ZipInfo(arcname, date_time=FIXED_ZIP_TIME)
                info.compress_type = zipfile.ZIP_STORED
                info.create_system = 3
                info.external_attr = 0o644 << 16
                zf.writestr(info, data, compress_type=zipfile.ZIP_STORED)
        os.replace(temp_path, zip_path)
    except Exception:
        try:
            temp_path.unlink()
        except OSError:
            pass
        raise
    return len(entries)


def _skill_files(source: Path) -> list[Path]:
    return sorted(
        (
            p for p in source.rglob("*") if p.is_file() and not any(
                part in {"__pycache__", ".DS_Store"} for part in p.parts
            ) and p.suffix != ".pyc"
        ),
        key=lambda p: p.relative_to(source).as_posix(),
    )


def _gzip_stored(data: bytes) -> bytes:
    """Wrap bytes in deterministic gzip using stored deflate blocks (no zlib version drift)."""
    out = bytearray(b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff")
    chunks = [data[i:i + 65535] for i in range(0, len(data), 65535)] or [b""]
    for index, chunk in enumerate(chunks):
        final = index == len(chunks) - 1
        out.append(1 if final else 0)
        out.extend(struct.pack("<HH", len(chunk), 0xFFFF ^ len(chunk)))
        out.extend(chunk)
    out.extend(struct.pack("<II", zlib.crc32(data) & 0xFFFFFFFF, len(data) & 0xFFFFFFFF))
    return bytes(out)


def build_zip(zip_path: Path, source: Path = SOURCE) -> Path:
    """Write a ZIP whose top-level folder is humanise/, with SKILL.md inside it."""
    files = _skill_files(source)
    entries = [(path.relative_to(source).as_posix(), _normalized_bytes(path)) for path in files]
    count = _write_reproducible_zip(zip_path, entries)
    label = "file" if count == 1 else "files"
    print(f"  + {zip_path.resolve()} ({count} {label}, top-level folder: {SKILL_NAME}/)")
    return zip_path.resolve()


def build_tar_gz(tar_path: Path, source: Path = SOURCE) -> Path:
    """Write a deterministic tar.gz whose top-level folder is humanise/, for shell installers."""
    files = _skill_files(source)
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for path in files:
            data = _normalized_bytes(path)
            info = tarfile.TarInfo(f"{SKILL_NAME}/{path.relative_to(source).as_posix()}")
            info.size = len(data)
            info.mode = 0o644
            info.mtime = 0
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            archive.addfile(info, io.BytesIO(data))
    tar_path = tar_path.resolve()
    _atomic_write_bytes(tar_path, _gzip_stored(buffer.getvalue()))
    count = len(files)
    label = "file" if count == 1 else "files"
    print(f"  + {tar_path} ({count} {label}, top-level folder: {SKILL_NAME}/, deterministic tar.gz)")
    return tar_path


def build_plugin_zip(zip_path: Path) -> Path:
    """Write the authored Claude and portable Agent Plugins ZIP with humanise/ as its top folder.

    The archive holds only plugin files: .claude-plugin/plugin.json, .claude-plugin/icon.png,
    .cursor-plugin manifests, Claude .mcp.json and hooks/hooks.json, portable plugin.json,
    mcp.json, hooks.json, mcp/humanise_mcp.py, disclosure.py, docx_redline.py,
    skills/humanise/ (all scripts and references), the eleven root agents/*.md, README.md,
    and LICENSE. It excludes marketplace.json, tests, dist, repository docs, and local-only
    files.
    """
    entries: list[tuple[str, bytes]] = [
        (".claude-plugin/plugin.json", _normalized_bytes(ROOT / ".claude-plugin" / "plugin.json")),
        (".claude-plugin/icon.png", (ROOT / ".claude-plugin" / "icon.png").read_bytes()),
        (".cursor-plugin/plugin.json", _normalized_bytes(ROOT / ".cursor-plugin" / "plugin.json")),
        (".cursor-plugin/mcp.json", _normalized_bytes(ROOT / ".cursor-plugin" / "mcp.json")),
        (".mcp.json", _normalized_bytes(ROOT / ".mcp.json")),
        ("hooks/hooks.json", _normalized_bytes(ROOT / "hooks" / "hooks.json")),
        ("hooks.json", _normalized_bytes(ROOT / "hooks.json")),
        ("mcp.json", _normalized_bytes(ROOT / "mcp.json")),
        ("mcp/humanise_mcp.py", _normalized_bytes(ROOT / "mcp" / "humanise_mcp.py")),
        ("plugin.json", _normalized_bytes(ROOT / "plugin.json")),
        ("README.md", _normalized_bytes(ROOT / "README.md")),
        ("LICENSE", _normalized_bytes(ROOT / "LICENSE")),
    ]
    for path in sorted((ROOT / "agents").glob("*.md"), key=lambda item: item.name):
        entries.append((f"agents/{path.name}", _normalized_bytes(path)))
    for path in _skill_files(SOURCE):
        entries.append((f"skills/{SKILL_NAME}/{path.relative_to(SOURCE).as_posix()}", _normalized_bytes(path)))
    count = _write_reproducible_zip(zip_path, entries)
    label = "file" if count == 1 else "files"
    print(f"  + {zip_path.resolve()} ({count} {label}, top-level folder: {SKILL_NAME}/, authored Claude plugin)")
    return zip_path.resolve()


def _split_frontmatter(text: str, label: str) -> tuple[str, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"{label}: missing or malformed YAML frontmatter (--- block at the top)")
    return match.group(1), text[match.end():]


def _strip_title(text: str, label: str) -> str:
    lines = text.lstrip("\n").splitlines()
    if not lines or not lines[0].startswith("# "):
        raise ValueError(f"{label}: expected a top-level heading on the first line")
    return "\n".join(lines[1:]).lstrip("\n")


def _replace_once(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise ValueError(f"Humanise build: expected text not found ({label}). Update scripts/install.py.")
    return text.replace(old, new, 1)


def _demote_headings(text: str, levels: int = 1) -> str:
    prefix = "#" * levels
    out = []
    for line in text.splitlines():
        if re.match(r"^#{1,6} ", line):
            line = prefix + line
        out.append(line)
    return "\n".join(out)


def _specialist_playbook(spec_id: str) -> str:
    path = SOURCE / "references" / "specialists" / f"{spec_id}.md"
    if not path.is_file():
        raise ValueError(f"Missing specialist playbook: {path}")
    text = path.read_text(encoding="utf-8")
    if "\u2014" in text:
        raise ValueError(f"Em dash found in specialist playbook: {path}")
    return text


def _read_reference(name: str, allow_em_dash: bool = False) -> str:
    path = SOURCE / "references" / name
    if not path.is_file():
        raise ValueError(f"Missing reference file: {path}")
    text = path.read_text(encoding="utf-8")
    if not allow_em_dash and "\u2014" in text:
        raise ValueError(f"Em dash found in reference file: {path}")
    return text


def _toml_literal(text: str, label: str) -> str:
    if "'''" in text:
        raise ValueError(f"{label}: cannot embed triple single quotes in a TOML literal string")
    return "'''\n" + text.strip("\n") + "\n'''"


def build_specialist_manifests(claude_dir: Path, codex_dir: Path, quiet: bool = False) -> list[dict]:
    """Regenerate Claude Code plugin agents and Codex TOML subagents from the specialist playbooks."""
    claude_dir.mkdir(parents=True, exist_ok=True)
    codex_dir.mkdir(parents=True, exist_ok=True)
    expected_claude = set()
    expected_codex = set()
    outputs: list[dict] = []

    shared_rules = shared_agent_rules()
    for spec in SPECIALISTS:
        playbook = _specialist_playbook(spec["id"])
        claude_name = spec["claude"]
        codex_name = spec["codex"]
        claude_file = claude_dir / f"{claude_name}.md"
        codex_file = codex_dir / f"{codex_name}.toml"
        expected_claude.add(claude_file.name)
        expected_codex.add(codex_file.name)

        claude_text = (
            "---\n"
            f"name: {claude_name}\n"
            f"description: {json.dumps(spec['description'], ensure_ascii=False)}\n"
            "---\n\n"
            f"# Humanise {spec['title'].lower()} specialist\n\n"
            "You are the specialist subagent for this domain in Humanise, by Keshav Maheshwari "
            "(https://www.withkeshav.com, https://x.com/withkeshav). "
            "The parent Humanise agent gives you one task. Work only on that task and return the result to the parent.\n\n"
            + shared_rules
            + "\n\n## Specialist playbook\n\n"
            + playbook.strip("\n")
            + "\n"
        )
        codex_body = (
            shared_rules
            + "\n\n## Specialist playbook\n\n"
            + playbook.strip("\n")
        )
        codex_text = (
            f"name = {json.dumps(codex_name)}\n"
            f"description = {json.dumps(spec['description'], ensure_ascii=False)}\n"
            f"developer_instructions = {_toml_literal(codex_body, codex_name)}\n"
        )

        _atomic_write_bytes(claude_file, claude_text.encode("utf-8"))
        _atomic_write_bytes(codex_file, codex_text.encode("utf-8"))
        outputs.append({
            "id": spec["id"],
            "claude_path": claude_file,
            "codex_path": codex_file,
            "claude_text": claude_text,
            "codex_text": codex_text,
        })

    for path in claude_dir.glob("humanise-*.md"):
        if path.name not in expected_claude:
            path.unlink()
    for path in codex_dir.glob("humanise_*.toml"):
        if path.name not in expected_codex:
            path.unlink()

    if not quiet:
        print(f"  + {len(outputs)} Claude Code specialist agents in {claude_dir}")
        print(f"  + {len(outputs)} Codex specialist agents in {codex_dir}")
    return outputs


def _adapt_for_single_file(text: str) -> str:
    """Replace reference-file paths with appendix names for the single-file web edition."""
    pairs = [
        ("`SKILL.md`", "the main instructions at the top of this file"),
        ("SKILL.md", "the main instructions at the top of this file"),
        ("`references/specialists/<name>.md`", "the matching specialist rules in Appendix F"),
        ("references/specialists/<name>.md", "the matching specialist rules in Appendix F"),
        ("`references/triage.md`", "the Triage and meaning lock appendix"),
        ("references/triage.md", "the Triage and meaning lock appendix"),
        ("`triage.md`", "the Triage and meaning lock appendix"),
        ("`references/formatting.md`", "the Message layout and names appendix"),
        ("references/formatting.md", "the Message layout and names appendix"),
        ("`formatting.md`", "the Message layout and names appendix"),
        ("`references/patterns.md`", "the Pattern catalogue appendix"),
        ("references/patterns.md", "the Pattern catalogue appendix"),
        ("`patterns.md`", "the Pattern catalogue appendix"),
        ("`references/integrity-audit.md`", "the Integrity audit appendix"),
        ("references/integrity-audit.md", "the Integrity audit appendix"),
        ("`integrity-audit.md`", "the Integrity audit appendix"),
        ("`references/submit-checklist.md`", "the Submission checklist appendix"),
        ("references/submit-checklist.md", "the Submission checklist appendix"),
        ("`submit-checklist.md`", "the Submission checklist appendix"),
        ("`assets/voice-profile-template.md`", "the Voice profile template appendix"),
        ("assets/voice-profile-template.md", "the Voice profile template appendix"),
        ("`scripts/lint.py`", "the linter"),
        ("scripts/lint.py", "the linter"),
        (
            "When shell scripts are available, run `scripts/humanise.py lint`, `diff`, `audit`, `disclose`, or `redline` "
            "(or the matching standalone `lint.py`, `meaning_diff.py`, `integrity_check.py`, `disclosure.py`, `docx_redline.py`).",
            "When deterministic tools are available in the host, use them as checks rather than proof of meaning or authorship.",
        ),
        ("`scripts/humanise.py`", "the deterministic CLI"),
        ("scripts/humanise.py", "the deterministic CLI"),
        ("`lint.py`", "the linter"),
        ("lint.py", "the linter"),
        ("`meaning_diff.py`", "the meaning verifier"),
        ("meaning_diff.py", "the meaning verifier"),
        ("`integrity_check.py`", "the integrity auditor"),
        ("integrity_check.py", "the integrity auditor"),
        ("`disclosure.py`", "the disclosure generator"),
        ("disclosure.py", "the disclosure generator"),
        ("`docx_redline.py`", "the redline exporter"),
        ("docx_redline.py", "the redline exporter"),
    ]
    for spec in SPECIALISTS:
        target = f"the {spec['title']} specialist rules in Appendix F"
        pairs.append((f"`references/specialists/{spec['id']}.md`", target))
        pairs.append((f"references/specialists/{spec['id']}.md", target))
    pairs.extend([
        ("`references/specialists/`", "the specialist rules in Appendix F"),
        ("references/specialists/", "the specialist rules in Appendix F"),
    ])
    for old, new in pairs:
        text = text.replace(old, new)
    return text


def _drop_markdown_sections(text: str, titles: set[str]) -> str:
    """Drop selected level-2 Markdown sections from a reference file."""
    kept: list[str] = []
    skipping = False
    for line in text.splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            skipping = heading.group(1).strip() in titles
        elif re.match(r"^#\s+", line):
            skipping = False
        if not skipping:
            kept.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip("\n")


def _compact_specialist_playbook(spec_id: str) -> str:
    """Keep specialist rules and drop web-irrelevant scaffolding from the web edition."""
    playbook = _specialist_playbook(spec_id)
    compact = _drop_markdown_sections(
        playbook,
        {
            "When to use", "When not to use", "Worked example", "Output notes", "Subagent brief",
            "Copywriting fundamentals", "Website and landing page audit checklist", "Research post hybrid route",
        },
    )
    if "## Subagent brief" in compact or "**Before:**" in compact:
        raise ValueError(f"Humanise build: compact specialist retained removed sections: {spec_id}")
    return compact + "\n"


def _compact_patterns(patterns_text: str) -> str:
    """Build a quick pattern guide from the same source: preamble, 36 headings and Tell lines, tail rules."""
    body = _strip_title(patterns_text, "references/patterns.md")
    lines = body.splitlines()
    out: list[str] = []
    i = 0
    pattern_count = 0

    def emit_pattern(chunk: list[str]) -> None:
        nonlocal pattern_count
        out.append(chunk[0])
        out.append("")
        j = 1
        while j < len(chunk):
            if chunk[j].strip().startswith("**Tell:**"):
                tell: list[str] = []
                while j < len(chunk) and chunk[j].strip():
                    tell.append(chunk[j].strip())
                    j += 1
                out.extend(tell)
                out.append("")
                break
            j += 1
        pattern_count += 1

    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            if line[3:].strip() == "Worked passage":
                break
            out.append(line)
            i += 1
            block: list[str] = []
            while i < len(lines) and not lines[i].startswith("## "):
                block.append(lines[i])
                i += 1
            if any(re.match(r"^### \d+\. ", entry) for entry in block):
                chunks: list[list[str]] = []
                current: list[str] = []
                for entry in block:
                    if re.match(r"^### \d+\. ", entry):
                        if current:
                            chunks.append(current)
                        current = [entry]
                    else:
                        current.append(entry)
                if current:
                    chunks.append(current)
                for chunk in chunks:
                    if re.match(r"^### \d+\. ", chunk[0]):
                        emit_pattern(chunk)
                    else:
                        out.extend(chunk)
            else:
                out.extend(block)
            continue
        if line.strip() == "---":
            i += 1
            continue
        out.append(line)
        i += 1
    if pattern_count != 36:
        raise ValueError(f"Humanise build: compact pattern catalogue has {pattern_count} patterns, expected 36")
    result = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip("\n")
    if "\u2014" in result:
        raise ValueError("Humanise build: em dash found in compact pattern catalogue")
    return result + "\n"


def build_gemini_skill_md() -> str:
    """Build the compact single-file web edition of SKILL.md for Gemini Apps, Grok, and other single-file uploads.

    The compact edition:
    - keeps frontmatter to name and description (valid kebab-case name, at most 500 chars so Claude
      Desktop converted uploads do not truncate it, and always under the Agent Skills limit of 1024);
    - keeps the full core instructions plus integrity audit, submission checklist, voice profile template,
      and triage and meaning lock;
    - inlines a generated quick pattern guide (all 36 headings and Tell lines) and condensed specialist rules
      from the same source files, dropping worked examples, output notes, and subagent briefs;
    - contains no scripts, no reference-file paths, and no web addresses;
    - stays far below Gemini's 500,000 character instructions limit.
    """
    core_text = (SOURCE / "SKILL.md").read_text(encoding="utf-8")
    patterns_text = _read_reference("patterns.md", allow_em_dash=True)
    integrity_text = _read_reference("integrity-audit.md")
    checklist_text = _read_reference("submit-checklist.md")
    triage_text = _read_reference("triage.md")
    formatting_text = _read_reference("formatting.md")
    voice_text = (SOURCE / "assets" / "voice-profile-template.md").read_text(encoding="utf-8")
    if "\u2014" in voice_text:
        raise ValueError("Em dash found in assets/voice-profile-template.md")

    front, body = _split_frontmatter(core_text, "SKILL.md")
    name_match = re.search(r"^name:\s*(.+?)\s*$", front, re.MULTILINE)
    desc_match = re.search(r"^description:\s*(.+?)\s*$", front, re.MULTILINE)
    if not name_match or not desc_match:
        raise ValueError("SKILL.md: frontmatter must contain single-line name and description fields")
    name = name_match.group(1)
    description = desc_match.group(1)
    if not NAME_RE.fullmatch(name):
        raise ValueError(f"SKILL.md: name {name!r} is not lowercase kebab-case")
    if not (1 <= len(description) <= 500):
        raise ValueError("SKILL.md: description must be 1 to 500 characters")
    if ": " in description or description[:1] in "!&*[]{}|>@`\"'#%":
        raise ValueError("SKILL.md: description needs quoting for YAML; simplify it before building")

    body = _replace_once(
        body,
        "# Humanise\n\n",
        "# Humanise\n\n"
        "This compact single-file edition contains the skill instructions below and seven appendices at the end "
        "(Pattern catalogue quick guide, Integrity audit, Submission checklist, Voice profile template, "
        "Triage and meaning lock, Specialist rules, Message layout and names). It uses no scripts and no external files. The full "
        "specialist playbooks and pattern examples live in the repository skill.\n\n",
        "intro note",
    )
    body = _replace_once(
        body,
        "Run these checks on the finished text, not from memory. `scripts/lint.py` does the countable parts when Python 3 is available; use it on files; read for the rest.",
        "Run these checks on the finished text, not from memory. This single-file edition has no script; do every check by reading the finished text.",
        "lint script paragraph",
    )
    body = _replace_once(
        body,
        "When shell scripts exist, run `scripts/humanise.py` (`lint`, `diff`, `audit`, `disclose`, `redline`, `hygiene`, `metadata`, `similarity`, `plugin`) or the matching standalone script instead of counting words, checking meaning locks, or auditing citations by eye. When MCP tools are available, use the public `humanise_*` tools for lint, meaning diff, citation and patchwriting audit, hygiene, metadata, similarity, query pack, web ingest, and disclosure. Tools inform review; they never replace reading for sense.",
        "When MCP tools are available, use the public `humanise_*` tools for lint, meaning diff, citation and patchwriting audit, hygiene, metadata, similarity, query pack, web ingest, and disclosure. This single-file edition has no shell scripts; do the other checks by reading the finished text. Tools inform review; they never replace reading for sense.",
        "deterministic tools paragraph",
    )
    body = _replace_once(
        body,
        "and verify counts against the text.",
        "and verify every count by reading the finished text.",
        "lint script sentence",
    )
    body = _replace_once(
        body,
        "Table of specialists and their playbooks in `references/specialists/`",
        "Table of specialists and their rules in Appendix F:",
        "specialist table intro",
    )
    body = _replace_once(
        body,
        "Each playbook is at `references/specialists/<id>.md`, for example `references/specialists/legal-writing.md` and `references/specialists/finance-writing.md`.",
        "The matching specialist rules for all eleven domains are in Appendix F.",
        "specialist path sentence",
    )
    body = _replace_once(
        body,
        "If the platform can spawn subagents, delegate the matching playbook and its `Subagent brief` to a subagent, then check its work against the rules above. If it cannot, read the playbook and apply it yourself.",
        "If the platform can spawn subagents, give the subagent the matching specialist rules from this file and check its work against the rules above. If it cannot, apply the rules yourself.",
        "subagent delegation sentence",
    )
    body = _adapt_for_single_file(body)
    body, n = re.subn(
        r"\n## Reference files\n.*\Z",
        "\n" + APPENDICES_AND_CREDITS,
        body,
        flags=re.DOTALL,
    )
    if n != 1:
        raise ValueError("Humanise build: could not replace the Reference files section")

    patterns_body = _adapt_for_single_file(_compact_patterns(patterns_text))
    patterns_body = (
        "Quick guide: all 36 pattern titles and Tell lines, plus the human habits and non-evidence notes. "
        "The full pattern catalogue with before and after examples and the worked passage is in the repository skill.\n\n"
        + patterns_body
    )

    integrity_body = _strip_title(integrity_text, "references/integrity-audit.md")
    integrity_body = _replace_once(
        integrity_body,
        "https://doi.org/...",
        "doi:10.xxxx/xxxxx",
        "DOI example",
    )
    integrity_body = _adapt_for_single_file(integrity_body)

    checklist_body = _adapt_for_single_file(_strip_title(checklist_text, "references/submit-checklist.md"))
    voice_body = _adapt_for_single_file(_strip_title(voice_text, "assets/voice-profile-template.md"))
    triage_body = _adapt_for_single_file(
        _drop_markdown_sections(
            _strip_title(triage_text, "references/triage.md"),
            {"Subagent brief", "Three-pass editorial workflow", "Fallback map for uncovered genres"},
        )
    )
    formatting_body = _adapt_for_single_file(_strip_title(formatting_text, "references/formatting.md"))
    licence_text = (ROOT / "LICENSE").read_text(encoding="utf-8").strip()

    parts = [
        "---",
        f"name: {name}",
        f"description: {description}",
        "---",
        "",
        body.strip("\n"),
        "",
        "# Appendix A: Pattern catalogue",
        "",
        patterns_body.strip("\n"),
        "",
        "# Appendix B: Integrity audit",
        "",
        integrity_body.strip("\n"),
        "",
        "# Appendix C: Submission checklist",
        "",
        checklist_body.strip("\n"),
        "",
        "# Appendix D: Voice profile template",
        "",
        voice_body.strip("\n"),
        "",
        "# Appendix E: Triage and meaning lock",
        "",
        triage_body.strip("\n"),
        "",
        "# Appendix F: Specialist playbooks",
        "",
        "Use the matching specialist rules for the genre chosen in triage. The shared rules at the top of this file and the meaning lock always apply. This compact web edition keeps each specialist's core rules and drops worked examples, output notes, and subagent briefs; the full playbooks live in the repository skill. This web edition has no scripts; where a specialist rule mentions the linter, do those checks by reading.",
        "",
    ]
    for spec in SPECIALISTS:
        playbook = _adapt_for_single_file(_compact_specialist_playbook(spec["id"]))
        parts.extend([_demote_headings(playbook.strip("\n"), 1), ""])
    parts.extend([
        "# Appendix G: Message layout and names",
        "",
        formatting_body.strip("\n"),
        "",
        "# License",
        "",
        licence_text,
        "",
    ])
    result = "\n".join(parts)

    leftover = [
        needle for needle in (
            "SKILL.md", "patterns.md", "integrity-audit.md", "submit-checklist.md", "triage.md", "research.md",
            "formatting.md", "references/", "scripts/", "assets/", "voice-profile-template", "lint.py",
        )
        if needle in result
    ]
    if leftover:
        raise ValueError(f"Humanise build: file or script references left in single-file SKILL.md: {leftover}")
    urls = URL_RE.findall(result)
    if urls:
        raise ValueError(f"Humanise build: web addresses left in single-file SKILL.md: {urls[:5]}")
    if len(result) > MAX_GEMINI_CHARS:
        raise ValueError(f"Humanise build: SKILL.md is {len(result)} characters, over the {MAX_GEMINI_CHARS} limit")
    return result


def _extract_section(text: str, heading: str) -> str:
    lines = text.splitlines()
    start = None
    level = None
    for index, line in enumerate(lines):
        match = re.match(r"^(#{1,6})\s+(.*?)\s*$", line)
        if match and match.group(2) == heading:
            start = index
            level = len(match.group(1))
            break
    if start is None:
        raise ValueError(f"Humanise build: missing section heading: {heading}")
    out = [lines[start]]
    for line in lines[start + 1:]:
        match = re.match(r"^(#{1,6})\s+", line)
        if match and len(match.group(1)) <= level:
            break
        out.append(line)
    return "\n".join(out).strip()


def _drop_first_heading(section: str) -> str:
    lines = section.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        return "\n".join(lines[1:]).lstrip("\n")
    return section.strip("\n")


def _shared_rules_block() -> str:
    skill_text = (SOURCE / "SKILL.md").read_text(encoding="utf-8")
    after = skill_text.split(SHARED_RULES_MARKER, 1)[1]
    return after.split(SHARED_RULES_END, 1)[0].strip()


def _adapt_compact_refs(text: str) -> str:
    replacements = {
        "`references/integrity-audit.md`": "the Integrity audit section",
        "references/integrity-audit.md": "the Integrity audit section",
        "`references/submit-checklist.md`": "the submission checklist rules",
        "references/submit-checklist.md": "the submission checklist rules",
        "`references/formatting.md`": "the Message layout and names section",
        "references/formatting.md": "the Message layout and names section",
        "`references/patterns.md`": "the Pattern rules section",
        "references/patterns.md": "the Pattern rules section",
        "`references/triage.md`": "the Triage and meaning lock section",
        "references/triage.md": "the Triage and meaning lock section",
        "`assets/voice-profile-template.md`": "the Voice profile template section",
        "assets/voice-profile-template.md": "the Voice profile template section",
        "`scripts/lint.py`": "the deterministic tools when available",
        "scripts/lint.py": "the deterministic tools when available",
        "`SKILL.md`": "the core Humanise instructions",
        "SKILL.md": "the core Humanise instructions",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    for spec in SPECIALISTS:
        target = f"the {spec['title']} specialist rules"
        text = text.replace(f"`references/specialists/{spec['id']}.md`", target)
        text = text.replace(f"references/specialists/{spec['id']}.md", target)
    text = text.replace("`references/specialists/`", "the specialist rules")
    text = text.replace("references/specialists/", "the specialist rules")
    return text


def _skill_frontmatter(text: str) -> tuple[str, str]:
    front, _body = _split_frontmatter(text, "SKILL.md")
    name_match = re.search(r"^name:\s*(.+?)\s*$", front, re.MULTILINE)
    desc_match = re.search(r"^description:\s*(.+?)\s*$", front, re.MULTILINE)
    if not name_match or not desc_match:
        raise ValueError("SKILL.md: frontmatter must contain single-line name and description fields")
    name = name_match.group(1)
    description = desc_match.group(1)
    if not NAME_RE.fullmatch(name):
        raise ValueError(f"SKILL.md: name {name!r} is not lowercase kebab-case")
    if not (1 <= len(description) <= 500):
        raise ValueError("SKILL.md: description must be 1 to 500 characters")
    if ": " in description or description[:1] in "!&*[]{}|>@`\"'#%":
        raise ValueError("SKILL.md: description needs quoting for YAML; simplify it before building")
    return name, description


def build_core_skill_md() -> str:
    """Build the fast single-file core edition for web UIs and smaller local models."""
    skill_text = (SOURCE / "SKILL.md").read_text(encoding="utf-8")
    triage_text = _read_reference("triage.md")
    formatting_text = _read_reference("formatting.md")
    voice_text = (SOURCE / "assets" / "voice-profile-template.md").read_text(encoding="utf-8")
    if "\u2014" in voice_text:
        raise ValueError("Em dash found in assets/voice-profile-template.md")
    name, description = _skill_frontmatter(skill_text)
    rules = _shared_rules_block().replace(
        "Follow `references/formatting.md`.",
        "Follow the Message layout and names section below.",
    )
    provenance = _adapt_compact_refs(
        _extract_section(skill_text, "Provenance, authorship, and disclosure")
    )
    three_pass = _adapt_compact_refs(_extract_section(skill_text, "Three-pass editorial workflow"))
    commands = _extract_section(skill_text, "Commands and modes")
    mode_table = "\n".join(line for line in commands.splitlines() if line.startswith("|"))
    specialists = _extract_section(skill_text, "Specialists")
    specialist_table = "\n".join(line for line in specialists.splitlines() if line.startswith("|"))
    pattern_chunk = skill_text.split("**Patterns to remove first**", 1)[1].split("**Key term consistency:**", 1)[0]
    patterns = "**Patterns to remove first**" + pattern_chunk + "\n\n**Key term consistency:** pick one name for the thing and keep it."
    integrity = _adapt_compact_refs(
        _drop_first_heading(_extract_section(skill_text, "3. Integrity audit (every passage)"))
    )
    triage_levels = _adapt_compact_refs(
        _drop_first_heading(_extract_section(triage_text, "Step 2: Set the stakes level"))
    )
    meaning_checklist = _adapt_compact_refs(
        _drop_first_heading(_extract_section(triage_text, "Meaning-lock checklist"))
    )
    voice_body = _drop_first_heading(voice_text.strip("\n"))
    formatting_body = _adapt_compact_refs(
        _drop_first_heading(_extract_section(formatting_text, "Rule"))
    )
    licence_text = (ROOT / "LICENSE").read_text(encoding="utf-8").strip()
    intro = (
        "Humanise is a writing and language voice and integrity editor by Keshav Maheshwari. "
        "Voice here means writing voice and language voice: rhythm, vocabulary, stance, and emphasis on the page, "
        "not audio or speech. It edits notes, writer drafts, and AI drafts. It never invents facts, names, numbers, "
        "or citations, does not disguise AI-written text, and does not evade AI detectors or promise a detector score.\n\n"
        "Before editing, use the Triage and meaning lock section below: identify genre, audience, stakes, specialist, "
        "and lock level. In the name of giving voice, never change the soul of the writing. Style never outranks "
        "meaning, facts, or citation."
    )
    parts = [
        "---",
        f"name: {name}",
        f"description: {description}",
        "---",
        "",
        "# Humanise core edition",
        "",
        intro,
        "",
        rules,
        "",
        provenance,
        "",
        three_pass,
        "",
        "## Commands and modes",
        "",
        "| Command or argument | Mode | Output |",
        "|---|---|---|",
        *([line for line in mode_table.splitlines() if not line.startswith("| Command or argument") and not line.startswith("|---")]),
        "",
        "**Full protocol output, in this order:** Rhythm plan with routing note; revised text; integrity audit table; "
        "source manifest; rhythm report; questions for the user; AI use log entry. Quick edit returns the revised text "
        "first, then only notes the user must act on. Review and audit leave the text untouched.",
        "",
        "## Specialists",
        "",
        "Route to one primary specialist; add source-integrity and voice-rhythm as overlays. A specialist never "
        "overrides the rules above or the meaning lock.",
        "",
        *([line for line in specialist_table.splitlines() if not line.startswith("| Specialist") and not line.startswith("|---")]),
        "",
        "## Pattern rules",
        "",
        patterns.strip("\n"),
        "",
        "## Integrity audit",
        "",
        integrity.strip("\n"),
        "",
        "## Triage and meaning lock",
        "",
        triage_levels.strip("\n"),
        "",
        "### Meaning-lock checklist",
        "",
        meaning_checklist.strip("\n"),
        "",
        "## Voice profile template",
        "",
        voice_body.strip("\n"),
        "",
        "## Message layout and names",
        "",
        formatting_body.strip("\n"),
        "",
        "## License",
        "",
        licence_text,
        "",
    ]
    result = "\n".join(parts)
    if "\u2014" in result:
        raise ValueError("Humanise build: em dash found in core edition")
    for needle in ("references/", "scripts/", "assets/", "http://", "https://", "www."):
        if needle in result:
            raise ValueError(f"Humanise build: leftover {needle!r} in core edition")
    cap = int(MANIFEST["budgets"]["core_edition_bytes"])
    if len(result.encode("utf-8")) > cap:
        raise ValueError(f"Humanise build: core edition exceeds {cap} bytes")
    return result


DOMAIN_PACKS = {
    "academic-research.md": {
        "title": "Academic research pack",
        "specialists": ["academic-writing", "source-integrity", "voice-rhythm"],
        "summary": "Academic papers, theses, literature reviews, research reports, and grant proposals with citation and voice checks.",
    },
    "legal-finance.md": {
        "title": "Legal and finance pack",
        "specialists": ["legal-writing", "finance-writing", "source-integrity"],
        "summary": "Contracts, policies, legal memos, finance reports, investor notes, and source checks under a strict meaning lock.",
    },
    "comms-content.md": {
        "title": "Communications and content pack",
        "specialists": [
            "social-media", "copywriting", "blog-website", "email-workplace", "technical-docs", "fiction-narrative",
        ],
        "summary": "Social posts, copywriting, blogs, workplace email, technical docs, and narrative prose in one pack.",
    },
}


def build_domain_pack_md(filename: str, spec: dict) -> str:
    triage_text = _read_reference("triage.md")
    rules = _shared_rules_block().replace(
        "Follow `references/formatting.md`.",
        "Keep message layout, greeting, sign-off, and names exact as supplied.",
    )
    triage_levels = _adapt_compact_refs(
        _drop_first_heading(_extract_section(triage_text, "Step 2: Set the stakes level"))
    )
    meaning_checklist = _adapt_compact_refs(
        _drop_first_heading(_extract_section(triage_text, "Meaning-lock checklist"))
    )
    licence_text = (ROOT / "LICENSE").read_text(encoding="utf-8").strip()
    parts = [
        f"# Humanise: {spec['title']}",
        "",
        f"{spec['summary']} This focused pack combines {', '.join(spec['specialists'])}. Use it with "
        "the core Humanise instructions or as the domain section of your prompt. It never invents facts or citations, "
        "and it does not disguise AI-written text.",
        "",
        rules,
        "",
        "## Triage and meaning lock",
        "",
        triage_levels.strip("\n"),
        "",
        "### Meaning-lock checklist",
        "",
        meaning_checklist.strip("\n"),
        "",
        "## Specialist playbooks",
        "",
    ]
    by_id = {item["id"]: item for item in SPECIALISTS}
    for spec_id in spec["specialists"]:
        if spec_id not in by_id:
            raise ValueError(f"Humanise build: unknown specialist in pack {filename}: {spec_id}")
        playbook = _specialist_playbook(spec_id)
        body = _drop_first_heading(playbook.strip("\n"))
        body = _drop_markdown_sections(body, {"Subagent brief"})
        body = _adapt_compact_refs(body)
        body = _demote_headings(body, 1)
        parts.extend([f"## {by_id[spec_id]['title']} specialist", "", body.strip("\n"), ""])
    parts.extend(["## License", "", licence_text, ""])
    result = "\n".join(parts)
    if "\u2014" in result:
        raise ValueError(f"Humanise build: em dash found in domain pack {filename}")
    for needle in ("references/", "scripts/", "assets/"):
        if needle in result:
            raise ValueError(f"Humanise build: leftover {needle!r} in domain pack {filename}")
    cap = int(MANIFEST["budgets"]["pack_bytes"])
    if len(result.encode("utf-8")) > cap:
        raise ValueError(f"Humanise build: domain pack {filename} exceeds {cap} bytes")
    return result


def build_core_package(dist_dir: Path) -> Path:
    dist_dir = dist_dir.resolve()
    core_dir = dist_dir / "core"
    core_dir.mkdir(parents=True, exist_ok=True)
    path = core_dir / "SKILL.md"
    text = build_core_skill_md()
    _atomic_write_bytes(path, text.encode("utf-8"))
    print(f"  + {path} (core edition, {len(text.encode('utf-8')):,} bytes)")
    return path


def build_domain_packs(dist_dir: Path) -> list[Path]:
    dist_dir = dist_dir.resolve()
    pack_dir = dist_dir / "packs"
    dist_dir.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".packs-", dir=str(dist_dir)))
    outputs = []
    try:
        for filename, spec in DOMAIN_PACKS.items():
            path = staging / filename
            text = build_domain_pack_md(filename, spec)
            path.write_bytes(text.encode("utf-8"))
            outputs.append(path)
        _replace_path(staging, pack_dir)
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        raise
    final_outputs = [pack_dir / path.name for path in outputs]
    for path in final_outputs:
        size = len(path.read_bytes())
        print(f"  + {path} (domain pack, {size:,} bytes)")
    return final_outputs


def build_platform_bundles(
    base_dir: Path = ROOT,
    web_skill_md: str | None = None,
    plugin_zip_source: Path | None = None,
) -> list[Path]:
    """Write web upload files and the Claude plugin copy; remove legacy local copy trees."""
    base = base_dir.resolve()
    platforms_root = base / "platforms"
    outputs: list[Path] = []
    for app_id, skill_rel in PLATFORM_LOCAL_DIRS:
        legacy = platforms_root / app_id / Path(skill_rel) / SKILL_NAME
        if legacy.is_symlink() or legacy.exists():
            if legacy.is_symlink() or legacy.is_file():
                legacy.unlink()
            else:
                shutil.rmtree(legacy)
    web_text = build_gemini_skill_md() if web_skill_md is None else web_skill_md
    for app_id in PLATFORM_WEB_APPS:
        dest_file = platforms_root / app_id / "SKILL.md"
        _atomic_write_bytes(dest_file, web_text.encode("utf-8"))
        outputs.append(dest_file)
    plugin_source = plugin_zip_source if plugin_zip_source is not None else (ROOT / "dist" / f"{SKILL_NAME}-plugin.zip")
    if plugin_source.is_file():
        dest_zip = platforms_root / "claude-desktop" / f"{SKILL_NAME}-plugin.zip"
        _atomic_write_bytes(dest_zip, plugin_source.read_bytes())
        outputs.append(dest_zip)
    print(f"  + {len(outputs)} platform bundles synced under {platforms_root}")
    return outputs


def build_hermes_plugin(base_dir: Path = ROOT) -> Path:
    """Write a self-contained Agent Plugins 1.0.0 compatibility package for Hermes.

    Hermes v1 portable validation targets Agent Plugins 1.0.0 and its portable
    subset covers skills and stdio MCP servers. The repository root stays on
    1.1.0; this generated package is the compatibility adapter. It copies the
    complete skill tree, including disclosure.py and docx_redline.py, and the
    local stdio MCP server.
    """
    base = base_dir.resolve()
    dest_root = base / "platforms" / "hermes" / "plugin"
    dest_root.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".hermes-plugin-", dir=str(dest_root.parent)))
    try:
        plugin_manifest = {
            "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
            "name": SKILL_NAME,
            "version": MANIFEST["version"],
            "description": MANIFEST["description"],
            "author": MANIFEST["author"],
            "homepage": MANIFEST["homepage"],
            "repository": MANIFEST["repository"],
            "license": MANIFEST["license"],
            "keywords": MANIFEST["keywords"],
        }
        (staging / "plugin.json").write_bytes(
            (json.dumps(plugin_manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        )
        mcp_manifest = {
            "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
            "mcpServers": {
                SKILL_NAME: {
                    "type": "stdio",
                    "command": "python",
                    "args": [f"${{PLUGIN_ROOT}}/mcp/humanise_mcp.py"],
                }
            },
        }
        (staging / "mcp.json").write_bytes(
            (json.dumps(mcp_manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        )
        _copy_skill_tree(SOURCE, staging / "skills" / SKILL_NAME)
        mcp_dest = staging / "mcp" / "humanise_mcp.py"
        mcp_dest.parent.mkdir(parents=True, exist_ok=True)
        mcp_dest.write_bytes(_normalized_bytes(ROOT / "mcp" / "humanise_mcp.py"))
        (staging / "LICENSE").write_bytes(_normalized_bytes(ROOT / "LICENSE"))
        _replace_path(staging, dest_root)
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        raise
    print(f"  + {dest_root} (Hermes Agent Plugins 1.0.0 compatibility package)")
    return dest_root


def user_skill_targets(
    home: Path,
    all_platforms: bool = False,
    which=shutil.which,
    env: dict | None = None,
) -> list[dict]:
    """Return user-wide target details with a clear reason and shared-reading metadata."""
    env = os.environ if env is None else env
    xdg_config = Path(env.get("XDG_CONFIG_HOME") or (home / ".config")).expanduser()
    hermes = hermes_home(home, env)
    targets = [
        {
            "path": home / ".agents" / "skills",
            "reason": "shared canonical path read by Codex, OpenCode, Cursor, Grok, and Antigravity",
            "canonical": True,
            "covered_by_shared": False,
        },
        {
            "path": home / ".claude" / "skills",
            "reason": "tool-specific path for Claude Code",
            "canonical": False,
            "covered_by_shared": False,
        },
        {
            "path": hermes / "skills",
            "reason": "tool-specific path for Hermes Agent (HERMES_HOME)",
            "canonical": False,
            "covered_by_shared": False,
        },
    ]
    candidates = [
        (
            xdg_config / "opencode",
            ("opencode",),
            xdg_config / "opencode" / "skills",
            "tool-specific path for OpenCode (OpenCode also reads ~/.agents/skills)",
            True,
        ),
        (
            home / ".gemini" / "config",
            ("antigravity", "agy"),
            home / ".gemini" / "config" / "skills",
            "official tool-specific path for Antigravity (also reads ~/.agents/skills)",
            True,
        ),
        (
            home / ".cursor",
            ("cursor", "agent"),
            home / ".cursor" / "skills",
            "tool-specific path for Cursor (also reads ~/.agents/skills)",
            True,
        ),
        (
            home / ".grok",
            ("grok",),
            home / ".grok" / "skills",
            "tool-specific path for Grok CLI (also reads ~/.agents/skills)",
            True,
        ),
    ]
    for marker, commands, root, reason, covered in candidates:
        detected = all_platforms or marker.exists() or any(which(command) for command in commands)
        if detected and not any(item["path"] == root for item in targets):
            targets.append({
                "path": root,
                "reason": reason,
                "canonical": False,
                "covered_by_shared": covered,
            })
    return targets


def user_skill_roots(home: Path, all_platforms: bool = False, which=shutil.which, env: dict | None = None) -> list[Path]:
    """User-wide skill folders. Always includes universal roots, plus native tool folders when detected or when all_platforms is true."""
    return [item["path"] for item in user_skill_targets(home, all_platforms=all_platforms, which=which, env=env)]


def resolved_mcp_server(app: str | None = None, home: Path | None = None, env: dict | None = None) -> Path:
    if app == "hermes":
        env_values = os.environ if env is None else env
        installed = hermes_home(home, env_values) / "skills" / SKILL_NAME / "scripts" / "humanise_mcp.py"
        if installed.is_file() or env_values.get("HERMES_HOME"):
            return installed.resolve()
    wrapper = ROOT / "mcp" / "humanise_mcp.py"
    if wrapper.is_file():
        return wrapper.resolve()
    return (SOURCE / "scripts" / "humanise_mcp.py").resolve()


def render_mcp_config(
    app: str,
    python_executable: str | None = None,
    server_path: Path | None = None,
    home: Path | None = None,
    env: dict | None = None,
) -> str:
    """Return a paste-ready local MCP config using the resolved Python executable."""
    python_exe = str(Path(python_executable or sys.executable).resolve())
    server = str((server_path or resolved_mcp_server(app, home=home, env=env)).resolve())
    if app == "opencode":
        payload = {
            "mcp": {
                "servers": {
                    SKILL_NAME: {
                        "type": "local",
                        "command": [python_exe, server],
                        "cwd": str(ROOT),
                    }
                }
            }
        }
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if app == "codex":
        return (
            f"[mcp_servers.{SKILL_NAME}]\n"
            f"command = {json.dumps(python_exe)}\n"
            f"args = [{json.dumps(server)}]\n"
        )
    payload = {"mcpServers": {SKILL_NAME: {"command": python_exe, "args": [server]}}}
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def run_doctor_pass_through(json_output: bool = False) -> int:
    cli = SOURCE / "scripts" / "humanise.py"
    if not cli.is_file():
        print(f"error: doctor CLI not found at {cli}", file=sys.stderr)
        return 2
    command = [sys.executable, "-B", str(cli), "doctor"]
    if json_output:
        command.append("--json")
    return subprocess.run(command, cwd=str(Path.cwd()), check=False).returncode


def verify_command_for(path: Path) -> str:
    return f'"{sys.executable}" -B "{path}" doctor'


def build_gemini_package(dist_dir: Path) -> tuple[Path, Path, Path]:
    """Build the compact web edition, its ZIP fallback, and the paste-ready prompt.

    Returns (folder, zip_path, prompt_path):
    - dist_dir/gemini/humanise/SKILL.md is the compact file to select in Gemini Apps and Grok.
    - dist_dir/gemini/humanise.zip has humanise/ as its single top-level folder and one file.
    - dist_dir/humanise-prompt.md is the same compact instructions without frontmatter.
    """
    dist_dir = dist_dir.resolve()
    gemini_root = dist_dir / "gemini"
    gemini_root.mkdir(parents=True, exist_ok=True)
    folder = gemini_root / SKILL_NAME
    staging = Path(tempfile.mkdtemp(prefix=".gemini-skill-", dir=str(gemini_root)))
    try:
        skill_md = build_gemini_skill_md()
        (staging / "SKILL.md").write_bytes(skill_md.encode("utf-8"))
        _replace_path(staging, folder)
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        raise
    skill_path = folder / "SKILL.md"
    print(f"  + {skill_path} (compact web edition, {len(skill_md):,} characters)")
    zip_out = build_zip(gemini_root / f"{SKILL_NAME}.zip", source=folder)
    prompt_body = _split_frontmatter(skill_md, "web SKILL.md")[1].lstrip("\n")
    prompt_path = dist_dir / f"{SKILL_NAME}-prompt.md"
    _atomic_write_bytes(prompt_path, prompt_body.encode("utf-8"))
    print(f"  + {prompt_path} (paste-ready prompt, {len(prompt_body):,} characters)")
    return folder, zip_out, prompt_path


def update_installed_copies(
    home: Path,
    cwd: Path,
    env: dict | None = None,
    backup: bool = False,
    dry_run: bool = False,
    copy_mode: bool = False,
    link_mode: bool = False,
    skip_git_repos: bool = False,
) -> Path | None:
    """Refresh every currently detected Humanise copy and Codex custom-agent folder."""
    env = os.environ if env is None else env
    user_details = [
        item for item in user_skill_targets(home, all_platforms=True, env=env)
        if (item["path"] / SKILL_NAME).exists() or (item["path"] / SKILL_NAME).is_symlink()
    ]
    project_details: list[dict] = []
    for root, reason in (
        (cwd / ".agents" / "skills", "project shared canonical path (.agents/skills)"),
        (cwd / ".claude" / "skills", "project tool-specific path for Claude Code"),
        (cwd / ".grok" / "skills", "project tool-specific path for Grok CLI"),
    ):
        if (root / SKILL_NAME).exists() or (root / SKILL_NAME).is_symlink():
            project_details.append({
                "path": root,
                "reason": reason,
                "canonical": root == cwd / ".agents" / "skills",
                "covered_by_shared": root != cwd / ".agents" / "skills",
            })
    codex_roots: list[Path] = []
    user_codex = detected_codex_agents_root(home, env=env)
    if user_codex is not None and (
        (user_codex.exists() and any(user_codex.glob("humanise_*.toml"))) or codex_home(home, env).exists()
    ):
        codex_roots.append(user_codex)
    project_codex = cwd / ".codex" / "agents"
    if project_codex.exists() and any(project_codex.glob("humanise_*.toml")):
        codex_roots.append(project_codex)
    if not user_details and not project_details and not codex_roots:
        print("  = no installed Humanise copies found to update")
        print_update_hint()
        return None
    canonical_user = home / ".agents" / "skills" / SKILL_NAME
    canonical_project = cwd / ".agents" / "skills" / SKILL_NAME
    seen: set[Path] = set()
    verify_path: Path | None = None
    updated = 0

    def refresh(detail: dict, canonical: Path, warn_git: bool) -> None:
        nonlocal verify_path, updated
        root = detail["path"]
        destination = root / SKILL_NAME
        if destination in seen:
            return
        seen.add(destination)
        if warn_git:
            git_root = find_git_repo_root(root)
            if git_root is not None:
                print_git_repo_warning(destination, git_root, canonical)
                if skip_git_repos and detail["covered_by_shared"]:
                    print(
                        f"  = skipped {destination} (--skip-git-repos: inside git repository {git_root}; "
                        f"shared {canonical} covers this tool)"
                    )
                    return
        target_copy = copy_mode or (not link_mode and destination.exists() and not destination.is_symlink())
        install_to(
            root,
            backup=backup,
            dry_run=dry_run,
            copy_mode=target_copy,
            canonical=None if detail["canonical"] else canonical,
            reason="refresh existing " + detail["reason"],
        )
        updated += 1
        candidate = destination / "scripts" / "humanise.py"
        if detail["canonical"] and verify_path is None:
            verify_path = candidate

    for detail in user_details:
        refresh(detail, canonical_user, True)
    for detail in project_details:
        refresh(detail, canonical_project, False)
    for root in codex_roots:
        try:
            install_codex_agents(root, backup=backup, dry_run=dry_run)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return None
        updated += 1
    if updated == 0:
        print("  = no installed Humanise copies found to update")
        print_update_hint()
        return None
    return verify_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install or package the Humanise Agent Skill.")
    parser.add_argument("--user", action="store_true", help="Install user-wide (default).")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Install into every known user-wide folder, including native folders for OpenCode, Antigravity, Cursor, and Grok Build.",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Refresh every currently detected Humanise copy, Codex custom-agent folder, and HERMES_HOME copy.",
    )
    parser.add_argument(
        "--symlink",
        "--link",
        action="store_true",
        dest="link_mode",
        help="Link tool-specific paths to the shared canonical copy; falls back to a copy when links are unsupported.",
    )
    parser.add_argument(
        "--clean-legacy",
        action="store_true",
        help="Remove only humanise copies from legacy ~/.gemini/skills and ~/.gemini/antigravity/skills paths.",
    )
    parser.add_argument(
        "--skip-git-repos",
        action="store_true",
        help="Skip covered tool-specific paths that sit inside a git repository; the shared ~/.agents copy still installs.",
    )
    parser.add_argument(
        "--project",
        action="store_true",
        help="Install into .agents/skills, .claude/skills, .grok/skills, and .codex/agents in the current folder.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print target folders and actions without writing or removing anything.",
    )
    parser.add_argument(
        "--target",
        action="append",
        metavar="DIR",
        help="Install into DIR/humanise (custom skills folder). Repeatable.",
    )
    parser.add_argument(
        "--gemini",
        "--web",
        action="store_true",
        dest="gemini",
        help="Build the single-file web edition for Gemini Apps, Grok, and other .md uploads, plus ZIP fallback and paste prompt.",
    )
    parser.add_argument(
        "--zip",
        nargs="?",
        const=str(ROOT / "dist" / f"{SKILL_NAME}.zip"),
        metavar="PATH",
        help="Build the full multi-file skill ZIP for claude.ai, ChatGPT, or sharing (default: dist/humanise.zip). With the default path, also builds dist/humanise.tar.gz and dist/humanise-plugin.zip.",
    )
    parser.add_argument(
        "--plugin-zip",
        nargs="?",
        const=str(ROOT / "dist" / f"{SKILL_NAME}-plugin.zip"),
        metavar="PATH",
        help="Build the authored Claude plugin ZIP for manual upload, marketplaces, or sharing (default: dist/humanise-plugin.zip).",
    )
    parser.add_argument(
        "--platforms",
        action="store_true",
        help="Sync per-app bundles under platforms/ from skills/humanise/, including web SKILL.md files, the Claude plugin ZIP copy, and the Hermes 1.0.0 compatibility package.",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Remove installed humanise folders from the selected user-wide, project, or --target skills folders.",
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Before replacing an existing installed copy, save it under HUMANISE_BACKUP_DIR or ~/.humanise/backups.",
    )
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Copy the skill into every target instead of linking other targets to .agents/skills/humanise where supported.",
    )
    parser.add_argument(
        "--doctor",
        action="store_true",
        help="Run humanise.py doctor from this checkout and exit without installing or building.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON when used with --doctor.",
    )
    parser.add_argument(
        "--print-mcp-config",
        choices=("opencode", "claude", "cursor", "codex", "antigravity", "hermes"),
        metavar="APP",
        help="Print a local MCP config snippet with the resolved Python executable and server path, then exit.",
    )
    args = parser.parse_args(argv)

    if args.copy and args.link_mode:
        print("error: --copy and --symlink/--link cannot be combined", file=sys.stderr)
        return 2

    if args.print_mcp_config:
        if (
            args.uninstall
            or args.update
            or args.clean_legacy
            or args.skip_git_repos
            or args.gemini
            or args.zip is not None
            or args.plugin_zip is not None
            or args.platforms
            or args.user
            or args.all
            or args.project
            or args.target
        ):
            print("error: --print-mcp-config cannot be combined with install, uninstall, or build flags", file=sys.stderr)
            return 2
        print(render_mcp_config(args.print_mcp_config).rstrip())
        return 0

    if args.doctor:
        if (
            args.uninstall
            or args.update
            or args.clean_legacy
            or args.skip_git_repos
            or args.gemini
            or args.zip is not None
            or args.plugin_zip is not None
            or args.platforms
            or args.user
            or args.all
            or args.project
            or args.target
        ):
            print("error: --doctor cannot be combined with install, uninstall, or build flags", file=sys.stderr)
            return 2
        return run_doctor_pass_through(json_output=args.json)

    if args.json:
        print("error: --json is only used with --doctor", file=sys.stderr)
        return 2

    if args.uninstall and (args.gemini or args.zip is not None or args.plugin_zip is not None or args.platforms):
        print("error: --uninstall cannot be combined with --gemini, --zip, --plugin-zip, or --platforms", file=sys.stderr)
        return 2

    if args.update and (
        args.uninstall
        or args.gemini
        or args.zip is not None
        or args.plugin_zip is not None
        or args.platforms
        or args.user
        or args.all
        or args.project
        or args.target
    ):
        print("error: --update cannot be combined with install scope or build flags", file=sys.stderr)
        return 2

    if (
        args.zip is not None
        and args.plugin_zip is None
        and Path(args.zip).expanduser().resolve() == (ROOT / "dist" / f"{SKILL_NAME}.zip").resolve()
    ):
        args.plugin_zip = str(ROOT / "dist" / f"{SKILL_NAME}-plugin.zip")

    explicit = bool(args.user or args.all or args.project or args.target)
    home = Path.home()
    cwd = Path.cwd()
    env = os.environ

    if args.uninstall:
        print(f"Uninstalling {SKILL_NAME}")
        user_wide = args.all or args.user or not explicit
        if args.clean_legacy:
            clean_legacy_paths(home, dry_run=args.dry_run)
        elif existing_legacy_paths(home):
            print_legacy_warnings(home)
        if args.all:
            for root in user_skill_roots(home, all_platforms=True, env=env):
                uninstall_from(root, dry_run=args.dry_run)
        elif args.user or not explicit:
            for root in user_skill_roots(home, env=env):
                uninstall_from(root, dry_run=args.dry_run)
        if args.project:
            uninstall_from(cwd / ".agents" / "skills", dry_run=args.dry_run)
            uninstall_from(cwd / ".claude" / "skills", dry_run=args.dry_run)
            uninstall_from(cwd / ".grok" / "skills", dry_run=args.dry_run)
        for target in args.target or []:
            uninstall_from(Path(target).expanduser(), dry_run=args.dry_run)
        for codex_root in selected_codex_agents_roots(home, cwd, args.all, user_wide, args.project, env=env):
            uninstall_codex_agents(codex_root, dry_run=args.dry_run)
        return 0

    clean_only = (
        args.clean_legacy
        and not explicit
        and not args.update
        and args.zip is None
        and not args.gemini
        and not args.platforms
        and args.plugin_zip is None
    )
    if clean_only:
        clean_legacy_paths(home, dry_run=args.dry_run)
        return 0

    if args.dry_run and (args.gemini or args.zip is not None or args.plugin_zip is not None or args.platforms):
        print("error: --dry-run cannot be combined with build flags", file=sys.stderr)
        return 2

    if not (SOURCE / "SKILL.md").is_file():
        print(f"error: skill source not found at {SOURCE}", file=sys.stderr)
        return 2

    if not args.dry_run:
        try:
            manifest_outputs = build_specialist_manifests(ROOT / "agents", SOURCE / "agents")
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    do_install = (
        not args.update
        and (explicit or (args.zip is None and not args.gemini and not args.platforms and args.plugin_zip is None))
    )
    verify_path = None

    if args.clean_legacy and (do_install or args.update):
        clean_legacy_paths(home, dry_run=args.dry_run)
    elif do_install or args.update:
        print_legacy_warnings(home)

    if args.update:
        print(f"Updating {SKILL_NAME} from {SOURCE}{' (dry run)' if args.dry_run else ''}")
        verify_path = update_installed_copies(
            home,
            cwd,
            env=env,
            backup=args.backup,
            dry_run=args.dry_run,
            copy_mode=args.copy,
            link_mode=args.link_mode,
            skip_git_repos=args.skip_git_repos,
        )

    if do_install:
        print(f"Installing {SKILL_NAME} from {SOURCE}{' (dry run)' if args.dry_run else ''}")
        user_wide = args.all or args.user or not explicit
        if args.all or args.user or not explicit:
            details = user_skill_targets(home, all_platforms=args.all, env=env)
            canonical = details[0]["path"] / SKILL_NAME
            for detail in details:
                root = detail["path"]
                destination = root / SKILL_NAME
                git_root = find_git_repo_root(root)
                if git_root is not None:
                    print_git_repo_warning(destination, git_root, canonical)
                    if args.skip_git_repos and detail["covered_by_shared"]:
                        print(
                            f"  = skipped {destination} (--skip-git-repos: inside git repository {git_root}; "
                            f"shared {canonical} covers this tool)"
                        )
                        continue
                install_to(
                    root,
                    backup=args.backup,
                    dry_run=args.dry_run,
                    copy_mode=args.copy,
                    canonical=canonical,
                    reason=detail["reason"],
                )
            verify_path = canonical / "scripts" / "humanise.py"
        if args.project:
            canonical = (cwd / ".agents" / "skills" / SKILL_NAME).absolute()
            install_to(
                cwd / ".agents" / "skills",
                backup=args.backup,
                dry_run=args.dry_run,
                reason="project shared canonical path (.agents/skills)",
            )
            install_to(
                cwd / ".claude" / "skills",
                backup=args.backup,
                dry_run=args.dry_run,
                copy_mode=args.copy,
                canonical=canonical,
                reason="project tool-specific path for Claude Code",
            )
            install_to(
                cwd / ".grok" / "skills",
                backup=args.backup,
                dry_run=args.dry_run,
                copy_mode=args.copy,
                canonical=canonical,
                reason="project tool-specific path for Grok CLI",
            )
            verify_path = canonical / "scripts" / "humanise.py"
        for target in args.target or []:
            custom_root = Path(target).expanduser()
            custom_destination = custom_root / SKILL_NAME
            git_root = find_git_repo_root(custom_root)
            if git_root is not None:
                print_git_repo_warning(custom_destination, git_root, custom_root / SKILL_NAME)
            destination = install_to(
                custom_root,
                backup=args.backup,
                dry_run=args.dry_run,
                copy_mode=True,
                reason="custom --target path",
            )
            if verify_path is None:
                verify_path = destination / "scripts" / "humanise.py"
        for codex_root in selected_codex_agents_roots(home, cwd, args.all, user_wide, args.project, env=env):
            try:
                install_codex_agents(codex_root, backup=args.backup, dry_run=args.dry_run)
            except ValueError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2

    if args.gemini:
        print("Building single-file web edition")
        try:
            folder, zip_out, prompt_out = build_gemini_package(ROOT / "dist")
            print("Building core edition and domain packs")
            core_path = build_core_package(ROOT / "dist")
            pack_paths = build_domain_packs(ROOT / "dist")
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"  Select this file in Gemini > Create > Upload: {folder / 'SKILL.md'}")
        print(f"  ZIP fallback if the picker asks for one:       {zip_out}")
        print(f"  Paste-ready prompt for chats without skills:  {prompt_out}")
        print(f"  Core single file for smaller models and chats: {core_path}")
        print(f"  Focused domain packs ({len(pack_paths)}): {', '.join(path.name for path in pack_paths)}")

    if args.zip is not None:
        print("Packaging full multi-file skill")
        zip_path = Path(args.zip).expanduser()
        build_zip(zip_path)
        if zip_path.resolve() == (ROOT / "dist" / f"{SKILL_NAME}.zip").resolve():
            build_tar_gz(ROOT / "dist" / f"{SKILL_NAME}.tar.gz")

    if args.plugin_zip is not None:
        print("Packaging authored Claude plugin")
        build_plugin_zip(Path(args.plugin_zip).expanduser())

    if args.gemini or args.platforms:
        print("Syncing platform bundles")
        try:
            web_text = None
            if args.gemini:
                web_text = (ROOT / "dist" / "gemini" / "humanise" / "SKILL.md").read_text(encoding="utf-8")
            build_platform_bundles(ROOT, web_skill_md=web_text)
            build_hermes_plugin(ROOT)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    if do_install or args.update or args.gemini or args.zip is not None or args.plugin_zip is not None or args.platforms:
        print()
        print("Next steps:")
        if do_install or args.update:
            print("  - Restart or reload your agent if Humanise does not appear.")
            print("  - Claude Code / Antigravity / Hermes / Grok Build: /humanise")
            print("    Codex: $humanise or /skills   ChatGPT: @humanise")
            print("    OpenCode, Cursor, and Antigravity: ask for the Humanise skill.")
            print("  - Codex custom agents install to ~/.codex/agents or .codex/agents when selected and detected.")
            print("  - Installed copies in tool-specific paths link to the shared ~/.agents/skills/humanise copy when supported.")
            if verify_path is not None and not args.dry_run:
                print(f"  - Verify: {verify_command_for(verify_path)}")
            print_update_hint()
        if args.gemini or args.platforms:
            print("  - Per-app bundles are in platforms/<app>/. Open platforms/README.md to pick the app.")
            print("    Gemini web app: upload platforms/gemini-web-app/SKILL.md under Customise > Skills")
            print("    (Create > Upload, or humanise > More > Replace skill).")
            print("    Grok web app: upload platforms/grok-web-app/SKILL.md or paste its instructions.")
            print("  - Any chat without skill support: paste dist/humanise-prompt.md into custom instructions,")
            print("    or attach it and ask the model to follow it.")
        if args.zip is not None or args.plugin_zip is not None or args.platforms:
            print("  - claude.ai / Claude Desktop / Claude Duet: Plugins (or Customize > Plugins) > Add >")
            print("    Add marketplace, enter withkeshav/humanise, install Humanise, then turn on")
            print("    Sync automatically or use Check for updates. Duet uses the same account install.")
            print("  - Manual Claude upload: Plugins > Add > Upload plugin with")
            print("    platforms/claude-desktop/humanise-plugin.zip for the authored plugin, or")
            print("    dist/humanise.zip for a skill-only fallback. A skill-only upload is wrapped as a")
            print("    My Uploads plugin and needs manual replacement to update.")
            print("  - ChatGPT (where Skills is enabled): Plugins > Skills > Add > Upload from your computer,")
            print("    choose dist/humanise.zip or platforms/gemini-web-app/SKILL.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
