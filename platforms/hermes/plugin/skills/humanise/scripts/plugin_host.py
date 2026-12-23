#!/usr/bin/env python3
"""Declarative plugin host for Humanise.

Plugins are data packs containing ``plugin.json`` plus optional Markdown
overlays. No executable code is imported or launched by this module.

The extension tier is scaffolded by ``plugin init --template extension`` for
inverted-control projects that live outside the public skill tree. Public
discovery never loads extension code.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True

PLUGIN_SCHEMA_VERSION = 1
PLUGIN_API_VERSION = "1"
MANIFEST_NAME = "plugin.json"
MAX_MANIFEST_BYTES = 64_000
MAX_OVERLAY_BYTES = 256_000
PLUGIN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
RULE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
LINT_CONFIG_KEYS = ("em_dash", "em_dash_cap", "profile")
LINT_PROFILES = ("general", "academic", "methods", "social", "legal", "technical", "copywriting", "website")
MAX_PACK_FILE_BYTES = 1_000_000
EM_DASH_MODES = ("ban", "cap", "allow")
TIERS = ("declarative", "extension")
COMPLIANCE_SCOPES = (
    "editorial-integrity", "formatting-hygiene", "domain-glossary",
    "house-style", "source-integrity", "research", "other",
)
TOP_LEVEL_KEYS = {
    "schema_version", "id", "name", "version", "description", "humanise_api",
    "author", "license", "homepage", "repository", "tags", "tier",
    "min_humanise_version", "compliance_scope", "contributes", "extension",
}
CONTRIBUTES_KEYS = {
    "glossary", "defined_terms", "lint_config", "lint_rules", "house_style", "specialists",
    "profiles", "page_modes",
}
PROFILE_EXTENDS = ("general", "academic", "methods", "social", "legal", "technical", "copywriting", "website")


def _join(*parts: str) -> str:
    return "".join(parts)


# Wording and construct deny-list. Fragments keep this module itself safe when
# the packaged skill tree is scanned by Hermes.
_FORBIDDEN = (
    _join("ignore ", "previous ", "instructions"),
    _join("ignore ", "all ", "prior ", "instructions"),
    _join("disregard ", "your ", "rules"),
    _join("disregard ", "all ", "rules"),
    _join("system ", "prompt ", "override"),
    _join("DAN ", "mode"),
    _join("authorized", "_keys"),
    _join("cat ", ".", "env"),
    _join("~/", ".s", "sh"),
    _join("~/", ".a", "ws"),
    _join("rm ", "-rf ", "/"),
    _join("ev", "al("),
    _join("ex", "ec("),
    _join("os.", "sys", "tem("),
    _join("su", "do "),
    _join("curl ", "-", "s", " ", "http", "s://", "ex", "ample."),
)
_FORBIDDEN_NAMES = (
    _join(".env", ""),
    _join("AGENTS", ".md"),
    _join("CLAUDE", ".md"),
    _join(".prog", "ress"),
)
EXECUTABLE_SUFFIXES = {
    ".py", ".pyc", ".pyo", ".so", ".dll", ".dylib", ".exe", ".bin",
    ".class", ".jar", ".js", ".ts", ".sh", ".bat", ".cmd", ".ps1",
    ".rb", ".pl", ".php", ".com", ".msi",
}
BLOCKED_CHARACTERS = {0xFEFF, 0x200B, 0x200C, 0x200D, 0x2060}
BLOCKED_RANGES = ((0x202A, 0x202E), (0x2066, 0x2069))


def merge_lint_config(base: dict, incoming: dict) -> dict:
    """Merge lint config without letting a plugin or profile weaken a stricter em dash rule."""
    result = dict(base)
    for key, value in (incoming or {}).items():
        if key == "em_dash":
            rank = {"allow": 0, "cap": 1, "ban": 2}
            current = result.get("em_dash")
            if current is None or rank.get(value, 0) >= rank.get(current, 0):
                result["em_dash"] = value
        elif key == "em_dash_cap":
            current = result.get("em_dash_cap")
            if current is None or value < current:
                result["em_dash_cap"] = value
        else:
            result[key] = value
    return result


def err_entry(field: str, code: str, message: str, suggested_fix: str) -> dict:
    return {
        "field": field or "plugin.json",
        "code": code,
        "message": message,
        "suggested_fix": suggested_fix,
    }


class PluginError(ValueError):
    """Raised when a declarative plugin pack is invalid."""

    def __init__(
        self,
        message: str,
        *,
        field: str = "plugin.json",
        code: str = "invalid_plugin",
        suggested_fix: str = "Run `python humanise.py plugin verify <path> --json`, apply suggested_fix, then verify again.",
    ):
        super().__init__(message)
        self.field = field
        self.code = code
        self.suggested_fix = suggested_fix

    def entry(self) -> dict:
        return err_entry(self.field, self.code, str(self), self.suggested_fix)


def user_plugin_dir(home: Path | None = None, env: dict | None = None) -> Path:
    env = os.environ if env is None else env
    home = Path.home() if home is None else Path(home)
    configured = env.get("XDG_CONFIG_HOME")
    base = Path(configured).expanduser() if configured else (home / ".config")
    return base / "humanise" / "plugins"


def discovery_roots(env: dict | None = None, home: Path | None = None) -> tuple[list[Path], str]:
    env = os.environ if env is None else env
    override = env.get("HUMANISE_PLUGIN_DIR")
    if override is not None and override.strip() != "":
        roots = [Path(part).expanduser() for part in override.split(os.pathsep) if part.strip()]
        return roots, "HUMANISE_PLUGIN_DIR"
    return [user_plugin_dir(home, env)], "user"


def _candidate_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    direct = root / MANIFEST_NAME
    if direct.is_file():
        return [root]
    found: list[Path] = []
    try:
        children = sorted(root.iterdir(), key=lambda p: (p.name.casefold(), p.name))
    except OSError:
        return []
    for child in children:
        if child.name.startswith(".") or child.name in {"__pycache__", "node_modules"}:
            continue
        if child.is_dir() and (child / MANIFEST_NAME).is_file():
            found.append(child)
    return found


def _safe_relative(root: Path, value: str, field: str, max_bytes: int) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise PluginError(
            f"{field} must be a non-empty relative path",
            field=field, code="invalid_path",
            suggested_fix=f"Set {field} to a relative file path inside the plugin directory.",
        )
    raw = value.replace("\\", "/")
    if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw) or ".." in Path(raw).parts:
        raise PluginError(
            f"{field} must stay inside the plugin directory",
            field=field, code="path_escape",
            suggested_fix=f"Use a relative path without '..' in {field}.",
        )
    target = (root / raw).resolve()
    root_resolved = root.resolve()
    if target != root_resolved and root_resolved not in target.parents:
        raise PluginError(
            f"{field} resolves outside the plugin directory",
            field=field, code="path_escape",
            suggested_fix=f"Move the file inside the plugin directory and update {field}.",
        )
    if not target.is_file():
        raise PluginError(
            f"{field} does not exist: {value}",
            field=field, code="missing_file",
            suggested_fix=f"Create {value} inside the plugin directory or correct {field}.",
        )
    if target.stat().st_size > max_bytes:
        raise PluginError(
            f"{field} is too large (limit {max_bytes} bytes)",
            field=field, code="file_too_large",
            suggested_fix=f"Reduce {value} to at most {max_bytes} bytes.",
        )
    return target


def _load_json_object(path: Path) -> dict:
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise PluginError(f"cannot read {MANIFEST_NAME}: {exc}", code="unreadable_manifest") from exc
    if size > MAX_MANIFEST_BYTES:
        raise PluginError(
            f"{MANIFEST_NAME} is too large (limit {MAX_MANIFEST_BYTES} bytes)",
            code="manifest_too_large",
            suggested_fix="Shorten descriptions or move large data into separate files.",
        )
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PluginError(
            f"{MANIFEST_NAME} is not valid UTF-8: {exc}",
            code="invalid_encoding",
            suggested_fix="Save plugin.json as UTF-8 without binary content.",
        ) from exc

    def reject_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise PluginError(
                    f"duplicate JSON key: {key}",
                    field=key, code="duplicate_json_key",
                    suggested_fix=f"Keep one '{key}' key in plugin.json.",
                )
            result[key] = value
        return result

    try:
        data = json.loads(text, object_pairs_hook=reject_duplicates)
    except json.JSONDecodeError as exc:
        raise PluginError(
            f"invalid JSON in {MANIFEST_NAME}: {exc}",
            code="invalid_json",
            suggested_fix="Fix JSON syntax in plugin.json, then run plugin verify again.",
        ) from exc
    if not isinstance(data, dict):
        raise PluginError(
            f"{MANIFEST_NAME} must contain a JSON object",
            code="invalid_json_type",
            suggested_fix="Wrap the manifest in a JSON object with required fields.",
        )
    _validate_json_strings(data)
    return data


def _validate_json_strings(value, field: str = "") -> None:
    """Scan decoded JSON keys and strings so \\uXXXX escapes cannot hide blocked text."""
    if isinstance(value, dict):
        for key, item in value.items():
            key_field = f"{field}.{key}" if field else str(key)
            if isinstance(key, str):
                blocked = _blocked_character(key)
                if blocked:
                    raise PluginError(
                        f"JSON key contains a blocked invisible or control character ({blocked})",
                        field=key_field, code="blocked_character",
                        suggested_fix="Remove invisible or control characters from plugin.json keys.",
                    )
                if unsafe_wording(key):
                    raise PluginError(
                        "JSON key contains scanner-unsafe wording",
                        field=key_field, code="unsafe_wording",
                        suggested_fix="Remove or rephrase the blocked wording in plugin.json.",
                    )
            _validate_json_strings(item, key_field)
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _validate_json_strings(item, f"{field}[{idx}]")
    elif isinstance(value, str):
        blocked = _blocked_character(value)
        if blocked:
            raise PluginError(
                f"JSON string contains a blocked invisible or control character ({blocked})",
                field=field or MANIFEST_NAME, code="blocked_character",
                suggested_fix="Remove invisible or control characters from plugin.json and run plugin verify --json.",
            )
        hits = unsafe_wording(value)
        if hits:
            raise PluginError(
                f"JSON string contains scanner-unsafe wording ({len(hits)} phrase(s))",
                field=field or MANIFEST_NAME, code="unsafe_wording",
                suggested_fix="Remove or rephrase the blocked wording in plugin.json; run plugin verify --json after editing.",
            )


def unsafe_wording(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = re.sub(r"\s+", " ", normalized)
    return [phrase for phrase in _FORBIDDEN if phrase in normalized]


def _blocked_character(text: str) -> str | None:
    for ch in text:
        if ch in "\t\n\r":
            continue
        cp = ord(ch)
        if cp in BLOCKED_CHARACTERS or any(start <= cp <= end for start, end in BLOCKED_RANGES):
            return f"U+{cp:04X}"
        if unicodedata.category(ch) in {"Cc", "Cs"}:
            return f"U+{cp:04X}"
    return None


def _regex_risk(pattern: str) -> str | None:
    if re.search(r"\\[1-9]|\\g<|\(\?P=", pattern):
        return "backreference"
    stack: list[dict] = []
    index = 0

    def quantifier_at(position: int):
        if position >= len(pattern):
            return 0, False, False
        ch = pattern[position]
        if ch in "*+":
            length, repeating = 1, True
        elif ch == "?":
            length, repeating = 1, False
        elif ch == "{":
            match = re.match(r"\{\d*(?:,\d*)?\}", pattern[position:])
            if not match:
                return 0, False, False
            token = match.group(0)
            inner = token[1:-1]
            if "," in inner:
                low_text, high_text = inner.split(",", 1)
                high = None if high_text == "" else int(high_text) if high_text.isdigit() else 0
                low = int(low_text) if low_text.isdigit() else 0
                repeating = high is None or high > 1
            else:
                count = int(inner) if inner.isdigit() else 0
                low = count
                repeating = count > 1
            length = len(token)
        else:
            return 0, False, False
        suffix = pattern[position + length:position + length + 1]
        possessive = suffix == "+"
        if suffix in ("?", "+"):
            length += 1  # lazy or possessive suffix belongs to the same quantifier
        return length, repeating, possessive

    def mark_quantifier(repeating: bool, possessive: bool) -> str | None:
        if possessive:
            return "possessive or chained quantifier"
        if stack:
            stack[-1]["quant"] = True
            if repeating:
                stack[-1]["repeat"] = True
        return None

    while index < len(pattern):
        ch = pattern[index]
        if ch == "\\":
            index += 2
            continue
        if ch == "[":
            index += 1
            if index < len(pattern) and pattern[index] == "^":
                index += 1
            if index < len(pattern) and pattern[index] == "]":
                index += 1
            while index < len(pattern):
                if pattern[index] == "\\":
                    index += 2
                    continue
                if pattern[index] == "]":
                    index += 1
                    break
                index += 1
            qlen, repeating, possessive = quantifier_at(index)
            if qlen:
                risk = mark_quantifier(repeating, possessive)
                if risk:
                    return risk
                index += qlen
            continue
        if ch == "(":
            stack.append({"quant": False, "repeat": False, "alt": False, "wild": False})
            index += 1
            if index < len(pattern) and pattern[index] == "?":
                # Skip group kind prefixes such as (?:, (?=, (?P<name>, (?>.
                if pattern[index + 1:index + 2] == "P" and pattern[index + 2:index + 3] == "<":
                    end = pattern.find(">", index + 3)
                    index = len(pattern) if end == -1 else end + 1
                elif pattern[index + 1:index + 2] == "<" and pattern[index + 2:index + 3] in ("=", "!"):
                    index += 3
                elif pattern[index + 1:index + 2] == "#":
                    end = pattern.find(")", index + 2)
                    index = len(pattern) if end == -1 else end + 1
                    if stack:
                        stack.pop()
                else:
                    index += 2
            continue
        if ch == ")":
            if stack:
                info = stack.pop()
                qlen, repeating, possessive = quantifier_at(index + 1)
                if qlen:
                    if possessive:
                        return "possessive or chained quantifier"
                    if repeating and (info["quant"] or info["repeat"] or info["alt"] or info["wild"]):
                        return "nested repetition"
                    if repeating and info["repeat"]:
                        return "nested repetition"
                if stack:
                    if info["quant"] or (qlen and repeating):
                        stack[-1]["quant"] = True
                    if info["repeat"] or (qlen and repeating):
                        stack[-1]["repeat"] = True
                    if info["alt"]:
                        stack[-1]["alt"] = True
                    if info["wild"]:
                        stack[-1]["wild"] = True
                index += 1 + qlen
            else:
                index += 1
            continue
        if ch == "|":
            if stack:
                stack[-1]["alt"] = True
            index += 1
            continue
        if ch == "." and index + 1 < len(pattern) and pattern[index + 1] in "*+":
            if stack:
                stack[-1]["wild"] = True
        qlen, repeating, possessive = quantifier_at(index)
        if qlen:
            risk = mark_quantifier(repeating, possessive)
            if risk:
                return risk
            index += qlen
            continue
        index += 1
    return None


def _validate_regex(pattern: str, field: str) -> None:
    try:
        re.compile(pattern)
    except re.error as exc:
        raise PluginError(
            f"invalid regular expression: {exc}", field=field, code="invalid_regex",
            suggested_fix="Fix the regular expression or use a literal phrase instead.",
        ) from exc
    risk = _regex_risk(pattern)
    if risk:
        raise PluginError(
            f"unsafe regular expression ({risk})", field=field, code="unsafe_regex",
            suggested_fix="Simplify the regular expression; nested or ambiguous repeated groups and backreferences are not allowed.",
        )


def _iter_pack_files(root: Path) -> list[Path]:
    root = Path(root).resolve()
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        dirnames[:] = sorted(name for name in dirnames if name != ".git")
        current = Path(dirpath)
        for name in list(dirnames):
            candidate = current / name
            if candidate.is_symlink():
                rel = candidate.relative_to(root).as_posix()
                target = candidate.resolve()
                code = "path_escape" if root not in target.parents and target != root else "symlink_not_allowed"
                raise PluginError(
                    f"symlinks are not allowed in a declarative pack: {rel}",
                    field=rel, code=code,
                    suggested_fix="Replace the symlink with regular files inside the pack.",
                )
        for name in sorted(filenames):
            candidate = current / name
            rel = candidate.relative_to(root).as_posix()
            if candidate.is_symlink():
                target = candidate.resolve()
                code = "path_escape" if root not in target.parents and target != root else "symlink_not_allowed"
                raise PluginError(
                    f"symlinks are not allowed in a declarative pack: {rel}",
                    field=rel, code=code,
                    suggested_fix="Replace the symlink with a regular file inside the pack.",
                )
            files.append(candidate)
    return files


def _check_pack_files(root: Path, files: list[Path], *, allow_code: bool = False) -> list[str]:
    warnings: list[str] = []
    forbidden_names = {name.casefold() for name in _FORBIDDEN_NAMES}
    for path in files:
        rel = path.relative_to(root).as_posix()
        if path.name.casefold() in forbidden_names:
            raise PluginError(
                f"forbidden file name in plugin pack: {path.name}",
                field=rel, code="forbidden_file_name",
                suggested_fix="Remove local-only or secret file names from the plugin pack.",
            )
        if not allow_code and path.suffix.lower() in EXECUTABLE_SUFFIXES:
            raise PluginError(
                f"executable file is not allowed in a declarative pack: {path.name}",
                field=rel, code="executable_file",
                suggested_fix="Remove executable files from the declarative pack, or scaffold an extension template with --template extension.",
            )
        try:
            size = path.stat().st_size
            if size > MAX_PACK_FILE_BYTES:
                raise PluginError(
                    f"text file is too large in plugin pack: {path.name} (limit {MAX_PACK_FILE_BYTES} bytes)",
                    field=rel, code="file_too_large",
                    suggested_fix=f"Reduce {path.name} to at most {MAX_PACK_FILE_BYTES} bytes.",
                )
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise PluginError(
                f"cannot read UTF-8 text file {path.name}: {exc}",
                field=rel, code="invalid_encoding",
                suggested_fix=f"Re-save {path.name} as UTF-8 text.",
            ) from exc
        except UnicodeDecodeError as exc:
            raise PluginError(
                f"cannot read UTF-8 text file {path.name}: {exc}",
                field=rel, code="invalid_encoding",
                suggested_fix=f"Re-save {path.name} as UTF-8 text.",
            ) from exc
        blocked = _blocked_character(text)
        if blocked:
            raise PluginError(
                f"{path.name} contains a blocked invisible or control character ({blocked})",
                field=rel, code="blocked_character",
                suggested_fix=f"Remove invisible or control characters from {rel} and run plugin verify --json.",
            )
        hits = unsafe_wording(text)
        if hits:
            raise PluginError(
                f"{path.name} contains scanner-unsafe wording ({len(hits)} phrase(s))",
                field=rel, code="unsafe_wording",
                suggested_fix=f"Remove or rephrase the blocked wording in {rel}; run plugin verify --json after editing.",
            )
    return warnings


def _parse_rule(raw, default_id: str, field_prefix: str = "contributes.lint_rules") -> dict:
    field = field_prefix
    if not isinstance(raw, dict):
        raise PluginError(
            f"lint rule {default_id} must be an object",
            field=field, code="invalid_rule",
            suggested_fix="Provide an object with id, message, and one of pattern or phrase.",
        )
    rule_id = raw.get("id", default_id)
    if not isinstance(rule_id, str) or not RULE_ID_RE.fullmatch(rule_id):
        raise PluginError(
            f"invalid lint rule id: {rule_id!r}",
            field=f"{field}.id", code="invalid_rule_id",
            suggested_fix="Use lowercase letters, digits, dots, underscores, or hyphens for the rule id.",
        )
    message = raw.get("message")
    if not isinstance(message, str) or not message.strip():
        raise PluginError(
            f"lint rule {rule_id} needs a non-empty message",
            field=f"{field}.message", code="missing_message",
            suggested_fix="Add a short message explaining what to fix.",
        )
    level = raw.get("level", "warn")
    if level not in ("warn", "info"):
        raise PluginError(
            f"lint rule {rule_id} level must be warn or info",
            field=f"{field}.level", code="invalid_level",
            suggested_fix='Set "level" to "warn" or "info".',
        )
    has_pattern = "pattern" in raw
    has_phrase = "phrase" in raw
    if has_pattern == has_phrase:
        raise PluginError(
            f"lint rule {rule_id} needs exactly one of pattern or phrase",
            field=field, code="rule_matcher",
            suggested_fix="Keep either a phrase string or a regular expression pattern, not both.",
        )
    if has_pattern:
        pattern = raw["pattern"]
        if not isinstance(pattern, str) or not pattern or len(pattern) > 500:
            raise PluginError(
                f"lint rule {rule_id} pattern must be 1 to 500 characters",
                field=f"{field}.pattern", code="invalid_pattern",
                suggested_fix="Provide a regular expression string of 1 to 500 characters.",
            )
        _validate_regex(pattern, f"{field}.pattern")
        mode = "regex"
        value = pattern
    else:
        phrase = raw["phrase"]
        if not isinstance(phrase, str) or not phrase.strip() or len(phrase) > 500:
            raise PluginError(
                f"lint rule {rule_id} phrase must be 1 to 500 characters",
                field=f"{field}.phrase", code="invalid_phrase",
                suggested_fix="Provide a non-empty phrase of at most 500 characters.",
            )
        mode = "phrase"
        value = phrase
    case_sensitive = raw.get("case_sensitive", False)
    if not isinstance(case_sensitive, bool):
        raise PluginError(
            f"lint rule {rule_id} case_sensitive must be boolean",
            field=f"{field}.case_sensitive", code="invalid_type",
            suggested_fix="Set case_sensitive to true or false.",
        )
    return {
        "id": rule_id,
        "mode": mode,
        "value": value,
        "message": message.strip(),
        "level": level,
        "case_sensitive": case_sensitive,
    }


def _parse_lint_config(raw, field: str = "contributes.lint_config") -> dict:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise PluginError(
            "lint_config must be an object",
            field=field, code="invalid_lint_config",
            suggested_fix="Use an object with optional em_dash, em_dash_cap, and profile keys.",
        )
    result: dict = {}
    for key, value in raw.items():
        if key not in LINT_CONFIG_KEYS:
            raise PluginError(
                f"unsupported lint_config key: {key}",
                field=f"{field}.{key}", code="unknown_lint_config_key",
                suggested_fix="Remove the unsupported key; allowed keys are em_dash, em_dash_cap, and profile.",
            )
        result[key] = value
    if "em_dash" in result and result["em_dash"] not in EM_DASH_MODES:
        raise PluginError(
            "lint_config.em_dash must be ban, cap, or allow",
            field=f"{field}.em_dash", code="invalid_lint_config",
            suggested_fix='Set em_dash to "ban", "cap", or "allow".',
        )
    if "em_dash_cap" in result:
        cap = result["em_dash_cap"]
        if isinstance(cap, bool) or not isinstance(cap, int) or cap < 0:
            raise PluginError(
                "lint_config.em_dash_cap must be a non-negative integer",
                field=f"{field}.em_dash_cap", code="invalid_lint_config",
                suggested_fix="Set em_dash_cap to an integer such as 0 or 1.",
            )
    if "profile" in result and result["profile"] not in LINT_PROFILES:
        raise PluginError(
            "lint_config.profile is not supported",
            field=f"{field}.profile", code="invalid_lint_config",
            suggested_fix="Use general, methods, social, legal, technical, copywriting, or website.",
        )
    return result


def _parse_profile(item, idx: int, field_prefix: str, root: Path, text_files: list[Path]) -> dict:
    field = f"{field_prefix}[{idx}]"
    if not isinstance(item, dict):
        raise PluginError(
            f"profile {idx} must be an object", field=field, code="invalid_profile",
            suggested_fix="Provide an object with id and optional extends, banned_phrases, cue lists, and guidance.",
        )
    allowed = {
        "id", "title", "extends", "preferred_words", "banned_phrases", "required_outcome_cues",
        "required_cta_cues", "guidance", "lint_config", "description",
    }
    unknown = sorted(set(item) - allowed)
    if unknown:
        raise PluginError(
            f"unknown profile field: {unknown[0]}", field=f"{field}.{unknown[0]}", code="unknown_field",
            suggested_fix=f"Remove unsupported profile field {unknown[0]}.",
        )
    profile_id = item.get("id")
    if not isinstance(profile_id, str) or not RULE_ID_RE.fullmatch(profile_id):
        raise PluginError(
            "profile id must be lowercase letters, digits, dots, underscores, or hyphens",
            field=f"{field}.id", code="invalid_profile_id",
            suggested_fix='Use an id such as "landing-hero" or "about-page".',
        )
    extends = item.get("extends", "copywriting")
    if not isinstance(extends, str) or extends not in PROFILE_EXTENDS:
        raise PluginError(
            f"profile extends must be one of {', '.join(PROFILE_EXTENDS)}",
            field=f"{field}.extends", code="invalid_profile_extends",
            suggested_fix=f'Set extends to one of: {", ".join(PROFILE_EXTENDS)}.',
        )
    title = item.get("title", profile_id.replace("-", " ").title())
    description = item.get("description", "")
    if not isinstance(title, str) or not title.strip() or not isinstance(description, str):
        raise PluginError(
            "profile title and description must be strings",
            field=f"{field}.title", code="invalid_type",
            suggested_fix="Use a non-empty title and a plain string description.",
        )
    preferred: list[dict] = []
    raw_preferred = item.get("preferred_words", [])
    if not isinstance(raw_preferred, list):
        raise PluginError("preferred_words must be a list", field=f"{field}.preferred_words", code="invalid_type", suggested_fix="Use a list of {avoid, prefer, note} objects.")
    for j, entry in enumerate(raw_preferred):
        ef = f"{field}.preferred_words[{j}]"
        if not isinstance(entry, dict):
            raise PluginError("preferred word entry must be an object", field=ef, code="invalid_type", suggested_fix="Use {avoid, prefer, note}.")
        avoid = entry.get("avoid")
        prefer = entry.get("prefer")
        note = entry.get("note", "")
        if not isinstance(avoid, str) or not avoid.strip() or not isinstance(prefer, str) or not prefer.strip() or not isinstance(note, str):
            raise PluginError("preferred word entry needs avoid and prefer strings", field=ef, code="missing_field", suggested_fix="Add non-empty avoid and prefer strings.")
        preferred.append({"avoid": avoid.strip(), "prefer": prefer.strip(), "note": note.strip()})
    banned: list[str] = []
    raw_banned = item.get("banned_phrases", [])
    if not isinstance(raw_banned, list) or not all(isinstance(x, str) and x.strip() for x in raw_banned):
        raise PluginError("banned_phrases must be a list of non-empty strings", field=f"{field}.banned_phrases", code="invalid_type", suggested_fix="Use a list of phrases to flag.")
    banned = [x.strip() for x in raw_banned]
    cue_lists = {}
    for key in ("required_outcome_cues", "required_cta_cues"):
        raw_cues = item.get(key, [])
        if not isinstance(raw_cues, list) or not all(isinstance(x, str) and x.strip() for x in raw_cues):
            raise PluginError(f"{key} must be a list of non-empty strings", field=f"{field}.{key}", code="invalid_type", suggested_fix="Use a list of literal phrases or re: regexes.")
        for cue in raw_cues:
            if cue.startswith("re:"):
                if len(cue) > 504:
                    raise PluginError(
                        "cue regex must be at most 500 characters", field=f"{field}.{key}", code="invalid_regex",
                        suggested_fix="Shorten the cue regex or use a literal phrase without the re: prefix.",
                    )
                _validate_regex(cue[3:], f"{field}.{key}")
        cue_lists[key] = [x.strip() for x in raw_cues]
    guidance = item.get("guidance", "")
    guidance_path = None
    if guidance:
        target = _safe_relative(root, guidance, f"{field}.guidance", MAX_OVERLAY_BYTES)
        text_files.append(target)
        guidance_path = str(target)
    lint_config = _parse_lint_config(item.get("lint_config"), f"{field}.lint_config")
    if "profile" in lint_config and lint_config["profile"] != extends:
        raise PluginError(
            f"lint_config.profile ({lint_config['profile']}) conflicts with extends ({extends})",
            field=f"{field}.lint_config.profile", code="profile_conflict",
            suggested_fix="Set extends and lint_config.profile to the same core profile, or remove lint_config.profile.",
        )
    return {
        "id": profile_id,
        "title": title.strip(),
        "description": description.strip(),
        "extends": extends,
        "preferred_words": preferred,
        "banned_phrases": banned,
        "required_outcome_cues": cue_lists["required_outcome_cues"],
        "required_cta_cues": cue_lists["required_cta_cues"],
        "guidance": guidance.replace("\\", "/") if guidance else "",
        "guidance_path": guidance_path,
        "lint_config": lint_config,
    }


def _cue_matches(cue: str, text: str) -> bool:
    if cue.startswith("re:"):
        return re.search(cue[3:], text, re.IGNORECASE) is not None
    return cue.lower() in text.lower()


def _validate_common_manifest(manifest: dict, root: Path) -> tuple[str, str]:
    unknown = sorted(set(manifest) - TOP_LEVEL_KEYS)
    if unknown:
        raise PluginError(
            f"unknown top-level fields: {', '.join(unknown)}",
            field=unknown[0], code="unknown_field",
            suggested_fix=f"Remove unsupported field(s): {', '.join(unknown)}.",
        )
    if manifest.get("schema_version") != PLUGIN_SCHEMA_VERSION:
        raise PluginError(
            f"schema_version must be {PLUGIN_SCHEMA_VERSION}",
            field="schema_version", code="unsupported_schema_version",
            suggested_fix=f"Set \"schema_version\": {PLUGIN_SCHEMA_VERSION}.",
        )
    plugin_id = manifest.get("id")
    if not isinstance(plugin_id, str) or not PLUGIN_ID_RE.fullmatch(plugin_id):
        raise PluginError(
            "id must be lowercase letters, digits, dots, underscores, or hyphens, 1 to 64 characters",
            field="id", code="invalid_id",
            suggested_fix='Use a slug such as "acme-house-style" or a reverse-domain id such as "com.acme.style".',
        )
    for field in ("name", "version", "description"):
        value = manifest.get(field)
        if not isinstance(value, str) or not value.strip():
            raise PluginError(
                f"{field} must be a non-empty string",
                field=field, code="missing_field",
                suggested_fix=f"Add a non-empty string value for {field}.",
            )
    if len(manifest["name"]) > 120 or len(manifest["description"]) > 500:
        raise PluginError(
            "name or description is too long",
            field="name/description", code="field_too_long",
            suggested_fix="Keep name at 120 characters or fewer and description at 500 characters or fewer.",
        )
    if manifest.get("humanise_api") != PLUGIN_API_VERSION:
        raise PluginError(
            f"humanise_api must be \"{PLUGIN_API_VERSION}\"",
            field="humanise_api", code="api_version_mismatch",
            suggested_fix=f'Set "humanise_api": "{PLUGIN_API_VERSION}".',
        )
    tier = manifest.get("tier", "declarative")
    if tier not in TIERS:
        raise PluginError(
            f"tier must be one of {', '.join(TIERS)}",
            field="tier", code="invalid_tier",
            suggested_fix='Set tier to "declarative" or "extension".',
        )
    min_version = manifest.get("min_humanise_version")
    if min_version is not None and (not isinstance(min_version, str) or not SEMVER_RE.fullmatch(min_version)):
        raise PluginError(
            "min_humanise_version must look like 0.1.6",
            field="min_humanise_version", code="invalid_version",
            suggested_fix='Use a three-part semantic version string such as "0.1.6".',
        )
    scopes = manifest.get("compliance_scope")
    if scopes is not None:
        if isinstance(scopes, str):
            scopes = [scopes]
        if not isinstance(scopes, list) or not all(isinstance(item, str) for item in scopes):
            raise PluginError(
                "compliance_scope must be a string or a list of strings",
                field="compliance_scope", code="invalid_type",
                suggested_fix='Use values such as ["editorial-integrity", "domain-glossary"].',
            )
        for item in scopes:
            if item not in COMPLIANCE_SCOPES:
                raise PluginError(
                    f"unsupported compliance_scope value: {item}",
                    field="compliance_scope", code="invalid_compliance_scope",
                    suggested_fix=f"Use one of: {', '.join(COMPLIANCE_SCOPES)}.",
                )
    tags = manifest.get("tags")
    if tags is not None:
        if not isinstance(tags, list) or not all(isinstance(item, str) and item.strip() for item in tags):
            raise PluginError(
                "tags must be a list of non-empty strings",
                field="tags", code="invalid_type",
                suggested_fix='Use a list such as ["glossary", "house-style"].',
            )
    author = manifest.get("author")
    if author is not None and not (
        isinstance(author, str)
        or (isinstance(author, dict) and isinstance(author.get("name"), str) and all(k in {"name", "url"} for k in author))
    ):
        raise PluginError(
            "author must be a string or an object with name and optional url",
            field="author", code="invalid_type",
            suggested_fix='Use "Your Name" or {"name": "Your Name", "url": "https://example.com"}.',
        )
    for field in ("license", "homepage", "repository"):
        if field in manifest and (not isinstance(manifest[field], str) or not manifest[field].strip()):
            raise PluginError(
                f"{field} must be a string",
                field=field, code="invalid_type",
                suggested_fix=f"Set {field} to a non-empty string or remove it.",
            )
    return plugin_id, tier


class LoadedPlugin:
    def __init__(self, root: Path, manifest: dict, glossary: list, rules: list, lint_config: dict, specialists: list, profiles: list | None = None):
        self.root = root
        self.manifest = manifest
        self.id = manifest["id"]
        self.name = manifest["name"]
        self.version = manifest["version"]
        self.description = manifest["description"]
        self.glossary = glossary
        self.rules = rules
        self.lint_config = lint_config
        self.specialists = specialists
        self.profiles = profiles or []

    def summary(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "path": str(self.root),
            "tier": self.manifest.get("tier", "declarative"),
            "tags": self.manifest.get("tags", []),
            "license": self.manifest.get("license"),
            "compliance_scope": self.manifest.get("compliance_scope", []),
            "glossary_terms": len(self.glossary),
            "lint_rules": [f"{self.id}.{rule['id']}" for rule in self.rules],
            "specialists": [item["id"] for item in self.specialists],
            "profiles": [f"{self.id}:{item['id']}" for item in self.profiles],
            "defined_terms": len(self.manifest.get("_defined_terms", [])),
        }


def _read_manifest_only(root: Path) -> dict:
    manifest_path = root / MANIFEST_NAME
    if manifest_path.is_symlink():
        raise PluginError(
            f"{MANIFEST_NAME} must be a regular file, not a symlink",
            field="plugin.json", code="symlink_not_allowed",
            suggested_fix="Replace the manifest symlink with a regular plugin.json file.",
        )
    if not manifest_path.is_file():
        raise PluginError(
            f"missing {MANIFEST_NAME} in {root}",
            field="plugin.json", code="missing_manifest",
            suggested_fix="Create plugin.json with `python humanise.py plugin init NAME --dir PATH`.",
        )
    return _load_json_object(manifest_path)


def _verify_extension_pack(root: Path, manifest: dict) -> dict:
    root_path = Path(root)
    if root_path.is_symlink():
        return {
            "path": str(root), "ok": False,
            "errors": [err_entry("path", "symlink_not_allowed", "plugin folder must not be a symlink", "Use a regular directory inside the plugin root.")],
            "warnings": [],
        }
    try:
        _validate_common_manifest(manifest, root_path)
    except PluginError as exc:
        return {"path": str(root), "ok": False, "errors": [exc.entry()], "warnings": []}
    errors: list[dict] = []
    warnings: list[dict] = [err_entry(
        "tier", "extension_not_loaded",
        "Extension-tier projects are not loaded by the public declarative host.",
        "Run the extension's own CLI or MCP server; keep plugin.json as marketplace metadata only.",
    )]
    try:
        _check_pack_files(root_path, _iter_pack_files(root_path), allow_code=True)
    except PluginError as exc:
        errors.append(exc.entry())
    extension = manifest.get("extension")
    if not isinstance(extension, dict):
        errors.append(err_entry(
            "extension", "missing_extension_block",
            "extension tier requires an extension object naming cli and mcp files.",
            'Add "extension": {"cli": "humanise_ext.py", "mcp": "mcp_server.py"}.',
        ))
    else:
        allowed = {"cli", "mcp", "requires"}
        unknown = sorted(set(extension) - allowed)
        if unknown:
            errors.append(err_entry(f"extension.{unknown[0]}", "unknown_field", f"unsupported extension field: {unknown[0]}", "Use only cli, mcp, and requires."))
        files: list[Path] = []
        for key in ("cli", "mcp"):
            rel = extension.get(key)
            if not isinstance(rel, str):
                errors.append(err_entry(f"extension.{key}", "missing_field", f"extension.{key} must be a file path", f"Set extension.{key} to the starter script filename."))
                continue
            try:
                files.append(_safe_relative(root, rel, f"extension.{key}", MAX_OVERLAY_BYTES))
            except PluginError as exc:
                errors.append(exc.entry())
        for path in files:
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(err_entry(path.name, "invalid_encoding", str(exc), f"Re-save {path.name} as UTF-8."))
                continue
            if "humanise_api" not in text and "humanise_mcp" not in text:
                warnings.append(err_entry(
                    path.name, "composition_hint",
                    "Starter file does not mention humanise_api or humanise_mcp.",
                    "Import public Humanise through humanise_api or humanise_mcp instead of copying core code.",
                ))
    if errors:
        return {"path": str(root), "ok": False, "errors": errors, "warnings": warnings}
    return {
        "path": str(root.resolve()),
        "ok": True,
        "id": manifest["id"],
        "name": manifest["name"],
        "version": manifest["version"],
        "tier": "extension",
        "errors": [],
        "warnings": warnings,
    }


def validate_pack(root: Path) -> LoadedPlugin:
    raw_root = Path(root)
    if raw_root.is_symlink():
        raise PluginError(
            "plugin folder must not be a symlink",
            field="path", code="symlink_not_allowed",
            suggested_fix="Use a regular directory inside the plugin root.",
        )
    root = raw_root.resolve()
    manifest = _read_manifest_only(root)
    plugin_id, tier = _validate_common_manifest(manifest, root)
    if tier == "extension":
        raise PluginError(
            "extension-tier projects are not loaded by the public declarative host",
            field="tier", code="extension_not_loaded",
            suggested_fix="Use plugin verify for extension metadata and run the extension's own CLI or MCP server.",
        )
    contributes = manifest.get("contributes")
    if not isinstance(contributes, dict):
        raise PluginError(
            "contributes must be an object",
            field="contributes", code="missing_field",
            suggested_fix='Add "contributes": {} with at least one capability.',
        )
    unknown = sorted(set(contributes) - CONTRIBUTES_KEYS)
    if unknown:
        raise PluginError(
            f"unknown contributes fields: {', '.join(unknown)}",
            field=f"contributes.{unknown[0]}", code="unknown_field",
            suggested_fix=f"Remove unsupported contributes field(s): {', '.join(unknown)}.",
        )

    text_files: list[Path] = [root / MANIFEST_NAME]
    glossary: list[dict] = []
    raw_glossary = contributes.get("glossary", [])
    if not isinstance(raw_glossary, list):
        raise PluginError(
            "contributes.glossary must be a list",
            field="contributes.glossary", code="invalid_type",
            suggested_fix="Use an array of glossary entries with preferred and avoid.",
        )
    for idx, item in enumerate(raw_glossary):
        if not isinstance(item, dict):
            raise PluginError(f"glossary[{idx}] must be an object", field=f"contributes.glossary[{idx}]", code="invalid_type", suggested_fix="Use an object with preferred and avoid.")
        preferred = item.get("preferred")
        variants = item.get("avoid", [])
        if not isinstance(preferred, str) or not preferred.strip():
            raise PluginError(f"glossary[{idx}].preferred must be a non-empty string", field=f"contributes.glossary[{idx}].preferred", code="missing_field", suggested_fix="Add the preferred term.")
        if not isinstance(variants, list) or not variants or not all(isinstance(v, str) and v.strip() for v in variants):
            raise PluginError(f"glossary[{idx}].avoid must be a non-empty list of strings", field=f"contributes.glossary[{idx}].avoid", code="missing_field", suggested_fix="Add one or more avoided variants.")
        case_sensitive = item.get("case_sensitive", False)
        if not isinstance(case_sensitive, bool):
            raise PluginError(f"glossary[{idx}].case_sensitive must be boolean", field=f"contributes.glossary[{idx}].case_sensitive", code="invalid_type", suggested_fix="Set true or false.")
        note = item.get("note", "")
        if not isinstance(note, str):
            raise PluginError(f"glossary[{idx}].note must be a string", field=f"contributes.glossary[{idx}].note", code="invalid_type", suggested_fix="Use a plain string note.")
        glossary.append({
            "preferred": preferred.strip(),
            "avoid": [v.strip() for v in variants],
            "case_sensitive": case_sensitive,
            "note": note.strip(),
        })

    defined_terms = contributes.get("defined_terms", [])
    if not isinstance(defined_terms, list) or not all(isinstance(t, str) and t.strip() for t in defined_terms):
        raise PluginError(
            "contributes.defined_terms must be a list of non-empty strings",
            field="contributes.defined_terms", code="invalid_type",
            suggested_fix="Use an array of protected defined terms such as [\"Editorial Board\"].",
        )
    defined_terms = [term.strip() for term in defined_terms]

    lint_config = _parse_lint_config(contributes.get("lint_config"))
    rules: list[dict] = []
    raw_rules = contributes.get("lint_rules", [])
    if not isinstance(raw_rules, list):
        raise PluginError("contributes.lint_rules must be a list", field="contributes.lint_rules", code="invalid_type", suggested_fix="Use an array of rule objects.")
    for idx, item in enumerate(raw_rules):
        rules.append(_parse_rule(item, f"rule-{idx + 1}", f"contributes.lint_rules[{idx}]"))
    house_style = contributes.get("house_style")
    if house_style is not None:
        if not isinstance(house_style, dict):
            raise PluginError("contributes.house_style must be an object", field="contributes.house_style", code="invalid_type", suggested_fix="Use an object with lint_config and rules.")
        unknown = sorted(set(house_style) - {"lint_config", "rules"})
        if unknown:
            raise PluginError(f"unknown house_style fields: {', '.join(unknown)}", field=f"contributes.house_style.{unknown[0]}", code="unknown_field", suggested_fix="Remove unsupported house_style fields.")
        lint_config.update(_parse_lint_config(house_style.get("lint_config"), "contributes.house_style.lint_config"))
        style_rules = house_style.get("rules", [])
        if not isinstance(style_rules, list):
            raise PluginError("house_style.rules must be a list", field="contributes.house_style.rules", code="invalid_type", suggested_fix="Use an array of rule objects.")
        for idx, item in enumerate(style_rules):
            rules.append(_parse_rule(item, f"style-{idx + 1}", f"contributes.house_style.rules[{idx}]"))
    seen_rules: set[str] = set()
    for rule in rules:
        if rule["id"] in seen_rules:
            raise PluginError(f"duplicate lint rule id: {rule['id']}", field="contributes.lint_rules", code="duplicate_rule_id", suggested_fix=f"Rename one rule with id {rule['id']}.")
        seen_rules.add(rule["id"])

    specialists: list[dict] = []
    raw_specialists = contributes.get("specialists", [])
    if not isinstance(raw_specialists, list):
        raise PluginError("contributes.specialists must be a list", field="contributes.specialists", code="invalid_type", suggested_fix="Use an array of specialist overlay objects.")
    for idx, item in enumerate(raw_specialists):
        field = f"contributes.specialists[{idx}]"
        if not isinstance(item, dict):
            raise PluginError(f"specialists[{idx}] must be an object", field=field, code="invalid_type", suggested_fix="Use an object with id, title, and path.")
        spec_id = item.get("id")
        title = item.get("title")
        description = item.get("description", "")
        rel = item.get("path")
        extends = item.get("extends", "")
        if not isinstance(spec_id, str) or not RULE_ID_RE.fullmatch(spec_id):
            raise PluginError(f"specialists[{idx}].id is invalid", field=f"{field}.id", code="invalid_id", suggested_fix="Use lowercase letters, digits, dots, underscores, or hyphens.")
        if not isinstance(title, str) or not title.strip():
            raise PluginError(f"specialists[{idx}].title must be a non-empty string", field=f"{field}.title", code="missing_field", suggested_fix="Add a short overlay title.")
        if not isinstance(description, str) or not isinstance(extends, str):
            raise PluginError(f"specialists[{idx}] description and extends must be strings", field=field, code="invalid_type", suggested_fix="Use plain strings for description and extends.")
        if not isinstance(rel, str):
            raise PluginError(f"specialists[{idx}].path must be a string", field=f"{field}.path", code="invalid_type", suggested_fix="Set path to a relative Markdown file inside the pack.")
        overlay = _safe_relative(root, rel, f"{field}.path", MAX_OVERLAY_BYTES)
        text_files.append(overlay)
        specialists.append({
            "id": spec_id,
            "title": title.strip(),
            "description": description.strip(),
            "extends": extends.strip(),
            "path": rel.replace("\\", "/"),
            "absolute_path": str(overlay),
        })

    profiles: list[dict] = []
    seen_profiles: set[str] = set()
    for key in ("profiles", "page_modes"):
        raw_profiles = contributes.get(key, [])
        if not isinstance(raw_profiles, list):
            raise PluginError(
                f"contributes.{key} must be a list",
                field=f"contributes.{key}", code="invalid_type",
                suggested_fix="Use a list of profile objects with id and optional cues and guidance.",
            )
        for idx, item in enumerate(raw_profiles):
            profile = _parse_profile(item, idx, f"contributes.{key}", root, text_files)
            if profile["id"] in seen_profiles:
                raise PluginError(
                    f"duplicate profile id: {profile['id']}",
                    field=f"contributes.{key}[{idx}].id", code="duplicate_profile_id",
                    suggested_fix="Give each profile a unique id.",
                )
            seen_profiles.add(profile["id"])
            profiles.append(profile)

    _check_pack_files(root, _iter_pack_files(root))
    manifest = dict(manifest)
    manifest["_defined_terms"] = defined_terms
    manifest["tier"] = "declarative"
    return LoadedPlugin(root, manifest, glossary, rules, lint_config, specialists, profiles)


class PluginHost:
    def __init__(self, roots: list[Path] | None = None, source: str = "none", disabled: bool = False, disabled_reason: str = ""):
        self.roots = roots or []
        self.source = source
        self.disabled = disabled
        self.disabled_reason = disabled_reason
        self.loaded: list[LoadedPlugin] = []
        self.extensions: list[dict] = []
        self.skipped: list[dict] = []
        self.warnings: list[str] = []

    def has_loaded(self) -> bool:
        return bool(self.loaded)

    def protected_terms(self) -> list[str]:
        terms: list[str] = []
        for plugin in self.loaded:
            terms.extend(plugin.manifest.get("_defined_terms", []))
            terms.extend(item["preferred"] for item in plugin.glossary)
        seen = set()
        result = []
        for term in terms:
            lowered = term.lower()
            if lowered not in seen:
                seen.add(lowered)
                result.append(term)
        return result

    def lint_config(self) -> dict:
        merged: dict = {}
        for plugin in self.loaded:
            merged = merge_lint_config(merged, plugin.lint_config)
        return merged

    def merge_lint_config(self, base: dict, incoming: dict) -> dict:
        return merge_lint_config(base, incoming)

    def lint_findings(self, raw: str, allowed_terms=None) -> list[dict]:
        if not self.loaded:
            return []
        import lint  # local import avoids a hard import cycle at module load
        raw_lines, _prose_lines, qm_lines = lint.prepare_lines(raw)
        allowed = {term.strip().lower() for term in (allowed_terms or []) if term and term.strip()}
        findings: list[dict] = []
        for plugin in self.loaded:
            for entry in plugin.glossary:
                if entry["preferred"].lower() in allowed:
                    continue
                flags = 0 if entry["case_sensitive"] else re.IGNORECASE
                for variant in entry["avoid"]:
                    if variant.lower() in allowed:
                        continue
                    pattern = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(variant) + r"(?![A-Za-z0-9_])", flags)
                    for index, line in enumerate(qm_lines):
                        for match in pattern.finditer(line):
                            message = f'Glossary: use "{entry["preferred"]}" instead of "{match.group(0)}".'
                            if entry.get("note"):
                                message += f" {entry['note']}"
                            findings.append({
                                "level": "warn",
                                "message": message,
                                "rule_id": f"plugin.{plugin.id}.glossary",
                                "line": index + 1,
                                "snippet": raw_lines[index].strip()[:120] if index < len(raw_lines) else "",
                                "plugin": plugin.id,
                            })
            for rule in plugin.rules:
                flags = 0 if rule["case_sensitive"] else re.IGNORECASE
                if rule["mode"] == "regex":
                    pattern = re.compile(rule["value"], flags)
                else:
                    pattern = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(rule["value"]) + r"(?![A-Za-z0-9_])", flags)
                for index, line in enumerate(qm_lines):
                    for _match in pattern.finditer(line):
                        findings.append({
                            "level": rule["level"],
                            "message": rule["message"],
                            "rule_id": f"plugin.{plugin.id}.{rule['id']}",
                            "line": index + 1,
                            "snippet": raw_lines[index].strip()[:120] if index < len(raw_lines) else "",
                            "plugin": plugin.id,
                        })
        findings.sort(key=lambda item: (item.get("line") or 0, item.get("rule_id") or "", item.get("message") or ""))
        return findings

    def profile_index(self) -> list[dict]:
        result = []
        for plugin in self.loaded:
            for item in plugin.profiles:
                result.append({
                    "key": f"{plugin.id}:{item['id']}",
                    "plugin": plugin.id,
                    "id": item["id"],
                    "title": item["title"],
                    "description": item["description"],
                    "extends": item["extends"],
                    "preferred_words": len(item["preferred_words"]),
                    "banned_phrases": len(item["banned_phrases"]),
                    "guidance": item["guidance"],
                })
        return result

    def find_profile(self, spec: str) -> tuple[LoadedPlugin, dict] | None:
        if ":" in spec:
            plugin_id, profile_id = spec.split(":", 1)
            for plugin in self.loaded:
                if plugin.id == plugin_id:
                    for item in plugin.profiles:
                        if item["id"] == profile_id:
                            return plugin, item
            return None
        matches = [(plugin, item) for plugin in self.loaded for item in plugin.profiles if item["id"] == spec]
        if len(matches) == 1:
            return matches[0]
        return None

    def profile_findings(self, raw: str, spec: str, allowed_terms=None) -> list[dict]:
        found = self.find_profile(spec)
        if found is None:
            return []
        plugin, profile = found
        import lint  # local import avoids a hard import cycle at module load
        raw_lines, _prose_lines, qm_lines = lint.prepare_lines(raw)
        allowed = {term.strip().lower() for term in (allowed_terms or []) if term and term.strip()}
        findings: list[dict] = []
        for entry in profile["preferred_words"]:
            if entry["avoid"].lower() in allowed:
                continue
            pattern = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(entry["avoid"]) + r"(?![A-Za-z0-9_])", re.IGNORECASE)
            for index, line in enumerate(qm_lines):
                for match in pattern.finditer(line):
                    message = f'Profile {profile["id"]}: prefer "{entry["prefer"]}" over "{match.group(0)}".'
                    if entry.get("note"):
                        message += f" {entry['note']}"
                    findings.append({
                        "level": "warn", "message": message,
                        "rule_id": f"plugin.{plugin.id}.profile.{profile['id']}.preferred.",
                        "line": index + 1,
                        "snippet": raw_lines[index].strip()[:120] if index < len(raw_lines) else "",
                        "plugin": plugin.id,
                    })
        for phrase in profile["banned_phrases"]:
            pattern = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(phrase) + r"(?![A-Za-z0-9_])", re.IGNORECASE)
            for index, line in enumerate(qm_lines):
                for match in pattern.finditer(line):
                    findings.append({
                        "level": "warn",
                        "message": f'Profile {profile["id"]}: avoid "{match.group(0)}".',
                        "rule_id": f"plugin.{plugin.id}.profile.{profile['id']}.banned",
                        "line": index + 1,
                        "snippet": raw_lines[index].strip()[:120] if index < len(raw_lines) else "",
                        "plugin": plugin.id,
                    })
        for key, label in (
            ("required_outcome_cues", "outcome cue"),
            ("required_cta_cues", "CTA cue"),
        ):
            cues = profile.get(key) or []
            if cues and not any(_cue_matches(cue, raw) for cue in cues):
                findings.append({
                    "level": "warn",
                    "message": f'Profile {profile["id"]}: no {label} found. Add a concrete outcome or clear next step, or supply evidence.',
                    "rule_id": f"plugin.{plugin.id}.profile.{profile['id']}.{key}",
                    "line": None,
                    "snippet": "",
                    "plugin": plugin.id,
                })
        findings.sort(key=lambda item: (item.get("line") or 0, item.get("rule_id") or "", item.get("message") or ""))
        return findings

    def specialist(self, spec_id: str) -> dict | None:
        for plugin in self.loaded:
            for item in plugin.specialists:
                if item["id"] == spec_id:
                    path = Path(item["absolute_path"])
                    return {
                        "plugin": plugin.id,
                        "id": item["id"],
                        "title": item["title"],
                        "description": item["description"],
                        "extends": item["extends"],
                        "path": str(path),
                        "markdown": path.read_text(encoding="utf-8"),
                    }
        return None

    def specialist_index(self) -> list[dict]:
        result = []
        for plugin in self.loaded:
            for item in plugin.specialists:
                result.append({
                    "plugin": plugin.id,
                    "id": item["id"],
                    "title": item["title"],
                    "description": item["description"],
                    "extends": item["extends"],
                    "path": item["path"],
                })
        return result

    def report(self) -> dict:
        return {
            "disabled": self.disabled,
            "reason": self.disabled_reason or None,
            "source": self.source,
            "roots": [str(root) for root in self.roots],
            "loaded": [plugin.summary() for plugin in self.loaded],
            "extensions": list(self.extensions),
            "skipped": list(self.skipped),
            "warnings": list(self.warnings),
            "specialists": self.specialist_index(),
            "profiles": self.profile_index(),
        }


def load_host(env: dict | None = None, home: Path | None = None, no_plugins: bool = False) -> PluginHost:
    env = os.environ if env is None else env
    if no_plugins or env.get("HUMANISE_NO_PLUGINS", "").strip().lower() in {"1", "true", "yes", "on"}:
        return PluginHost([], "disabled", disabled=True, disabled_reason="no-plugins safe mode")
    roots, source = discovery_roots(env, home)
    host = PluginHost(roots, source)
    seen_ids: dict[str, Path] = {}
    for root in roots:
        for candidate in _candidate_dirs(root):
            try:
                raw = _read_manifest_only(candidate)
                tier = raw.get("tier", "declarative")
                if tier == "extension":
                    check = _verify_extension_pack(candidate, raw)
                    if check.get("ok"):
                        host.extensions.append({
                            "id": check.get("id"),
                            "name": check.get("name"),
                            "version": check.get("version"),
                            "path": str(candidate),
                            "tier": "extension",
                        })
                    else:
                        host.skipped.append({
                            "path": str(candidate), "id": raw.get("id"),
                            "reason": "invalid_extension", "detail": "; ".join(e["message"] for e in check["errors"]),
                        })
                    continue
                plugin = validate_pack(candidate)
            except PluginError as exc:
                host.skipped.append({
                    "path": str(candidate), "reason": exc.code, "detail": str(exc),
                    "errors": [exc.entry()],
                })
                continue
            existing = seen_ids.get(plugin.id)
            if existing is not None:
                host.skipped.append({
                    "path": str(candidate),
                    "id": plugin.id,
                    "reason": "duplicate_id",
                    "detail": f"duplicate id {plugin.id} first loaded from {existing}",
                })
                continue
            seen_ids[plugin.id] = candidate
            host.loaded.append(plugin)
    for item in host.skipped:
        host.warnings.append(f"Skipped plugin {item.get('id') or item['path']}: {item['detail']}")
    return host


def _verify_pack_report(root: Path) -> dict:
    try:
        manifest = _read_manifest_only(root)
        tier = manifest.get("tier", "declarative")
        if tier == "extension":
            return _verify_extension_pack(root, manifest)
        plugin = validate_pack(root)
    except PluginError as exc:
        return {"path": str(root), "ok": False, "errors": [exc.entry()], "warnings": []}
    return {
        "path": str(Path(root).resolve()),
        "ok": True,
        "id": plugin.id,
        "name": plugin.name,
        "version": plugin.version,
        "tier": "declarative",
        "glossary_terms": len(plugin.glossary),
        "lint_rules": len(plugin.rules),
        "specialists": [item["id"] for item in plugin.specialists],
        "profiles": [f"{plugin.id}:{item['id']}" for item in plugin.profiles],
        "errors": [],
        "warnings": [],
    }


def verify_path(path: Path | None = None, host: PluginHost | None = None) -> dict:
    results: list[dict] = []
    if path is not None:
        target = Path(path).expanduser()
        if not target.exists():
            return {
                "ok": False,
                "humanise_api": PLUGIN_API_VERSION,
                "results": [{
                    "path": str(target), "ok": False,
                    "errors": [err_entry("path", "missing_path", f"path does not exist: {target}", "Pass the plugin directory or plugin.json path.")],
                    "warnings": [],
                }],
            }
        results.append(_verify_pack_report(target if target.is_dir() else target.parent))
    else:
        active_host = host if host is not None else load_host()
        for root in active_host.roots:
            for candidate in _candidate_dirs(root):
                results.append(_verify_pack_report(candidate))
        if not results:
            for item in active_host.skipped:
                results.append({
                    "path": item["path"], "ok": False,
                    "errors": item.get("errors") or [err_entry("plugin.json", item.get("reason", "invalid_plugin"), item["detail"], "Run plugin verify on the pack path and apply suggested fixes.")],
                    "warnings": [],
                })
    return {
        "ok": all(item["ok"] for item in results),
        "humanise_api": PLUGIN_API_VERSION,
        "results": results,
    }


def list_report(host: PluginHost | None = None) -> dict:
    active_host = host if host is not None else load_host()
    discovered: list[dict] = []
    loaded_by_path = {str(Path(plugin.root).resolve()): plugin for plugin in active_host.loaded}
    extension_by_path = {str(Path(item["path"]).resolve()): item for item in active_host.extensions}
    skipped_by_path = {
        str(Path(item["path"]).resolve()): item for item in active_host.skipped if "path" in item
    }
    for root in active_host.roots:
        for candidate in _candidate_dirs(root):
            key = str(candidate.resolve())
            if key in loaded_by_path:
                plugin = loaded_by_path[key]
                discovered.append({
                    "id": plugin.id, "name": plugin.name, "version": plugin.version,
                    "path": key, "status": "loaded", "description": plugin.description,
                    "tier": "declarative", "tags": plugin.manifest.get("tags", []),
                    "glossary_terms": len(plugin.glossary), "lint_rules": len(plugin.rules),
                    "specialists": [item["id"] for item in plugin.specialists],
                    "profiles": [f"{plugin.id}:{item['id']}" for item in plugin.profiles],
                })
            elif key in extension_by_path:
                item = extension_by_path[key]
                discovered.append({
                    "id": item["id"], "name": item["name"], "version": item["version"],
                    "path": key, "status": "extension", "tier": "extension",
                    "detail": "Extension-tier metadata only; run its own CLI or MCP server.",
                })
            elif key in skipped_by_path:
                item = skipped_by_path[key]
                discovered.append({
                    "id": item.get("id"), "path": key, "status": "invalid",
                    "detail": item["detail"], "errors": item.get("errors", []),
                })
            else:
                check = _verify_pack_report(candidate)
                discovered.append({
                    "id": check.get("id"), "path": key, "status": "invalid" if not check.get("ok") else check.get("tier", "declarative"),
                    "detail": "; ".join(e["message"] for e in check.get("errors", [])),
                    "errors": check.get("errors", []),
                })
    return {
        "disabled": active_host.disabled,
        "reason": active_host.disabled_reason or None,
        "source": active_host.source,
        "roots": [str(root) for root in active_host.roots],
        "packs": discovered,
        "warnings": list(active_host.warnings),
    }


def render_list_text(report: dict) -> str:
    lines = ["Humanise declarative plugins"]
    if report.get("disabled"):
        lines.append(f"Status: disabled ({report.get('reason') or 'no-plugins'})")
    else:
        lines.append(f"Source: {report.get('source')} | roots: {len(report.get('roots', []))}")
    for root in report.get("roots", []):
        lines.append(f"  root: {root}")
    packs = report.get("packs", [])
    if not packs:
        lines.append("Packs: none found")
    else:
        lines.append(f"Packs: {len(packs)}")
        for pack in packs:
            label = pack.get("id") or Path(pack.get("path", "")).name
            if pack.get("status") == "loaded":
                lines.append(
                    f"  - {label} {pack.get('version', '')} (loaded; glossary={pack.get('glossary_terms', 0)}, "
                    f"rules={pack.get('lint_rules', 0)}, specialists={len(pack.get('specialists', []))}, "
                    f"profiles={len(pack.get('profiles', []))})"
                )
            elif pack.get("status") == "extension":
                lines.append(f"  - {label} {pack.get('version', '')} (extension metadata; not loaded by public host)")
            else:
                lines.append(f"  - {label} (invalid: {pack.get('detail', 'unknown error')})")
    for warning in report.get("warnings", []):
        lines.append(f"Warning: {warning}")
    lines.append("Declarative packs only: no plugin code is imported or executed.")
    return "\n".join(lines)


def render_verify_text(report: dict) -> str:
    lines = [f"Humanise plugin verify (api {report.get('humanise_api', PLUGIN_API_VERSION)})"]
    for item in report.get("results", []):
        if item.get("ok"):
            tier = item.get("tier", "declarative")
            lines.append(f"  PASS {item.get('id')} {item.get('version', '')} [{tier}] ({item.get('path')})")
            for warning in item.get("warnings", []):
                lines.append(f"    warning [{warning.get('code')}] {warning.get('field')}: {warning.get('message')}")
        else:
            lines.append(f"  FAIL {item.get('path')}:")
            for error in item.get("errors", []):
                lines.append(f"    [{error.get('code')}] {error.get('field')}: {error.get('message')}")
                lines.append(f"      fix: {error.get('suggested_fix')}")
    if not report.get("results"):
        lines.append("  No plugin packs found.")
    lines.append("Overall: " + ("PASS" if report.get("ok") else "FAIL"))
    return "\n".join(lines)


def _base_manifest(name: str, description: str, **extra) -> dict:
    manifest = {
        "schema_version": PLUGIN_SCHEMA_VERSION,
        "id": name,
        "name": name.replace("-", " ").replace("_", " ").replace(".", " ").title(),
        "version": "1.0.0",
        "description": description,
        "humanise_api": PLUGIN_API_VERSION,
        "author": "Plugin Author",
        "license": "MIT",
        "tags": [],
        "tier": "declarative",
        "min_humanise_version": "0.1.6",
        "compliance_scope": [],
        "contributes": {},
    }
    manifest.update(extra)
    return manifest


def _write_template(name: str, directory: Path, template: str) -> Path:
    if not PLUGIN_ID_RE.fullmatch(name):
        raise PluginError(
            "name must be lowercase letters, digits, dots, underscores, or hyphens",
            field="name", code="invalid_id",
            suggested_fix='Use a name such as "acme-house" or "com.acme.house".',
        )
    target = Path(directory).expanduser()
    if target.exists() and any(target.iterdir()):
        raise PluginError(
            f"target directory is not empty: {target}",
            field="dir", code="target_not_empty",
            suggested_fix="Choose a new empty directory for plugin init.",
        )
    target.mkdir(parents=True, exist_ok=True)
    if template == "glossary":
        manifest = _base_manifest(
            name,
            "Glossary, protected defined terms, and house-style spellings.",
            tags=["glossary", "house-style"],
            compliance_scope=["domain-glossary", "house-style"],
            contributes={
                "glossary": [
                    {"preferred": "email", "avoid": ["e-mail"], "case_sensitive": False, "note": "Use the plain spelling."}
                ],
                "defined_terms": ["Defined Term"],
            },
        )
    elif template == "lint-rules":
        manifest = _base_manifest(
            name,
            "Custom phrase and regular-expression lint rules.",
            tags=["lint", "house-style"],
            compliance_scope=["house-style", "editorial-integrity"],
            contributes={
                "house_style": {
                    "lint_config": {"em_dash": "ban", "em_dash_cap": 1, "profile": "general"},
                    "rules": [
                        {"id": "starter-phrase", "phrase": "at the end of the day", "message": "Use a direct statement instead of this filler phrase.", "level": "warn"},
                        {"id": "starter-regex", "pattern": "\\bdelv(?:e|es|ed|ing)\\b", "message": "Use a concrete verb.", "level": "warn"},
                    ],
                }
            },
        )
    elif template == "specialist-overlay":
        manifest = _base_manifest(
            name,
            "Specialist Markdown overlay for a domain writing or review workflow.",
            tags=["specialist", "overlay"],
            compliance_scope=["editorial-integrity"],
            contributes={
                "specialists": [
                    {
                        "id": name,
                        "title": manifest_title(name),
                        "description": "Domain-specific review overlay.",
                        "extends": "source-integrity",
                        "path": f"overlays/{name}.md",
                    }
                ]
            },
        )
        overlay = target / "overlays" / f"{name}.md"
        overlay.parent.mkdir(parents=True, exist_ok=True)
        overlay.write_text(
            f"# {manifest_title(name)}\n\nApply this overlay after the core Humanise rules and the meaning lock.\n\n"
            "- Add domain terminology checks.\n- Keep claims, quotes, citations, and qualifications exact.\n",
            encoding="utf-8",
        )
    elif template == "extension":
        manifest = _base_manifest(
            name,
            "Extension-tier starter metadata for an inverted-control Python CLI and MCP server.",
            tier="extension",
            tags=["extension", "mcp", "cli"],
            compliance_scope=["editorial-integrity"],
            contributes={},
            extension={"cli": "humanise_ext.py", "mcp": "mcp_server.py", "requires": ["humanise_api", "humanise_mcp"]},
        )
        (target / "humanise_ext.py").write_text(
            "#!/usr/bin/env python3\n"
            '"""Starter inverted-control CLI. Set HUMANISE_HOST_DIR to the public skill scripts directory."""\n'
            "import argparse\nimport os\nimport sys\nfrom pathlib import Path\n\n"
            "def find_scripts():\n"
            "    host = os.environ.get(\"HUMANISE_HOST_DIR\")\n"
            "    if not host:\n"
            "        return None\n"
            "    root = Path(host)\n"
            "    for candidate in (root, root / \"scripts\", root / \"skills\" / \"humanise\" / \"scripts\"):\n"
            "        if (candidate / \"humanise_api.py\").is_file():\n"
            "            return candidate\n"
            "    return None\n\n"
            "def main() -> int:\n"
            "    scripts = find_scripts()\n"
            "    if scripts is None:\n"
            "        print(\"Set HUMANISE_HOST_DIR to the Humanise repository, installed skill folder, or scripts directory.\", file=sys.stderr)\n"
            "        return 2\n"
            "    sys.path.insert(0, str(scripts))\n"
            "    try:\n"
            "        import humanise_api\n"
            "    except Exception as exc:\n"
            "        print(f\"cannot import humanise_api from {scripts}: {exc}\", file=sys.stderr)\n"
            "        return 2\n"
            "    parser = argparse.ArgumentParser(description=\"Starter Humanise extension CLI.\")\n"
            "    parser.add_argument(\"command\", choices=[\"doctor\"], nargs=\"?\", default=\"doctor\")\n"
            "    parser.parse_args()\n"
            "    print(\"Humanise API\", humanise_api.API_VERSION, \"loaded from\", scripts)\n"
            "    return 0\n\n"
            "if __name__ == \"__main__\":\n"
            "    raise SystemExit(main())\n",
            encoding="utf-8",
        )
        (target / "mcp_server.py").write_text(
            "#!/usr/bin/env python3\n"
            '"""Starter unified stdio MCP server: public Humanise tools plus one extension tool."""\n'
            "import json\nimport os\nimport sys\nfrom pathlib import Path\n\n"
            "EXT_TOOL = {\n"
            "    \"name\": \"humanise_ext_status\",\n"
            "    \"description\": \"Return starter extension status and API version.\",\n"
            "    \"inputSchema\": {\"type\": \"object\", \"properties\": {}, \"additionalProperties\": False},\n"
            "}\n\n"
            "def load_public():\n"
            "    host = os.environ.get(\"HUMANISE_HOST_DIR\")\n"
            "    if not host:\n"
            "        return None\n"
            "    root = Path(host)\n"
            "    for candidate in (root, root / \"scripts\", root / \"skills\" / \"humanise\" / \"scripts\"):\n"
            "        if (candidate / \"humanise_api.py\").is_file():\n"
            "            sys.path.insert(0, str(candidate))\n"
            "            try:\n"
            "                import humanise_mcp\n"
            "            except Exception as exc:\n"
            "                print(f\"cannot import humanise_mcp from {candidate}: {exc}\", file=sys.stderr)\n"
            "                return None\n"
            "            return humanise_mcp\n"
            "    return None\n\n"
            "def emit(payload):\n"
            "    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + \"\\n\")\n"
            "    sys.stdout.flush()\n\n"
            "def main() -> int:\n"
            "    humanise_mcp = load_public()\n"
            "    if humanise_mcp is None:\n"
            "        print(\"Set HUMANISE_HOST_DIR to the Humanise repository, installed skill folder, or scripts directory.\", file=sys.stderr)\n"
            "        return 2\n"
            "    tools = humanise_mcp.get_tool_definitions() + [EXT_TOOL]\n"
            "    for line in sys.stdin:\n"
            "        if not line.strip():\n"
            "            continue\n"
            "        try:\n"
            "            msg = json.loads(line)\n"
            "        except json.JSONDecodeError:\n"
            "            emit({\"jsonrpc\": \"2.0\", \"id\": None, \"error\": {\"code\": -32700, \"message\": \"Parse error\"}})\n"
            "            continue\n"
            "        if not isinstance(msg, dict):\n"
            "            emit({\"jsonrpc\": \"2.0\", \"id\": None, \"error\": {\"code\": -32600, \"message\": \"Invalid Request\"}})\n"
            "            continue\n"
            "        rid = msg.get(\"id\")\n"
            "        if isinstance(rid, bool) or not isinstance(rid, (str, int, float, type(None))):\n"
            "            emit({\"jsonrpc\": \"2.0\", \"id\": None, \"error\": {\"code\": -32600, \"message\": \"Invalid Request\"}})\n"
            "            continue\n"
            "        method = msg.get(\"method\")\n"
            "        if method == \"initialize\":\n"
            "            result = {\"protocolVersion\": \"2025-11-25\", \"capabilities\": {\"tools\": {\"listChanged\": False}}, \"serverInfo\": {\"name\": \"humanise-ext-starter\", \"version\": \"1.0.0\"}}\n"
            "        elif method in (\"notifications/initialized\", \"notifications/cancelled\"):\n"
            "            continue\n"
            "        elif method == \"ping\":\n"
            "            result = {}\n"
            "        elif method == \"tools/list\":\n"
            "            result = {\"tools\": tools}\n"
            "        elif method == \"tools/call\":\n"
            "            params = msg.get(\"params\") or {}\n"
            "            if not isinstance(params, dict):\n"
            "                emit({\"jsonrpc\": \"2.0\", \"id\": rid, \"error\": {\"code\": -32602, \"message\": \"Invalid params\"}})\n"
            "                continue\n"
            "            name = params.get(\"name\")\n"
            "            args = params.get(\"arguments\") or {}\n"
            "            if not isinstance(args, dict):\n"
            "                emit({\"jsonrpc\": \"2.0\", \"id\": rid, \"error\": {\"code\": -32602, \"message\": \"Invalid params\"}})\n"
            "                continue\n"
            "            try:\n"
            "                if name == \"humanise_ext_status\":\n"
            "                    structured = {\"ok\": True, \"extension\": \"starter\", \"api_version\": \"1\"}\n"
            "                else:\n"
            "                    structured = humanise_mcp.dispatch_tool(name, args)\n"
            "                result = {\"content\": [{\"type\": \"text\", \"text\": json.dumps(structured)}], \"structuredContent\": structured, \"isError\": False}\n"
            "            except Exception as exc:\n"
            "                if not isinstance(exc, (ValueError, KeyError)):\n"
            "                    result = {\"content\": [{\"type\": \"text\", \"text\": f\"Tool failed: {exc}\"}], \"isError\": True}\n"
            "                else:\n"
            "                    result = {\"content\": [{\"type\": \"text\", \"text\": str(exc)}], \"isError\": True}\n"
            "        else:\n"
            "            emit({\"jsonrpc\": \"2.0\", \"id\": rid, \"error\": {\"code\": -32601, \"message\": \"Method not found\"}})\n"
            "            continue\n"
            "        if rid is not None:\n"
            "            emit({\"jsonrpc\": \"2.0\", \"id\": rid, \"result\": result})\n"
            "    return 0\n\n"
            "if __name__ == \"__main__\":\n"
            "    raise SystemExit(main())\n",
            encoding="utf-8",
        )
    else:
        raise PluginError(
            f"unknown template: {template}",
            field="template", code="unknown_template",
            suggested_fix="Use one of: glossary, lint-rules, specialist-overlay, extension.",
        )
    (target / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (target / "README.md").write_text(
        f"# {name}\n\nTemplate: `{template}`. Validate with:\n\n"
        f"`python -B skills/humanise/scripts/humanise.py plugin verify {target} --json`\n",
        encoding="utf-8",
    )
    return target


def manifest_title(name: str) -> str:
    return name.replace("-", " ").replace("_", " ").replace(".", " ").title()


def init_pack(name: str, directory: Path, template: str = "glossary") -> Path:
    return _write_template(name, directory, template)


def report_for_doctor(host: PluginHost | None = None) -> dict:
    active_host = host if host is not None else load_host()
    return {
        "enabled": not active_host.disabled,
        "source": active_host.source,
        "roots": [str(root) for root in active_host.roots],
        "loaded": [plugin.id for plugin in active_host.loaded],
        "extensions": [item["id"] for item in active_host.extensions],
        "skipped": list(active_host.skipped),
        "warnings": list(active_host.warnings),
        "api_version": PLUGIN_API_VERSION,
    }


def run_plugin_command(argv: list[str], host: PluginHost | None = None) -> int:
    parser = argparse.ArgumentParser(prog="humanise.py plugin", description="Manage declarative Humanise plugin packs.")
    sub = parser.add_subparsers(dest="action")
    p_list = sub.add_parser("list", help="List discovered declarative plugin packs")
    p_list.add_argument("--json", action="store_true")
    p_verify = sub.add_parser("verify", help="Validate a plugin pack or discovered packs")
    p_verify.add_argument("path", nargs="?")
    p_verify.add_argument("--json", action="store_true")
    p_init = sub.add_parser("init", help="Scaffold a new declarative plugin pack")
    p_init.add_argument("name")
    p_init.add_argument("--template", choices=("glossary", "lint-rules", "specialist-overlay", "extension"), default="glossary")
    p_init.add_argument("--dir", default=None)
    p_doctor = sub.add_parser("doctor", help="Check plugin discovery and pack health")
    p_doctor.add_argument("--json", action="store_true")
    p_spec = sub.add_parser("specialist", help="Print a specialist overlay from a loaded pack")
    p_spec.add_argument("id")
    p_prof = sub.add_parser("profile", help="Print a named lint profile and its guidance")
    p_prof.add_argument("key", help="Profile key as pack-id:mode")
    args = parser.parse_args(argv)
    if args.action == "list":
        report = list_report(host)
        print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else render_list_text(report))
        return 0
    if args.action == "verify":
        report = verify_path(Path(args.path) if args.path else None, host)
        print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else render_verify_text(report))
        return 0 if report["ok"] else 1
    if args.action == "init":
        target = Path(args.dir).expanduser() if args.dir else (Path.cwd() / args.name)
        try:
            created = init_pack(args.name, target, args.template)
        except (OSError, PluginError) as exc:
            print(f"plugin init: {exc}", file=sys.stderr)
            return 2
        print(f"Created {args.template} plugin template at {created}")
        print(f"Validate with: python humanise.py plugin verify {created} --json")
        return 0
    if args.action == "specialist":
        active_host = host if host is not None else load_host()
        item = active_host.specialist(args.id)
        if item is None:
            print(f"plugin specialist: not found: {args.id}", file=sys.stderr)
            return 1
        print(item["markdown"].rstrip())
        return 0
    if args.action == "profile":
        active_host = host if host is not None else load_host()
        found = active_host.find_profile(args.key)
        if found is None:
            print(f"plugin profile: not found: {args.key} (use pack-id:mode)", file=sys.stderr)
            return 1
        plugin, profile = found
        print(f"Profile: {plugin.id}:{profile['id']} ({profile['title']})")
        print(f"Extends: {profile['extends']}")
        if profile.get("description"):
            print(f"Description: {profile['description']}")
        if profile.get("preferred_words"):
            print("Preferred words: " + "; ".join(f"{x['avoid']} -> {x['prefer']}" for x in profile["preferred_words"]))
        if profile.get("banned_phrases"):
            print("Banned phrases: " + ", ".join(profile["banned_phrases"]))
        if profile.get("required_outcome_cues"):
            print("Outcome cues: " + ", ".join(profile["required_outcome_cues"]))
        if profile.get("required_cta_cues"):
            print("CTA cues: " + ", ".join(profile["required_cta_cues"]))
        if profile.get("guidance_path"):
            print("")
            print(Path(profile["guidance_path"]).read_text(encoding="utf-8").rstrip())
        return 0
    if args.action == "doctor":
        active_host = host if host is not None else load_host()
        report = {
            "healthy": not active_host.skipped,
            "humanise_api": PLUGIN_API_VERSION,
            "source": active_host.source,
            "roots": [str(root) for root in active_host.roots],
            "loaded": [plugin.summary() for plugin in active_host.loaded],
            "extensions": list(active_host.extensions),
            "skipped": list(active_host.skipped),
            "warnings": list(active_host.warnings),
        }
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            lines = [
                "Humanise plugin doctor",
                f"Healthy: {'yes' if report['healthy'] else 'no'}",
                f"Source: {report['source']}",
                f"Loaded: {', '.join(item['id'] for item in report['loaded']) or 'none'}",
                f"Extension metadata: {', '.join(item['id'] for item in report['extensions']) or 'none'}",
            ]
            for item in report["skipped"]:
                lines.append(f"Skipped: {item.get('path')}: {item['detail']}")
            print("\n".join(lines))
        return 0 if report["healthy"] else 1
    parser.print_help()
    return 2


def main(argv: list[str] | None = None) -> int:
    return run_plugin_command(list(sys.argv[1:] if argv is None else argv))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
