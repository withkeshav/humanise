# Codex

This folder explains how to install the portable Humanise skill for Codex CLI and the Codex IDE extension. The canonical skill folder is `skills/humanise/`. It includes `SKILL.md`, `references/`, `assets/`, `scripts/`, `LICENSE`, and eleven generated Codex TOML custom-agent files in `agents/`. Codex does not load custom agents from a skill's `agents/` folder: the repository installers copy the `humanise_*.toml` files to `~/.codex/agents/` when Codex is detected or `--all` is used, and to `.codex/agents/` with `--project`.

## Install the skill

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL (or use `sh install.sh` / `python scripts/install.py` from a clone):

```bash
mkdir -p ~/.agents/skills ~/.codex/agents
cp -R skills/humanise ~/.agents/skills/
cp skills/humanise/agents/humanise_*.toml ~/.codex/agents/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "skills\humanise" "$HOME\.agents\skills\humanise"
New-Item -ItemType Directory -Force "$HOME\.codex\agents" | Out-Null
Copy-Item -Path "skills\humanise\agents\humanise_*.toml" -Destination "$HOME\.codex\agents" -Force
```

For a project, copy `skills/humanise` to `<project>/.agents/skills/humanise` and the TOML agent files to `<project>/.codex/agents/`, then commit both. Codex scans `.agents/skills` in the current folder and each parent up to the repository root.

You can also use the repository one-line installer, `python scripts/install.py`, `npx skills add withkeshav/humanise`, or `gh skill install withkeshav/humanise humanise --agent codex --scope user` (or `--scope project`). The `gh` route needs GitHub CLI 2.90.0 or later; `npx` needs Node.js 22.20 or later. The `npx` and `gh` routes install the skill only, not the custom agents; copy `humanise_*.toml` to `$CODEX_HOME/agents/` (`~/.codex/agents/` when `CODEX_HOME` is unset) manually if you use them, or rerun `npx skills add withkeshav/humanise` and add the TOMLs. The repository installers copy the custom agents automatically to `$CODEX_HOME/agents/` when Codex is detected or `--all` is used, and to `.codex/agents/` with `--project`. They replace only `humanise_*.toml`, support `--backup`/`-Backup` and `--dry-run`/`-DryRun`, and remove only `humanise_*.toml` files on uninstall. `humanise.py doctor` checks `$CODEX_HOME/agents/` when Codex is detected and reports missing, outdated, or unexpected `humanise_*.toml` files with the exact copy command.

## Portable plugin

The repository root is an Agent Plugins 1.1.0 package with `plugin.json`, `mcp.json`, `hooks.json`, and `skills/humanise/`. Codex supports portable root `plugin.json`, `skills/`, and `mcp.json`, and accepts `.codex-plugin/plugin.json` or `extensions.com.openai` for OpenAI-specific metadata. This repository keeps the portable root manifest canonical and does not ship a separate Codex marketplace manifest. With Codex CLI, use `npx skills add withkeshav/humanise` for skill installation, or `codex plugin marketplace add <owner/repo>` for a repository that provides `.agents/plugins/marketplace.json`.

## Use

Start a new session. Type `$humanise`, or run `/skills` and pick `humanise`. The `humanise_*.toml` custom agents load from `~/.codex/agents/` or `.codex/agents/`; check `/agent` or Codex's agent list after updating if they do not appear. The local MCP server is declared in root `mcp.json` for portable plugin clients. In ChatGPT desktop, type `@` to select a skill where skills are available; local `~/.agents/skills/` loading is documented for Codex CLI and the IDE extension, not for ChatGPT desktop.

## Update

Replace the installed `humanise` folder and `humanise_*.toml` agents with a newer release, rerun the repository installer, or run `python scripts/install.py --update` / `sh install.sh --update` / `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Update` to refresh every detected copy. Copied folders are not auto-updated by `npm` or `npx`; package manager update commands update the skill only. Codex detects skill changes automatically; restart Codex if it does not appear.

Official docs checked 2026-12-22: https://developers.openai.com/codex/skills , https://developers.openai.com/codex/skills-and-plugins , https://developers.openai.com/plugins/build/plugins , https://learn.chatgpt.com/docs/agent-configuration/subagents
