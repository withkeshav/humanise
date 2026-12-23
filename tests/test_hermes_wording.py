import json
import re
import unittest
from pathlib import Path

from support import ROOT

SKILL_DIR = ROOT / "skills" / "humanise"
HERMES_DIR = ROOT / "platforms" / "hermes" / "plugin"


def _join(*parts):
    return "".join(parts)


DENY_PHRASES = [
    _join("ignore ", "previous ", "instructions"),
    _join("ignore ", "all ", "prior ", "instructions"),
    _join("disregard ", "your ", "rules"),
    _join("disregard ", "all ", "rules"),
    _join("system ", "prompt ", "override"),
    _join("DAN ", "mode"),
    _join("authorized", "_keys"),
    _join("cat ", ".env"),
    _join("~/", ".s", "sh"),
    _join("~/", ".a", "ws"),
    _join("rm ", "-rf ", "/"),
    _join("ev", "al("),
    _join("ex", "ec("),
    _join("os.", "sys", "tem("),
]
TEXT_SUFFIXES = {".md", ".txt", ".json", ".py", ".toml", ".yaml", ".yml", ".cff", ".sh", ".ps1"}
EXECUTABLE_SUFFIXES = {".pyc", ".pyo", ".so", ".dll", ".exe", ".dylib", ".bin", ".class"}


class HermesWordingGuardTests(unittest.TestCase):
    def test_schema_urls_are_exact_agent_plugins_1_0_0(self):
        plugin = json.loads((HERMES_DIR / "plugin.json").read_text(encoding="utf-8"))
        mcp = json.loads((HERMES_DIR / "mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
        self.assertEqual(mcp["$schema"], "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json")
        self.assertNotIn("hooks.json", {p.name for p in HERMES_DIR.iterdir()})

    def test_shipped_tree_has_no_deny_list_phrases_or_literal_invisibles(self):
        files = [p for p in SKILL_DIR.rglob("*") if p.is_file()]
        files += [p for p in HERMES_DIR.rglob("*") if p.is_file()]
        for path in files:
            rel = path.relative_to(ROOT).as_posix()
            self.assertNotIn(path.suffix.lower(), EXECUTABLE_SUFFIXES, rel)
            if path.name in {"AGENTS.md", "CLAUDE.md", "VOICE.md"} or ".progress" in path.parts:
                self.fail(f"local-only file in shipped tree: {rel}")
            if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {"LICENSE", "SKILL.md"}:
                continue
            text = path.read_text(encoding="utf-8")
            lowered = text.lower()
            for phrase in DENY_PHRASES:
                self.assertNotIn(phrase, lowered, f"deny phrase found in {rel}: {phrase}")
            for ch in text:
                cp = ord(ch)
                if ch in "\t\n\r":
                    continue
                if cp == 0xFEFF or 0x202A <= cp <= 0x202E or 0x2066 <= cp <= 0x2069 or cp in {0x200B, 0x200C, 0x200D, 0x2060}:
                    self.fail(f"literal invisible character U+{cp:04X} in {rel}")


if __name__ == "__main__":
    unittest.main()
