# Platform files

Pick your app. Each local app and most web apps have a folder with a short README and the exact file or folder to copy or upload. Local installs use the canonical skill folder `skills/humanise/`; the Python installer links other local roots to `.agents/skills/humanise` where supported. ChatGPT on the web and chats without skill support use the shared packages in `dist/`. Every platform guide follows the root README, including rule number one: Humanise never invents facts, names, numbers, or citations.

The web upload files in `platforms/gemini-web-app/` and `platforms/grok-web-app/` and the Claude plugin copy in `platforms/claude-desktop/` are generated from `skills/humanise/` and `dist/` by `python scripts/install.py --platforms` (also run by `--gemini --zip`). Local app folders contain instructions only; do not store a second skill copy there. Each platform README is hand-written and stays in place when the generator runs.

| App | Repo folder | What is inside |
|---|---|---|
| Claude Desktop, claude.ai, and Cowork | `platforms/claude-desktop/` | Account plugin instructions and `humanise-plugin.zip` for manual upload |
| Claude Duet | `platforms/claude-duet/` | Account carry-over instructions |
| Claude Code | `platforms/claude-code/` | Install and plugin marketplace steps; copy `skills/humanise` or use the installer |
| Codex | `platforms/codex/` | Install and usage steps; copy `skills/humanise` or use the installer, which also copies the TOML agents to `~/.codex/agents/` when Codex is detected or with `--project` |
| Cursor and Grok Build Agents Window | `platforms/cursor/` | Install and usage steps; copy `skills/humanise` or use the installer |
| Grok CLI (Grok Build Terminal UI) | `platforms/grok-cli/` | Install and usage steps; copy `skills/humanise` or use the installer |
| OpenCode | `platforms/opencode/` | Install and usage steps; copy `skills/humanise` or use the installer |
| Hermes Agent | `platforms/hermes/` | Install and usage steps; copy `skills/humanise` or use the installer |
| Antigravity | `platforms/antigravity/` | Install and usage steps; copy `skills/humanise` or use the installer |
| Gemini web app | `platforms/gemini-web-app/` | Exact upload file `SKILL.md` |
| Grok web app | `platforms/grok-web-app/` | Exact upload file `SKILL.md` |
| ChatGPT on the web (where Skills is enabled) | No app folder | Use `dist/humanise.zip` or the shared single-file web edition at `platforms/gemini-web-app/SKILL.md` |
| Portable Agent Plugins 1.1.0 clients | Repository root (`plugin.json` and `skills/humanise/`) | Load the repository folder as a plugin, or use `dist/humanise-plugin.zip` |
| Any chat without skill support | No app folder | Use `dist/humanise-prompt.md` |

Every local skill folder works on Windows, macOS, and Linux. On Windows, `~` means `%USERPROFILE%` (PowerShell `$HOME`). The installers in the repository root handle all supported local tools at once; see [INSTALL.md](../INSTALL.md) for one-line installs, flags, checksums, backups, and uninstall.

Official platform documentation was checked on 2026-12-21. App menus change; update the matching platform README, the claims register in [INSTALL.md](../INSTALL.md), and the tests when a vendor changes a path or label.
