# Humanise plugins

Humanise has two extension tiers. Tier 1 is a declarative pack loaded by the public skill. Tier 2 is external Python or MCP code that imports Humanise as a library and wraps it under its own entry point.

The public package never imports or executes plugin code.

## Tier 1: declarative data packs

A pack is a directory containing `plugin.json` and optional Markdown overlays. The published schema is at [`schemas/plugin.schema.json`](schemas/plugin.schema.json), with an identical installed copy at `skills/humanise/schemas/plugin.schema.json`. Marketplace-ready optional fields include `author`, `license`, `homepage`, `repository`, `tags`, `tier`, `min_humanise_version`, and `compliance_scope`.

For an AI-assisted four-step authoring loop and copy-paste prompts, see [`docs/PLUGIN-AUTHORING.md`](docs/PLUGIN-AUTHORING.md). For the static registry format and trust rules, see [`docs/MARKETPLACE-SPEC.md`](docs/MARKETPLACE-SPEC.md) and [`schemas/registry.schema.json`](schemas/registry.schema.json). To decide whether a future feature belongs in public core, a declarative pack, or an extension plugin, follow [`docs/FEATURE-ROUTING.md`](docs/FEATURE-ROUTING.md).

### Discovery and safe mode

Humanise loads packs from:

1. `HUMANISE_PLUGIN_DIR`, split with the platform path separator when it lists multiple directories. When set, it replaces the user directory.
2. Otherwise `$XDG_CONFIG_HOME/humanise/plugins`, or `~/.config/humanise/plugins` (Windows: `%USERPROFILE%\.config\humanise\plugins`).

Each root can be a pack directory containing `plugin.json`, or a folder whose immediate child directories contain `plugin.json`.

Use the global `--no-plugins` flag, or set `HUMANISE_NO_PLUGINS=1`, for deterministic runs and CI. Safe mode disables all pack discovery, plugin commands, and plugin contributions.

### Manifest example

```json
{
  "schema_version": 1,
  "id": "acme-house-style",
  "name": "ACME house style",
  "version": "1.0.0",
  "description": "House glossary, protected terms, and lint rules.",
  "humanise_api": "1",
  "author": {"name": "ACME Editorial", "url": "https://example.com"},
  "license": "MIT",
  "tags": ["glossary", "house-style"],
  "tier": "declarative",
  "min_humanise_version": "0.1.6",
  "compliance_scope": ["domain-glossary", "house-style"],
  "contributes": {
    "glossary": [
      {"preferred": "email", "avoid": ["e-mail"], "case_sensitive": false, "note": "House spelling."}
    ],
    "defined_terms": ["Editorial Board"],
    "house_style": {
      "lint_config": {"em_dash": "ban", "em_dash_cap": 0, "profile": "general"},
      "rules": [
        {"id": "no-filler", "phrase": "thanks in advance", "message": "State the action and deadline.", "level": "warn"},
        {"id": "no-delve", "pattern": "\\bdelv(?:e|es|ed|ing)\\b", "message": "Use a concrete verb.", "level": "warn"}
      ]
    },
    "specialists": [
      {"id": "acme-house", "title": "ACME house overlay", "extends": "source-integrity", "path": "overlays/acme-house.md"}
    ]
  }
}
```

Capabilities:

- `glossary`: preferred term plus avoided variants. Matching variants produce lint warnings in prose, outside code, URLs, quotes, and reference sections.
- `defined_terms`: protected terms. Changing or dropping them produces a meaning-diff lock violation at any meaning-lock level when the pack is active. Preferred glossary terms are protected too.
- `house_style.lint_config` or `lint_config`: sets `em_dash`, `em_dash_cap`, or `profile` defaults. Project `VOICE.md` and `.humaniserc.json` still override them; CLI flags override both.
- `house_style.rules` or `lint_rules`: phrase or regular-expression lint rules with `warn` or `info` level. Rule IDs are namespaced as `plugin.<pack-id>.<rule-id>`.
- `specialists`: Markdown overlays with `id`, `title`, optional `description`, optional `extends` naming a core specialist, and a relative `path` inside the pack.
- `profiles` or `page_modes`: named lint/page modes such as `landing-hero`, `about-page`, or `product-page`. Each profile can set `extends` (`general`, `methods`, `social`, `legal`, `technical`, `copywriting`, or `website`), `preferred_words` (`avoid` and `prefer`), `banned_phrases`, `required_outcome_cues`, `required_cta_cues`, `guidance` (relative Markdown file), and `lint_config`. Cue entries are case-insensitive literal phrases or `re:` regular expressions. `extends` sets the base lint profile; `lint_config.profile` must match it if both are present. Use them with `humanise.py lint draft.md --plugin-profile pack-id:mode` and MCP tool `humanise_lint(plugin_profile=...)`; inspect or print guidance with `humanise.py plugin profile pack-id:mode`.

Core lint profiles `copywriting` and `website` add deterministic checks for wordy wrappers, abstract nominalisations, hype and superlative terms, vague benefit claims, rhetorical headings, triad slogans, and long sentences. Named plugin profiles extend one of the core profiles without changing core code.

