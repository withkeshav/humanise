#!/usr/bin/env python3
"""Size budget check for CI.

Fails when the portable skill body exceeds the maintained budget or when the
single-file web edition approaches documented platform limits. Prints the real
margin so release notes and docs can state size honestly.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "config" / "humanise.json").read_text(encoding="utf-8"))
SKILL = ROOT / MANIFEST["skill_path"] / "SKILL.md"
WEB_SKILL = ROOT / "dist" / "gemini" / "humanise" / "SKILL.md"

BODY_BUDGET_BYTES = int(MANIFEST["budgets"]["body_bytes"])
PLATFORM_CAP_BYTES = int(MANIFEST["budgets"]["platform_cap_bytes"])
SKILL_LINE_BUDGET = int(MANIFEST["budgets"]["skill_lines"])
SINGLE_FILE_CHAR_BUDGET = int(MANIFEST["budgets"]["single_file_chars"])
SINGLE_FILE_CHAR_CAP = int(MANIFEST["budgets"]["single_file_char_cap"])
SINGLE_FILE_BYTE_CAP = int(MANIFEST["budgets"]["single_file_byte_cap"])
CORE_EDITION_BYTE_CAP = int(MANIFEST["budgets"]["core_edition_bytes"])
PACK_BYTE_CAP = int(MANIFEST["budgets"]["pack_bytes"])
CORE_SKILL = ROOT / "dist" / "core" / "SKILL.md"
PACK_DIR = ROOT / "dist" / "packs"

FRONTMATTER_RE = re.compile(r"^---\n.*?\n---\n", re.DOTALL)


def main() -> int:
    errors = []
    raw = SKILL.read_text(encoding="utf-8")
    body = FRONTMATTER_RE.sub("", raw, count=1)
    body_bytes = len(body.encode("utf-8"))
    raw_bytes = len(raw.encode("utf-8"))
    lines = len(raw.splitlines())
    print(f"portable SKILL.md body: {body_bytes:,} bytes (budget {BODY_BUDGET_BYTES:,}; platform cap {PLATFORM_CAP_BYTES:,}; margin under cap {PLATFORM_CAP_BYTES - body_bytes:,} bytes)")
    print(f"portable SKILL.md raw file: {raw_bytes:,} bytes (platform cap {PLATFORM_CAP_BYTES:,}; margin under cap {PLATFORM_CAP_BYTES - raw_bytes:,} bytes)")
    print(f"portable SKILL.md lines: {lines} (budget {SKILL_LINE_BUDGET})")
    if body_bytes > BODY_BUDGET_BYTES:
        errors.append(f"portable body {body_bytes} bytes exceeds the {BODY_BUDGET_BYTES}-byte budget")
    if raw_bytes > PLATFORM_CAP_BYTES:
        errors.append(f"portable SKILL.md raw file {raw_bytes} bytes exceeds the {PLATFORM_CAP_BYTES}-byte platform cap")
    if lines > SKILL_LINE_BUDGET:
        errors.append(f"portable SKILL.md has {lines} lines, over the {SKILL_LINE_BUDGET}-line budget")
    if WEB_SKILL.is_file():
        web_raw = WEB_SKILL.read_bytes()
        web_text = web_raw.decode("utf-8")
        words = len(re.findall(r"\S+", web_text))
        print(
            f"single-file web edition: {len(web_raw):,} bytes, {len(web_text):,} characters "
            f"(about {words:,} whitespace tokens; compact budget {SINGLE_FILE_CHAR_BUDGET:,}, character cap {SINGLE_FILE_CHAR_CAP:,})"
        )
        if len(web_text) > SINGLE_FILE_CHAR_BUDGET:
            errors.append(f"single-file edition {len(web_text)} characters exceeds the {SINGLE_FILE_CHAR_BUDGET} compact budget")
        if len(web_text) > SINGLE_FILE_CHAR_CAP:
            errors.append(f"single-file edition {len(web_text)} characters exceeds the {SINGLE_FILE_CHAR_CAP} cap")
        if len(web_raw) > SINGLE_FILE_BYTE_CAP:
            errors.append(f"single-file edition {len(web_raw)} bytes exceeds the {SINGLE_FILE_BYTE_CAP} byte cap")
    else:
        print("single-file web edition: not built yet")
    if CORE_SKILL.is_file():
        core_raw = CORE_SKILL.read_bytes()
        print(
            f"core edition SKILL.md: {len(core_raw):,} bytes "
            f"(cap {CORE_EDITION_BYTE_CAP:,}; margin {CORE_EDITION_BYTE_CAP - len(core_raw):,} bytes)"
        )
        if len(core_raw) > CORE_EDITION_BYTE_CAP:
            errors.append(f"core edition {len(core_raw)} bytes exceeds the {CORE_EDITION_BYTE_CAP} byte cap")
    else:
        print("core edition SKILL.md: not built yet")
    if PACK_DIR.is_dir():
        pack_files = sorted(PACK_DIR.glob("*.md"))
        if not pack_files:
            print("domain packs: none found")
        for pack in pack_files:
            pack_raw = pack.read_bytes()
            print(
                f"domain pack {pack.name}: {len(pack_raw):,} bytes "
                f"(cap {PACK_BYTE_CAP:,}; margin {PACK_BYTE_CAP - len(pack_raw):,} bytes)"
            )
            if len(pack_raw) > PACK_BYTE_CAP:
                errors.append(f"domain pack {pack.name} {len(pack_raw)} bytes exceeds the {PACK_BYTE_CAP} byte cap")
    else:
        print("domain packs: not built yet")
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
