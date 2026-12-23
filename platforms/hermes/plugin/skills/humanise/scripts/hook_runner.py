#!/usr/bin/env python3
"""Universal stdin JSON hook handler for Humanise prose linting.

Usage:
    python hook_runner.py --protocol agent-plugins
    python hook_runner.py --protocol claude-code

Reads one JSON event from stdin and lints prose files touched by the tool call.
Unknown input fields are ignored. Skipped files, non-prose files, and clean
prose produce exit 0 and empty stdout (no opinion). Findings produce a single
protocol-specific JSON object on stdout.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
sys.dont_write_bytecode = True
import lint  # noqa: E402

PROSE_SUFFIXES = {".md", ".txt", ".tex", ".rst", ".mdx"}
MAX_FILE_BYTES = 1_000_000
SKIP_NAMES = {"changelog.md"}
SKIP_LOCKFILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "cargo.lock", "poetry.lock",
    "uv.lock", "gemfile.lock", "composer.lock", "go.sum", "bun.lock", "bun.lockb",
}
PATH_KEYS = (
    "file_path", "filepath", "filePath", "path", "file", "filename",
    "target_file", "targetFile", "TargetFile",
)


def is_prose_file(path: Path) -> bool:
    name = path.name.lower()
    if name in SKIP_NAMES or name in SKIP_LOCKFILES:
        return False
    if path.suffix.lower() not in PROSE_SUFFIXES:
        return False
    parts = [part.lower() for part in path.parts]
    for index in range(len(parts) - 1):
        if parts[index] == "tests" and parts[index + 1] == "fixtures":
            return False
    return True


def _add_path(target: list[str], value) -> None:
    if isinstance(value, str) and value.strip():
        target.append(value.strip())


def extract_paths(payload: dict) -> list[str]:
    paths: list[str] = []

    profile = payload.get("tool_profile")
    if isinstance(profile, dict):
        profile_input = profile.get("input")
        if isinstance(profile_input, dict):
            operations = profile_input.get("operations")
            if isinstance(operations, list):
                for operation in operations:
                    if isinstance(operation, dict):
                        for key in ("path", "from", "to"):
                            _add_path(paths, operation.get(key))
            for key in PATH_KEYS:
                _add_path(paths, profile_input.get(key))

    for container_key in ("tool_input", "tool_result", "tool_response"):
        container = payload.get(container_key)
        if isinstance(container, dict):
            for key in PATH_KEYS:
                _add_path(paths, container.get(key))
            nested = container.get("file")
            if isinstance(nested, dict):
                for key in PATH_KEYS:
                    _add_path(paths, nested.get(key))

    unique: list[str] = []
    for value in paths:
        if value not in unique:
            unique.append(value)
    return unique


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1252", errors="replace")


def _within(base: Path, path: Path) -> bool:
    return path == base or base in path.parents


def lint_payload(payload: dict) -> str:
    cwd_value = payload.get("cwd")
    try:
        base = Path(cwd_value).expanduser().resolve() if isinstance(cwd_value, str) and cwd_value.strip() else Path.cwd().resolve()
    except OSError:
        base = Path.cwd().resolve()
    files: list[tuple[Path, list[str]]] = []
    for raw_path in extract_paths(payload):
        path = Path(raw_path).expanduser()
        if not path.is_absolute():
            path = base / path
        try:
            path = path.resolve()
        except OSError:
            continue
        if not _within(base, path) or not path.is_file() or not is_prose_file(path):
            continue
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
            config = lint.load_lint_config(path)
        except (OSError, ValueError):
            config = dict(lint.DEFAULT_CONFIG)
        try:
            result = lint.analyse(_read_text(path), source=str(path), config=config)
        except OSError:
            continue
        warnings = [
            finding["message"]
            for finding in result.get("findings", [])
            if finding.get("level") == "warn"
        ]
        if warnings:
            files.append((path, warnings))
    if not files:
        return ""
    lines = []
    for path, warnings in files:
        summary = "; ".join(warnings[:4])
        if len(warnings) > 4:
            summary += f"; and {len(warnings) - 4} more"
        lines.append(f"{path.name}: {summary}")
    return "Humanise prose lint found issues after the edit. Review before accepting:\n" + "\n".join(lines)


def protocol_output(protocol: str, message: str) -> dict | None:
    if not message:
        return None
    if protocol == "agent-plugins":
        return {"additional_context": message}
    if protocol == "claude-code":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": message,
            }
        }
    raise ValueError(f"unsupported protocol: {protocol}")


def run(protocol: str, raw_stdin: str) -> str:
    try:
        payload = json.loads(raw_stdin)
    except json.JSONDecodeError:
        return ""
    if not isinstance(payload, dict):
        return ""
    try:
        message = lint_payload(payload)
        output = protocol_output(protocol, message)
    except Exception as exc:  # hooks must fail softly and never crash a session
        print(f"humanise hook_runner: {exc}", file=sys.stderr)
        return ""
    if output is None:
        return ""
    return json.dumps(output, ensure_ascii=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Humanise universal hook runner.")
    parser.add_argument(
        "--protocol",
        required=True,
        choices=("agent-plugins", "claude-code"),
        help="Hook protocol for the JSON input and output shape.",
    )
    args = parser.parse_args(argv)
    raw = sys.stdin.read()
    rendered = run(args.protocol, raw)
    if rendered:
        print(rendered)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