```bash
HUMANISE_PLUGIN_DIR=examples/plugins python -B skills/humanise/scripts/humanise.py lint page.md --plugin-profile copywriting-website-audit:landing-hero
python -B skills/humanise/scripts/humanise.py plugin profile copywriting-website-audit:landing-hero
```

Packs contain data only. The host scans every file in the pack, rejects executable extensions, forbidden file names, symlinks, paths that escape the pack, duplicate JSON keys, unknown fields, wrong API versions, oversized files, blocked invisible or control characters, unsafe regex constructs such as nested repeated groups, and wording that fails the public scanner-safe wording policy.

### CLI

```bash
python -B skills/humanise/scripts/humanise.py plugin list [--json]
python -B skills/humanise/scripts/humanise.py plugin verify [PATH] [--json]
python -B skills/humanise/scripts/humanise.py plugin init my-house-style --template glossary --dir ~/.config/humanise/plugins/my-house-style
python -B skills/humanise/scripts/humanise.py plugin doctor [--json]
python -B skills/humanise/scripts/humanise.py plugin specialist editorial-house
python -B skills/humanise/scripts/humanise.py plugin profile PACK_ID:MODE
python -B skills/humanise/scripts/humanise.py --no-plugins lint draft.md
```

`plugin init` templates are `glossary`, `lint-rules`, `specialist-overlay`, and `extension` (a standalone inverted-control Python CLI and MCP starter kept outside the public repository). `plugin verify --json` returns `errors` and `warnings` entries with `field`, `code`, `message`, and `suggested_fix` so an AI agent can repair a pack in one loop. Extension-tier projects are metadata only for the public host and are not loaded by declarative discovery.

`humanise.py doctor --json` includes a `plugins` object with the discovery source, roots, loaded IDs, skipped packs, warnings, and API version.

Try the included example pack:

```bash
python -B skills/humanise/scripts/humanise.py plugin verify examples/plugins/editorial-house-style
HUMANISE_PLUGIN_DIR=examples/plugins python -B skills/humanise/scripts/humanise.py lint draft.md
```

### Publishing a pack

1. Scaffold with `plugin init`.
2. Edit `plugin.json` and add Markdown overlays under the pack directory.
3. Run `plugin verify` and `plugin doctor`.
4. Give the pack a stable `id`, a `version`, and `"humanise_api": "1"`.
5. Share the folder or publish it in your own repository. Humanise does not download packs. A future static registry format is specified in [`docs/MARKETPLACE-SPEC.md`](docs/MARKETPLACE-SPEC.md); existing manifests already carry the optional discovery fields.

## Tier 2: inverted-control Python and MCP extensions

External code can import the public skill modules instead of copying them. Add `skills/humanise/scripts` (from a checkout or installed skill) to `sys.path`, then import [`humanise_api.py`](skills/humanise/scripts/humanise_api.py) or individual modules.

```python
import sys
sys.path.insert(0, "/path/to/humanise/skills/humanise/scripts")
import humanise_api

diff = humanise_api.meaning_diff.compare_meaning(
    before_text, after_text, level=2, domain="academic"
)
audit = humanise_api.integrity_check.audit_integrity(after_text, sources)
hygiene_result = humanise_api.hygiene.analyse(after_text)
meta = humanise_api.metadata_check.inspect_path("paper.docx")
```

Stable modules in API version `1`:

- `lint`: `analyse`, `compare_locked_tokens`, `extract_locked_occurrences`, `load_lint_config`, `render_text`, `render_sarif`.
- `meaning_diff`: `compare_meaning`, `extract_occurrences`, `render_text`, `to_sarif`.
- `integrity_check`: `audit_integrity`, `check_patchwriting`, `audit_citations`, `find_placeholders`, `audit_formatting`.
- `disclosure`: `format_disclosure`, `render_text`, `render_markdown`.
- `docx_redline`: `build_redline`, `render_text`.
- `hygiene`: `analyse`, `clean`, `render_text`, `render_sarif`.
- `metadata_check`: `inspect_path`, `inspect_docx`, `inspect_markdown`, `render_text`.
- `similarity`: `check_overlap`, `build_query_pack`, `ingest_web_findings`.
- `plugin_host`: `load_host`, `verify_path`, `run_plugin_command`.

All public scripts use the Python standard library only and make no network requests.

### Composing the MCP server

`humanise_mcp` exposes two stable functions for external extensions:

- `get_tool_definitions()` returns the public MCP tool definitions.
- `dispatch_tool(name, arguments)` runs one public tool and returns its structured result.

An external package can merge those definitions with its own tools in a single local MCP server:

```python
import humanise_mcp

tools = humanise_mcp.get_tool_definitions() + private_tools
result = humanise_mcp.dispatch_tool("humanise_hygiene", {"text": text})
```

Keep private tools and private data outside the public skill folder. Use a separate MCP server entry point when you need private tool names, local experiment logs, or optional local packages.

## Security model

- Declarative packs are data, not sandboxed programs. Validation prevents path escape, executable content, symlinks, hidden-control characters, malformed data, unsafe regex repetition, and scanner-unsafe wording; it does not make an untrusted pack trustworthy.
- Tier 2 code runs with your user permissions, in your process or your own server. Review it before running it.
- Public scripts do not download, install, or update plugins.
- The public CLI loads packs from explicit discovery roots only. It never scans a project folder for plugin code.
