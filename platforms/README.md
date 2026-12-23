# Platform files

Pick your app. Each local app and most web apps have a folder with a short README and the exact file or folder to copy or upload. Local installs use the canonical skill folder `skills/humanise/`; the Python installer links other local roots to `.agents/skills/humanise` where supported. ChatGPT on the web and chats without skill support use the shared packages in `dist/`. Every platform guide follows the root README, including rule number one: Humanise never invents facts, names, numbers, or citations.

The repository root is an Agent Plugins 1.1.0 package with `plugin.json`, `mcp.json`, and `hooks.json` for portable clients. Thin adapters live at `.claude-plugin/` for Claude Code, `.cursor-plugin/` for Cursor and Grok Build, and `platforms/opencode/plugin/` for OpenCode. Static manifests use the single-token `python` command for Windows compatibility; run `python scripts/install.py --print-mcp-config <app>` to print a local MCP config with the resolved absolute interpreter path and server path. Run `python skills/humanise/scripts/humanise.py doctor` to check both `python` and `python3` resolution, scripts, MCP reachability, and declarative plugin status.

**Humanise plugins:** public Humanise loads declarative data packs from `HUMANISE_PLUGIN_DIR` or `~/.config/humanise/plugins` for glossaries, protected terms, house style, custom lint rules, and specialist overlays. Use `humanise.py plugin list|verify|init|doctor` and `--no-plugins` safe mode. See [PLUGINS.md](../docs/PLUGINS.md) and [docs/PLUGIN-AUTHORING.md](../docs/PLUGIN-AUTHORING.md). Tier 2 extensions use inverted control through `humanise_api.py` and `humanise_mcp.get_tool_definitions()` / `dispatch_tool()`. Web uploads do not load local plugins.

The web upload files in `platforms/gemini-web-app/` and `platforms/grok-web-app/`, the Claude plugin copy in `platforms/claude-desktop/`, and the Hermes Agent Plugins 1.0.0 compatibility package in `platforms/hermes/plugin/` are generated from `skills/humanise/` and root manifests by `python scripts/install.py --platforms` (also run by `--gemini --zip`). Local app folders contain instructions only; do not store a second skill copy there. Each platform README is hand-written and stays in place when the generator runs.

## Compatibility matrix

| Platform | Skill and plugin | MCP and hooks | Deterministic extras |
|---|---|---|---|
| OpenCode | One-line installer, `npx`, or copy; V2 plugin in `platforms/opencode/plugin/` | `--print-mcp-config opencode`, local stdio server, post-edit lint plugin | Unified CLI; plugin discovers `python` or `python3` |
| Claude Code | Repository marketplace plugin; `/humanise:humanise`; manual skill copy | `.mcp.json`, `hooks/hooks.json`, plugin MCP and PostToolUse hook | Eleven specialist subagents and all CLI tools |
| Antigravity | Root Agent Plugins 1.1.0 package; `.agents/skills` or `~/.gemini/config/skills` | Root `mcp.json` and `hooks.json`; `agy plugin validate` and `agy plugin install` | Core edition is 21,229 bytes, under the 24 KB preload cap |
| Codex | `.agents/skills` or installer; Codex TOML agents copied to `~/.codex/agents/` or `.codex/agents/` | Root `mcp.json`; `$humanise` or `/skills` | Installer prints an exact `doctor` verify command |
| Cursor / Grok Build | `.cursor/skills` or installer; `.cursor-plugin/plugin.json` adapter | `.cursor-plugin/mcp.json` with `${CURSOR_PLUGIN_ROOT}` | Root `mcp.json` stays strictly Agent Plugins 1.1.0 |
| Hermes | `~/.hermes/skills` or installer | Generated `platforms/hermes/plugin/` with Agent Plugins 1.0.0 skills and stdio MCP | No portable hooks in Hermes 1.0.0; `hermes plugins validate` passes |
| Gemini & Grok Web | Core `dist/core/SKILL.md` at 21,229 bytes (21 KB) or full `SKILL.md` at 117,839 bytes (about 118 KB decimal, 115 KiB) | 3 domain packs under `dist/packs/` | Core for low-token chats; full edition for complete playbooks |
| CLI and Word `.docx` | Unified `humanise.py`; standalone scripts keep their flags | `lint`, `diff`, `audit`, `disclose`, `redline`, `hygiene`, `metadata`, `similarity`, `plugin`, `mcp`, `doctor` | Word Track Changes and margin comments; declarative plugins; Python 3.9 or newer |
| GitHub Actions SARIF | CI on Ubuntu and Windows with Python 3.9, 3.10, and 3.12 | SARIF 2.1.0 from `lint`, `diff`, and `audit`; `scripts/sarif_smoke.py` | Reproducible `release_check.py` gate |

| App | Repo folder | What is inside |
|---|---|---|
| Claude Desktop, claude.ai, and Cowork | `platforms/claude-desktop/` | Account plugin instructions and `humanise-plugin.zip` for manual upload |
| Claude Duet | `platforms/claude-duet/` | Account carry-over instructions |
| Claude Code | `platforms/claude-code/` | Plugin marketplace steps; plugin, `.mcp.json`, `hooks/hooks.json`, and manual skill copy |
| Codex | `platforms/codex/` | Install and usage steps; copy `skills/humanise` or use the installer, which also copies the TOML agents to `~/.codex/agents/` when Codex is detected or with `--project`; root portable plugin package |
| Cursor and Grok Build Agents Window | `platforms/cursor/` | Install and usage steps; `.cursor-plugin/` adapter with `${CURSOR_PLUGIN_ROOT}` MCP config |
| Grok CLI (Grok Build Terminal UI) | `platforms/grok-cli/` | Install and usage steps; copy `skills/humanise` or use the installer |
| OpenCode | `platforms/opencode/` | Install and usage steps, MCP command, and V2 plugin adapter in `platforms/opencode/plugin/` |
| Hermes Agent | `platforms/hermes/` | Install and usage steps plus generated Agent Plugins 1.0.0 compatibility package in `platforms/hermes/plugin/` |
| Antigravity | `platforms/antigravity/` | Install and usage steps; copy `skills/humanise` or use the installer |
| Gemini web app | `platforms/gemini-web-app/` | Exact upload file `SKILL.md` |
| Grok web app | `platforms/grok-web-app/` | Exact upload file `SKILL.md` |
| ChatGPT on the web (where Skills is enabled) | No app folder | Use `dist/humanise.zip`, `dist/core/SKILL.md`, or the shared single-file web edition at `platforms/gemini-web-app/SKILL.md` |
| Portable Agent Plugins 1.1.0 clients | Repository root (`plugin.json`, `mcp.json`, `hooks.json`, and `skills/humanise/`) | Load the repository folder as a plugin, or use `dist/humanise-plugin.zip` |
| Any chat without skill support | No app folder | Use `dist/humanise-prompt.md` or `dist/core/SKILL.md` |

Every local skill folder works on Windows, macOS, and Linux. On Windows, `~` means `%USERPROFILE%` (PowerShell `$HOME`). The installers in the repository root handle all supported local tools at once; see [INSTALL.md](../docs/INSTALL.md) for one-line installs, flags, checksums, backups, and uninstall.

Official platform documentation was checked on 2026-12-21 and 2026-12-22. App menus change; update the matching platform README, the claims register in [INSTALL.md](../docs/INSTALL.md), and the tests when a vendor changes a path or label.
