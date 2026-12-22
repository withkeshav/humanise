# Antigravity

This folder explains how to install Humanise for Google Antigravity. The canonical skill folder is `skills/humanise/`.

The Antigravity path, the legacy `.agent/skills` folder, the 24,000-byte preload cap, Agent Plugins 1.1.0 support, and the `agy` validation commands were checked against the official documentation on 2026-12-22.

## Install the skill

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.gemini/config/skills
cp -R skills/humanise ~/.gemini/config/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.gemini\config\skills" | Out-Null
Copy-Item -Recurse -Force "skills\humanise" "$HOME\.gemini\config\skills\humanise"
```

For one project, copy `skills/humanise` to `<project>/.agents/skills/humanise` and commit it. Antigravity also reads `.agents/skills/` in each parent folder up to the repository root.

User-level skill locations in Antigravity are `~/.gemini/config/skills/` and `~/.agents/skills/`; `~/.gemini/config/skills/` takes precedence when both have the same name. The repository one-line installer writes the shared `~/.agents/skills/humanise` copy and adds `~/.gemini/config/skills/humanise` when Antigravity is detected. The installer and `humanise.py doctor` warn if legacy copies exist at `~/.gemini/skills/humanise` or `~/.gemini/antigravity/skills/humanise`; they never delete them silently. Remove them manually or run `python scripts/install.py --clean-legacy`.

## Portable plugin

The repository root is an Agent Plugins 1.1.0 package with `plugin.json`, `mcp.json`, `hooks.json`, and `skills/humanise/`. Antigravity App 2.39.0 and later support Agent Plugins 1.1.0. Validate and install from the repository root:

```bash
agy plugin validate .
agy plugin install .
agy plugin list
```

Use non-strict validation in this multi-tool repository. Antigravity reports an expected warning for `.mcp.json`, which belongs to Claude Code and is ignored by Antigravity, while root `mcp.json` is loaded under the Agent Plugins schema. For strict standalone validation, filter known multi-tool files with `agy plugin validate --json .` as shown in the Antigravity docs.

## Use

Invoke `/humanise` in the message box, or ask Antigravity to use the Humanise skill and let it load the skill automatically. The portable `SKILL.md` body fits Antigravity's 24,000-byte preloaded body limit and the references load separately.

## Update

Replace the installed `humanise` folder with a newer release, run `python scripts/install.py --update` (or `sh install.sh --update` / `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Update`) to refresh every detected copy, rerun the repository installer, or reinstall the portable plugin with `agy plugin install .`. Copied folders are not auto-updated by `npm` or `npx`. Reload the app or start a new session if the skill does not refresh.

Official docs checked 2026-12-22: https://antigravity.google/docs/skills , https://antigravity.google/docs/build-plugins/ , https://antigravity.google/docs/plugins/ , https://antigravity.google/docs/mcp/
