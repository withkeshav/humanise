#!/usr/bin/env python3
"""Structured AI-use disclosure and provenance record generator for Humanise.

Usage:
    python disclosure.py --origin ai-draft --changes "edited section 3" --template generic --format text

The generator records only supplied metadata. Missing human review or editorial
responsibility is always marked [writer to confirm]. It never reads or transmits
file contents; with --file it computes a local SHA-256 hash only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

TEMPLATES = ("elsevier", "cope", "icmje", "wiley", "ieee", "eu-ai-act-art50", "generic")
ORIGINS = ("notes", "writer-draft", "ai-draft", "mixed")
FORMATS = ("text", "json")
DEFAULT_TOOL = "AI writing assistant"
CONFIRM = "[writer to confirm]"
FORBIDDEN_CLAIMS = (
    re.compile(r"\bundetectable\b", re.IGNORECASE),
    re.compile(r"\bai[-\s]?free\b", re.IGNORECASE),
    re.compile(r"\bpass(?:es|ed|ing)?\s+detectors?\b", re.IGNORECASE),
    re.compile(r"\bdetector[-\s]?(?:proof|safe|evasion|evading|evade)\b", re.IGNORECASE),
    re.compile(r"\bdetectors?\b", re.IGNORECASE),
    re.compile(r"\bwatermarks?\b", re.IGNORECASE),
    re.compile(r"\bturnitin\b", re.IGNORECASE),
    re.compile(r"\bcompliant\s+with\b.*\bai\s+act\b", re.IGNORECASE),
    re.compile(r"\barticle\s*50(?:\s*\(\s*\d\s*\))?\s+compliant\b", re.IGNORECASE),
    re.compile(r"\b(?:legally|certified)\s+compliant\b", re.IGNORECASE),
    re.compile(r"\bcompliance[-\s]certif(?:ied|icate|ication)\b", re.IGNORECASE),
)
ORIGIN_LABELS = {
    "notes": "author notes",
    "writer-draft": "writer draft",
    "ai-draft": "AI-generated draft",
    "mixed": "mixed writer and AI draft",
}
TEMPLATE_LABELS = {
    "elsevier": "Elsevier-style AI-use disclosure",
    "cope": "COPE-style AI-use disclosure",
    "icmje": "ICMJE-style AI-use disclosure",
    "wiley": "Wiley-style AI-use disclosure",
    "ieee": "IEEE-style AI-use disclosure",
    "eu-ai-act-art50": "EU AI Act Article 50(4) second-subparagraph editorial-review and provenance record (self-attested, not legal advice)",
    "generic": "AI-use disclosure",
}


def _default_date() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _validate_date(value: str) -> str:
    text = (value or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        raise ValueError("date must use YYYY-MM-DD format")
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"invalid date: {value}") from exc
    return text


_INVISIBLE_RE = re.compile(r"[\u00ad\u061c\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")
_NEGATIONS = {
    "not", "no", "never", "without", "cannot", "can't", "isn't", "aren't", "wasn't", "weren't",
    "don't", "doesn't", "didn't", "won't", "wouldn't", "shouldn't", "couldn't", "mustn't",
    "needn't", "hardly", "barely", "scarcely",
}


def _normalise_claim_text(value) -> str:
    text = unicodedata.normalize("NFKC", str(value))
    text = _INVISIBLE_RE.sub("", text)
    return re.sub(r"\s+", " ", text)


def _is_negated(prefix: str) -> bool:
    segment = re.split(r"[.!?;:\n]", prefix)[-1]
    words = re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)?", segment.lower())
    window = words[-5:]
    for index, word in enumerate(window):
        normalised = word.replace("’", "'")
        if normalised not in _NEGATIONS:
            continue
        if normalised == "not" and index + 1 < len(window) and window[index + 1] == "only":
            continue
        return True
    return False


def _reject_unsupported_claims(label: str, value) -> None:
    if value is None:
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            _reject_unsupported_claims(label, item)
        return
    text = _normalise_claim_text(value)
    for pattern in FORBIDDEN_CLAIMS:
        for match in pattern.finditer(text):
            if _is_negated(text[:match.start()]):
                continue
            raise ValueError(
                f"{label} contains a claim that Humanise cannot make or support; "
                "record only the tool, model, origin, sources, and edits"
            )


def _normalise_sources(sources) -> list[str]:
    if sources is None:
        return []
    if isinstance(sources, str):
        raw_items = sources.split(",")
    else:
        raw_items = []
        for item in sources:
            if item is None:
                continue
            raw_items.extend(str(item).split(","))
    cleaned = []
    for item in raw_items:
        value = item.strip()
        if value and value not in cleaned:
            cleaned.append(value)
    return cleaned


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def current_git_commit(cwd: Path | None = None) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    value = proc.stdout.strip()
    return value or None


def _review_clause(confirmed: bool) -> str:
    return (
        "Self-attested by the writer: human editorial review confirmed. Not independently verified."
        if confirmed
        else CONFIRM
    )


def _responsibility_clause(confirmed: bool) -> str:
    return (
        "Self-attested by the writer: editorial responsibility confirmed. Not independently verified."
        if confirmed
        else CONFIRM
    )


def _tool_phrase(tool: str, model: str | None) -> str:
    return f"{tool} ({model})" if model else tool


def _sources_phrase(sources: list[str]) -> str:
    return "; ".join(sources) if sources else "no sources recorded"


def build_disclosure_text(
    *,
    template: str,
    date: str,
    tool: str,
    model: str | None,
    origin: str,
    sources: list[str],
    changes: str,
    human_reviewed: bool,
    responsibility_confirmed: bool,
) -> str:
    tool_phrase = _tool_phrase(tool, model)
    review = _review_clause(human_reviewed)
    responsibility = _responsibility_clause(responsibility_confirmed)
    origin_label = ORIGIN_LABELS.get(origin, origin)
    sources_text = _sources_phrase(sources)
    if template == "eu-ai-act-art50":
        return (
            "EU AI Act Article 50(4) second-subparagraph editorial-review and provenance record. "
            "Self-attested; not legal advice; not a compliance certificate; not a public disclosure label. "
            f"Record date: {date}. Tool: {tool_phrase}. Draft origin: {origin_label}. "
            f"Changes: {changes}. Sources checked or left unverified: {sources_text}. "
            f"Writer's human editorial review confirmation (self-attested, not independently verified): {review} "
            f"Writer's editorial responsibility confirmation (self-attested, not independently verified): {responsibility} "
            "Scope note: Article 50(4) applies to deployers publishing AI-generated or manipulated text to inform "
            "the public on matters of public interest. Its disclosure obligation does not apply where the text has "
            "undergone human review or editorial control and where a natural or legal person holds editorial "
            "responsibility for publication. If that exception does not apply, a clear and distinguishable public "
            "label is required at the latest at first exposure (Article 50(4) and 50(5)). This record is not that "
            "public label. Do not make substantive AI edits after review, because later substantive AI intervention "
            "may void the exception. Confirm applicable legal, journal, university, funder, and client requirements "
            "with a qualified adviser before publication."
        )
    label = TEMPLATE_LABELS.get(template, "AI-use disclosure")
    return (
        f"{label}. Date: {date}. During the preparation of this work, the writer used {tool_phrase} "
        f"for the following edits: {changes}. Draft origin: {origin_label}. "
        f"Sources checked or left unverified: {sources_text}. "
        f"Human editorial review: {review} "
        f"Editorial responsibility: {responsibility} "
        "Adapt this wording to the applicable journal, university, funder, or client policy."
    )


def format_disclosure(
    origin: str,
    changes: str,
    *,
    template: str = "generic",
    tool: str = DEFAULT_TOOL,
    model: str | None = None,
    date: str | None = None,
    sources=None,
    human_reviewed: bool = False,
    responsibility_confirmed: bool = False,
    file_path: str | Path | None = None,
    git_commit: bool = False,
    append_jsonl: str | Path | None = None,
    append_md: str | Path | None = None,
) -> dict:
    if origin not in ORIGINS:
        raise ValueError(f"origin must be one of {ORIGINS}")
    if template not in TEMPLATES:
        raise ValueError(f"template must be one of {TEMPLATES}")
    if not isinstance(human_reviewed, bool) or not isinstance(responsibility_confirmed, bool):
        raise ValueError("human_reviewed and responsibility_confirmed must be boolean")
    record_date = _validate_date(date or _default_date())
    source_list = _normalise_sources(sources)
    change_text = (changes or "").strip() or CONFIRM
    tool_text = (tool or "").strip() or DEFAULT_TOOL
    model_text = (model or "").strip() or None
    _reject_unsupported_claims("changes", change_text)
    _reject_unsupported_claims("tool", tool_text)
    _reject_unsupported_claims("model", model_text)
    _reject_unsupported_claims("sources", source_list)
    if file_path:
        path = Path(file_path).expanduser()
        if not path.is_file():
            raise ValueError(f"file not found: {file_path}")
        # Read local bytes only to compute a hash. Never include file contents.
        file_hash = _file_sha256(path)
        file_value = str(path)
    else:
        file_hash = None
        file_value = None
    commit = current_git_commit() if git_commit else None
    review = _review_clause(human_reviewed)
    responsibility = _responsibility_clause(responsibility_confirmed)
    disclosure_text = build_disclosure_text(
        template=template,
        date=record_date,
        tool=tool_text,
        model=model_text,
        origin=origin,
        sources=source_list,
        changes=change_text,
        human_reviewed=human_reviewed,
        responsibility_confirmed=responsibility_confirmed,
    )
    record = {
        "schema_version": 1,
        "template": template,
        "date": record_date,
        "tool": tool_text,
        "model": model_text,
        "origin": origin,
        "draft_origin": ORIGIN_LABELS.get(origin, origin),
        "changes": change_text,
        "sources": source_list,
        "human_reviewed": human_reviewed,
        "responsibility_confirmed": responsibility_confirmed,
        "human_editorial_review": review,
        "editorial_responsibility": responsibility,
        "file": file_value,
        "file_sha256": file_hash,
        "git_commit": commit,
        "disclosure": disclosure_text,
    }
    if template == "eu-ai-act-art50":
        record["attestation"] = {
            "provision": "Regulation (EU) 2024/1689, Article 50(4), second subparagraph",
            "human_editorial_review": review,
            "editorial_responsibility": responsibility,
            "record_type": "self-attested editorial-review and provenance record; not legal advice; not a compliance certificate; not a public disclosure label",
        }
    if append_jsonl:
        _append_line(Path(append_jsonl), json.dumps(record, ensure_ascii=False))
    if append_md:
        _append_line(Path(append_md), render_markdown(record).rstrip("\n"))
    return record


def _append_line(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    needs_newline = False
    if path.exists() and path.stat().st_size > 0:
        with path.open("rb") as handle:
            handle.seek(-1, os.SEEK_END)
            needs_newline = handle.read(1) not in (b"\n", b"\r")
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        if needs_newline:
            handle.write("\n")
        handle.write(text.rstrip("\r\n") + "\n")


def render_markdown(record: dict) -> str:
    lines = [
        f"## AI-use disclosure: {record['date']} ({record['template']})",
        "",
        f"- Tool: {record['tool']}",
        f"- Model: {record['model'] or 'not recorded'}",
        f"- Draft origin: {record['draft_origin']} ({record['origin']})",
        f"- Sources checked or left unverified: {', '.join(record['sources']) if record['sources'] else 'not supplied'}",
        f"- Changes: {record['changes']}",
        f"- Human editorial review: {record['human_editorial_review']}",
        f"- Editorial responsibility: {record['editorial_responsibility']}",
        f"- File: {record['file'] or 'not recorded'}",
        f"- File SHA-256: {record['file_sha256'] or 'not recorded'}",
        f"- Git commit: {record['git_commit'] or 'not recorded'}",
        f"- Disclosure text: {record['disclosure']}",
    ]
    if record.get("attestation"):
        attestation = record["attestation"]
        lines.extend(
            [
                f"- Provision: {attestation['provision']}",
                f"- Attestation record type: {attestation['record_type']}",
            ]
        )
    lines.append("")
    return "\n".join(lines)


def render_text(record: dict) -> str:
    lines = [
        f"Template: {record['template']}",
        f"Date: {record['date']}",
        f"Tool: {record['tool']}",
    ]
    if record["model"]:
        lines.append(f"Model: {record['model']}")
    lines.extend(
        [
            f"Draft origin: {record['draft_origin']} ({record['origin']})",
            f"Changes: {record['changes']}",
            f"Sources: {', '.join(record['sources']) if record['sources'] else 'not supplied'}",
            f"Human editorial review: {record['human_editorial_review']}",
            f"Editorial responsibility: {record['editorial_responsibility']}",
        ]
    )
    if record["file"]:
        lines.append(f"File: {record['file']}")
        lines.append(f"File SHA-256: {record['file_sha256']}")
    if record["git_commit"]:
        lines.append(f"Git commit: {record['git_commit']}")
    if record.get("attestation"):
        lines.append(f"Provision: {record['attestation']['provision']}")
        lines.append(f"Record type: {record['attestation']['record_type']}")
    lines.extend(["", "Disclosure:", record["disclosure"]])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a structured AI-use disclosure and provenance record.")
    parser.add_argument("--date", default=_default_date(), help="Disclosure date in YYYY-MM-DD, default today in UTC")
    parser.add_argument("--tool", default=DEFAULT_TOOL, help="Tool name, default AI writing assistant")
    parser.add_argument("--model", default=None, help="Optional model name or version")
    parser.add_argument("--origin", required=True, choices=ORIGINS, help="Draft origin")
    parser.add_argument(
        "--sources",
        action="append",
        default=[],
        help="Sources checked or left unverified; repeat or separate items with commas",
    )
    parser.add_argument("--changes", default="", help="Summary of edits performed and sections touched")
    parser.add_argument("--template", choices=TEMPLATES, default="generic")
    parser.add_argument("--human-reviewed", action="store_true", help="Explicitly confirm human editorial review")
    parser.add_argument(
        "--responsibility-confirmed",
        action="store_true",
        help="Explicitly confirm editorial responsibility",
    )
    parser.add_argument("--file", default=None, help="Optional file to hash locally; contents are never transmitted")
    parser.add_argument("--git-commit", action="store_true", help="Record git rev-parse HEAD when available")
    parser.add_argument("--append-jsonl", default=None, help="Append the structured record to this JSONL file")
    parser.add_argument("--append-md", default=None, help="Append a Markdown record to this file")
    parser.add_argument("--format", choices=FORMATS, default="text")
    args = parser.parse_args(argv)
    try:
        record = format_disclosure(
            args.origin,
            args.changes,
            template=args.template,
            tool=args.tool,
            model=args.model,
            date=args.date,
            sources=args.sources,
            human_reviewed=args.human_reviewed,
            responsibility_confirmed=args.responsibility_confirmed,
            file_path=args.file,
            git_commit=args.git_commit,
            append_jsonl=args.append_jsonl,
            append_md=args.append_md,
        )
    except (OSError, ValueError) as exc:
        print(f"disclosure.py: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(record, indent=2, ensure_ascii=False))
    else:
        print(render_text(record))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
