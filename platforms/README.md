# Platform files

Pick your app. Each folder holds the exact file or folder to copy or upload, plus a short README with install and update steps.

The skill copies and web upload files in these folders are generated from `skills/humanise/` by `python scripts/install.py --platforms` (also run by `--gemini --zip`). Edit the source in `skills/humanise/`, not the generated copies. Each platform README is hand-written and stays in place when the generator runs.

| App | Repo folder | What is inside |
|---|---|---|
| Claude Desktop, claude.ai, and Cowork | `platforms/claude-desktop/` | Account plugin instructions and `humanise-plugin.zip` for manual upload |
| Claude Duet | `platforms/claude-duet/` | Account carry-over instructions |
| Claude Code | `platforms/claude-code/` | `.claude/skills/humanise/` and plugin marketplace steps |
| Codex | `platforms/codex/` | `.agents/skills/humanise/` |
| Cursor and Grok Build Agents Window | `platforms/cursor/` | `.cursor/skills/humanise/` |
| Grok CLI (Grok Build Terminal UI) | `platforms/grok-cli/` | `.grok/skills/humanise/` |
| OpenCode | `platforms/opencode/` | `.opencode/skills/humanise/` |
| Hermes Agent | `platforms/hermes/` | `.hermes/skills/humanise/` |
| Antigravity | `platforms/antigravity/` | `.agents/skills/humanise/` |
| Gemini web app | `platforms/gemini-web-app/` | Exact upload file `SKILL.md` |
| Grok web app | `platforms/grok-web-app/` | Exact upload file `SKILL.md` |

Every local skill folder works on Windows, macOS, and Linux. On Windows, `~` means `%USERPROFILE%` (PowerShell `$HOME`). The installers in the repository root handle all supported local tools at once; see [INSTALL.md](../INSTALL.md) for one-line installs, flags, checksums, backups, and uninstall.

Official platform documentation was checked on 2026-12-20. App menus change; update the matching platform README and the tests when a vendor changes a path or label.
