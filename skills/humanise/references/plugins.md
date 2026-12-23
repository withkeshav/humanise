# Declarative plugins

Humanise can load declarative data packs. Public skill scripts never import or run plugin code.

## Discovery

Packs are folders containing `plugin.json`. Discovery checks:

- `HUMANISE_PLUGIN_DIR` (platform path separator for multiple folders), or
- `$XDG_CONFIG_HOME/humanise/plugins`, or `~/.config/humanise/plugins` when the environment variable is unset.

Use `--no-plugins` or `HUMANISE_NO_PLUGINS=1` to disable all pack discovery for deterministic runs. The published schema is `schemas/plugin.schema.json`.

## What a pack can add

- `glossary`: preferred terms and avoided variants, reported by the linter in prose.
- `defined_terms`: protected terms locked by the meaning diff and linter. Preferred glossary terms are protected too.
- `house_style.lint_config` or `lint_config`: default em dash mode, cap, and lint profile. Project `VOICE.md` and `.humaniserc.json` override these defaults.
- `house_style.rules` or `lint_rules`: phrase or regular-expression lint checks with `warn` or `info` level.
- `specialists`: Markdown overlays stored inside the pack and read with `plugin specialist ID`.
- `profiles` or `page_modes`: named modes such as `landing-hero` or `about-page` with plain-word preferences, banned phrases, optional outcome and CTA cues, lint config, and Markdown guidance. Use `lint --plugin-profile pack-id:mode` or print the profile with `plugin profile pack-id:mode`.

Core lint profiles include `copywriting` and `website` alongside `general`, `methods`, `social`, `legal`, and `technical`.

Every pack declares `"humanise_api": "1"` and `schema_version` `1`. Optional marketplace metadata includes `author`, `license`, `homepage`, `repository`, `tags`, `tier`, `min_humanise_version`, and `compliance_scope`. Packs with unknown fields, escaping paths, symlinks, executable files, forbidden file names, blocked invisible or control characters, unsafe regex repetition, duplicate JSON keys, or scanner-unsafe wording fail verification.

## Commands

```bash
python scripts/humanise.py plugin list [--json]
python scripts/humanise.py plugin verify [PATH] [--json]
python scripts/humanise.py plugin init NAME --template glossary --dir PATH
python scripts/humanise.py plugin doctor [--json]
python scripts/humanise.py plugin specialist ID
python scripts/humanise.py --no-plugins lint draft.md
```

`plugin init` templates are `glossary`, `lint-rules`, `specialist-overlay`, and `extension`. `plugin verify --json` returns structured `errors` and `warnings` with `field`, `code`, `message`, and `suggested_fix` for agent repair loops. Extension-tier projects are metadata only for public discovery; their own CLI or MCP server imports `humanise_api` and `humanise_mcp`.

## External code

Code extensions use inverted control. Import `scripts/humanise_api.py` or individual public modules from an external package or MCP server; do not place executable code in a public skill folder. Public MCP composition uses `humanise_mcp.get_tool_definitions()` and `humanise_mcp.dispatch_tool(name, arguments)`. Full developer documentation is in `PLUGINS.md` at the repository root.
