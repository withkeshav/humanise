#!/usr/bin/env python3
"""Zero-dependency local stdio MCP server for Humanise.

Speaks newline-delimited JSON-RPC 2.0 on stdin and stdout. Diagnostics go only
to stderr. The server exposes the deterministic local tools:

- humanise_lint
- humanise_meaning_diff
- humanise_citation_audit
- humanise_patchwrite_check
- humanise_format_disclosure

Only the Python standard library is required.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
sys.dont_write_bytecode = True

import disclosure  # noqa: E402
import integrity_check  # noqa: E402
import lint  # noqa: E402
import meaning_diff  # noqa: E402

SERVER_NAME = "humanise"
SERVER_VERSION = "0.1.5"
DEFAULT_PROTOCOL_VERSION = "2025-11-25"

TOOLS = [
    {
        "name": "humanise_lint",
        "description": "Run deterministic prose checks on text and return countable findings.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Draft text to lint."},
                "profile": {
                    "description": "Optional genre profile (general, methods, social, legal, technical), VOICE.md style rule text, or an object of lint config overrides.",
                    "oneOf": [
                        {"type": "string"},
                        {"type": "object"},
                    ],
                },
                "config": {
                    "type": "object",
                    "description": "Optional lint config overrides such as em_dash, em_dash_cap, or profile.",
                    "properties": {
                        "em_dash": {"type": "string", "enum": ["ban", "cap", "allow"]},
                        "em_dash_cap": {"type": "integer", "minimum": 0},
                        "profile": {"type": "string", "enum": list(lint.LINT_PROFILES)},
                    },
                    "additionalProperties": True,
                },
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "humanise_meaning_diff",
        "description": "Compare two texts with deterministic Level 0 to Level 3 meaning locks.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "before": {"type": "string", "description": "Original text."},
                "after": {"type": "string", "description": "Edited text."},
                "level": {"type": "integer", "enum": [0, 1, 2, 3], "default": 2},
                "domain": {
                    "type": "string",
                    "enum": ["general", "academic", "legal", "finance", "technical"],
                    "default": "general",
                },
            },
            "required": ["before", "after"],
            "additionalProperties": False,
        },
    },
    {
        "name": "humanise_citation_audit",
        "description": "Audit APA and IEEE citations, placeholders, and citation formatting mechanics.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Draft text to audit."},
                "verify_dois": {
                    "type": "boolean",
                    "default": False,
                    "description": "Optionally check extracted DOIs against Crossref. Sends only DOIs.",
                },
                "level": {"type": "integer", "enum": [0, 1, 2, 3], "description": "Optional meaning-lock level for scoped patchwriting."},
                "domain": {
                    "type": "string",
                    "enum": ["general", "academic", "legal", "finance", "technical"],
                    "default": "general",
                    "description": "Domain for meaning-lock scope.",
                },
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "humanise_patchwrite_check",
        "description": "Check a draft for copied runs and distinctive non-stopword n-grams against supplied sources.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "draft": {"type": "string", "description": "Draft text to check."},
                "sources": {
                    "type": "array",
                    "description": "Source texts to compare, as strings or {name, text} objects.",
                    "items": {
                        "oneOf": [
                            {"type": "string"},
                            {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "text": {"type": "string"},
                                },
                                "required": ["text"],
                                "additionalProperties": False,
                            },
                        ]
                    },
                },
                "level": {"type": "integer", "enum": [0, 1, 2, 3], "description": "Optional meaning-lock level for scoped patchwriting."},
                "domain": {
                    "type": "string",
                    "enum": ["general", "academic", "legal", "finance", "technical"],
                    "default": "general",
                    "description": "Domain for meaning-lock scope.",
                },
            },
            "required": ["draft", "sources"],
            "additionalProperties": False,
        },
    },
    {
        "name": "humanise_format_disclosure",
        "description": "Generate an honest AI-use disclosure record with unconfirmed human checks marked [writer to confirm].",
        "inputSchema": {
            "type": "object",
            "properties": {
                "origin": {
                    "type": "string",
                    "enum": ["notes", "writer-draft", "ai-draft", "mixed"],
                    "description": "Draft origin.",
                },
                "changes": {"type": "string", "description": "Summary of edits performed and sections touched."},
                "template": {
                    "type": "string",
                    "enum": list(disclosure.TEMPLATES),
                    "default": "generic",
                },
                "tool": {"type": "string", "default": disclosure.DEFAULT_TOOL},
                "model": {"type": "string"},
                "date": {"type": "string", "description": "Date in YYYY-MM-DD format; defaults to today in UTC."},
                "sources": {
                    "description": "Sources checked or left unverified, as an array or comma-separated string.",
                    "oneOf": [
                        {"type": "array", "items": {"type": "string"}},
                        {"type": "string"},
                    ],
                },
                "human_reviewed": {"type": "boolean", "default": False},
                "responsibility_confirmed": {"type": "boolean", "default": False},
            },
            "required": ["origin", "changes"],
            "additionalProperties": False,
        },
    },
]


class ToolInputError(ValueError):
    """Raised when a tool call has missing or invalid arguments."""


class UnknownToolError(KeyError):
    """Raised when tools/call names a tool that is not registered."""


def _profile_to_config(profile) -> dict:
    if profile is None:
        return {}
    if isinstance(profile, dict):
        return dict(profile)
    if isinstance(profile, str):
        stripped = profile.strip().lower()
        if stripped in lint.LINT_PROFILES:
            return {"profile": stripped}
        cfg: dict = {}
        mode = re.search(r"^\s*(?:[-*]\s*)?em[ _-]?dash\s*:\s*(ban|cap|allow)\b", profile, re.IGNORECASE | re.MULTILINE)
        if mode:
            cfg["em_dash"] = mode.group(1).lower()
        cap = re.search(r"^\s*(?:[-*]\s*)?em[ _-]?dash[ _-]?cap\s*:\s*(\d+)\b", profile, re.IGNORECASE | re.MULTILINE)
        if cap:
            cfg["em_dash_cap"] = int(cap.group(1))
        preset = re.search(r"^\s*(?:[-*]\s*)?profile\s*:\s*(general|methods|social|legal|technical)\b", profile, re.IGNORECASE | re.MULTILINE)
        if preset:
            cfg["profile"] = preset.group(1).lower()
        return cfg
    raise ToolInputError("profile must be a string or object")


def _lint_config(profile, config) -> dict:
    merged = dict(lint.DEFAULT_CONFIG)
    merged.update(_profile_to_config(profile))
    if config is not None:
        if not isinstance(config, dict):
            raise ToolInputError("config must be an object")
        merged.update(config)
    mode = merged.get("em_dash", "ban")
    if mode not in lint.EM_DASH_MODES:
        raise ToolInputError("em_dash must be one of ban, cap, allow")
    cap = merged.get("em_dash_cap", 1)
    if isinstance(cap, bool) or not isinstance(cap, int) or cap < 0:
        raise ToolInputError("em_dash_cap must be a non-negative integer")
    profile_name = merged.get("profile", "general")
    if profile_name not in lint.LINT_PROFILES:
        raise ToolInputError("profile must be one of general, methods, social, legal, technical")
    merged["em_dash_cap"] = cap
    merged["profile"] = profile_name
    return merged


def _normalise_sources(sources) -> list[dict]:
    if not isinstance(sources, list):
        raise ToolInputError("sources must be an array")
    normalised = []
    for idx, item in enumerate(sources):
        if isinstance(item, str):
            normalised.append({"name": f"source-{idx + 1}", "text": item})
        elif isinstance(item, dict):
            text = item.get("text")
            if not isinstance(text, str):
                raise ToolInputError(f"sources[{idx}] must include a string text")
            name = item.get("name", f"source-{idx + 1}")
            if not isinstance(name, str):
                raise ToolInputError(f"sources[{idx}].name must be a string")
            normalised.append({"name": name, "text": text})
        else:
            raise ToolInputError(f"sources[{idx}] must be a string or object")
    return normalised


def _call_tool(name: str, arguments: dict) -> dict:
    if name == "humanise_lint":
        text = arguments.get("text")
        if not isinstance(text, str):
            raise ToolInputError("text is required and must be a string")
        config = _lint_config(arguments.get("profile"), arguments.get("config"))
        return lint.analyse(text, config=config)
    if name == "humanise_meaning_diff":
        before = arguments.get("before")
        after = arguments.get("after")
        if not isinstance(before, str) or not isinstance(after, str):
            raise ToolInputError("before and after are required strings")
        level = arguments.get("level", 2)
        domain = arguments.get("domain", "general")
        if isinstance(level, bool) or not isinstance(level, int) or level not in meaning_diff.LEVELS:
            raise ToolInputError("level must be one of 0, 1, 2, 3")
        if domain not in meaning_diff.DOMAINS:
            raise ToolInputError("domain must be general, academic, legal, finance, or technical")
        return meaning_diff.compare_meaning(before, after, level=level, domain=domain)
    if name == "humanise_citation_audit":
        text = arguments.get("text")
        if not isinstance(text, str):
            raise ToolInputError("text is required and must be a string")
        verify_dois = arguments.get("verify_dois", False)
        if not isinstance(verify_dois, bool):
            raise ToolInputError("verify_dois must be a boolean")
        level = arguments.get("level")
        if level is not None and (isinstance(level, bool) or not isinstance(level, int) or level not in integrity_check.LEVELS):
            raise ToolInputError("level must be one of 0, 1, 2, 3")
        domain = arguments.get("domain", "general")
        if domain not in integrity_check.DOMAINS:
            raise ToolInputError("domain must be general, academic, legal, finance, or technical")
        return integrity_check.audit_integrity(text, {}, verify_dois=verify_dois, level=level, domain=domain)
    if name == "humanise_patchwrite_check":
        draft = arguments.get("draft")
        if not isinstance(draft, str):
            raise ToolInputError("draft is required and must be a string")
        if "sources" not in arguments:
            raise ToolInputError("sources is required")
        level = arguments.get("level")
        if level is not None and (isinstance(level, bool) or not isinstance(level, int) or level not in integrity_check.LEVELS):
            raise ToolInputError("level must be one of 0, 1, 2, 3")
        domain = arguments.get("domain", "general")
        if domain not in integrity_check.DOMAINS:
            raise ToolInputError("domain must be general, academic, legal, finance, or technical")
        sources = _normalise_sources(arguments.get("sources"))
        findings = integrity_check.check_patchwriting(draft, sources, level=level, domain=domain)
        return {"findings": findings, "count": len(findings), "passed": not findings}
    if name == "humanise_format_disclosure":
        origin = arguments.get("origin")
        changes = arguments.get("changes")
        if not isinstance(origin, str) or origin not in disclosure.ORIGINS:
            raise ToolInputError("origin must be notes, writer-draft, ai-draft, or mixed")
        if not isinstance(changes, str):
            raise ToolInputError("changes is required and must be a string")
        template = arguments.get("template", "generic")
        if template not in disclosure.TEMPLATES:
            raise ToolInputError("template is not supported")
        tool = arguments.get("tool", disclosure.DEFAULT_TOOL)
        if not isinstance(tool, str):
            raise ToolInputError("tool must be a string")
        model = arguments.get("model")
        if model is not None and not isinstance(model, str):
            raise ToolInputError("model must be a string")
        date_value = arguments.get("date")
        if date_value is not None and not isinstance(date_value, str):
            raise ToolInputError("date must be a string")
        sources = arguments.get("sources")
        if sources is not None and not isinstance(sources, (list, str)):
            raise ToolInputError("sources must be an array or string")
        human_reviewed = arguments.get("human_reviewed", False)
        responsibility_confirmed = arguments.get("responsibility_confirmed", False)
        if not isinstance(human_reviewed, bool) or not isinstance(responsibility_confirmed, bool):
            raise ToolInputError("human_reviewed and responsibility_confirmed must be booleans")
        try:
            structured = disclosure.format_disclosure(
                origin,
                changes,
                template=template,
                tool=tool,
                model=model,
                date=date_value,
                sources=sources,
                human_reviewed=human_reviewed,
                responsibility_confirmed=responsibility_confirmed,
            )
        except ValueError as exc:
            raise ToolInputError(str(exc)) from exc
        return structured
    raise UnknownToolError(name)


def _tool_success(structured: dict) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(structured, ensure_ascii=False)}],
        "structuredContent": structured,
        "isError": False,
    }


def _tool_error(message: str) -> dict:
    return {
        "content": [{"type": "text", "text": message}],
        "isError": True,
    }


def _error_response(request_id, code: int, message: str, data=None) -> dict:
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def handle_message(message) -> dict | None:
    """Handle one decoded JSON-RPC message and return a response or None."""
    if not isinstance(message, dict):
        return _error_response(None, -32600, "Invalid Request")
    if message.get("jsonrpc") != "2.0":
        return _error_response(message.get("id"), -32600, "Invalid Request")
    has_id = "id" in message
    request_id = message.get("id")
    method = message.get("method")
    if not isinstance(method, str):
        return _error_response(request_id, -32600, "Invalid Request") if has_id else None

    if method == "initialize":
        params = message.get("params") if isinstance(message.get("params"), dict) else {}
        requested = params.get("protocolVersion")
        protocol_version = requested if isinstance(requested, str) and requested.strip() else DEFAULT_PROTOCOL_VERSION
        result = {
            "protocolVersion": protocol_version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        }
        return {"jsonrpc": "2.0", "id": request_id, "result": result} if has_id else None
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}} if has_id else None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}} if has_id else None
    if method == "tools/call":
        if not has_id:
            return None
        params = message.get("params")
        if not isinstance(params, dict) or not isinstance(params.get("name"), str):
            return _error_response(request_id, -32602, "Invalid params: tool name is required")
        tool_name = params["name"]
        arguments = params.get("arguments", {})
        if arguments is None:
            arguments = {}
        if not isinstance(arguments, dict):
            return _error_response(request_id, -32602, "Invalid params: arguments must be an object")
        try:
            structured = _call_tool(tool_name, arguments)
        except UnknownToolError:
            return _error_response(request_id, -32602, f"Unknown tool: {tool_name}")
        except ToolInputError as exc:
            return {"jsonrpc": "2.0", "id": request_id, "result": _tool_error(str(exc))}
        except Exception as exc:  # keep the server alive on unexpected tool errors
            print(f"humanise_mcp: tool error: {exc}", file=sys.stderr)
            return {"jsonrpc": "2.0", "id": request_id, "result": _tool_error(f"Tool failed: {exc}")}
        return {"jsonrpc": "2.0", "id": request_id, "result": _tool_success(structured)}
    if not has_id:
        return None
    return _error_response(request_id, -32601, f"Method not found: {method}")


def serve(stdin=None, stdout=None) -> int:
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            response = _error_response(None, -32700, f"Parse error: {exc.msg}")
        else:
            response = handle_message(message)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()
    return 0


def main() -> int:
    if hasattr(sys.stdin, "reconfigure"):
        try:
            sys.stdin.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    return serve()


if __name__ == "__main__":
    raise SystemExit(main())
