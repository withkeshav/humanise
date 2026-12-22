# Claude Code

This folder explains how to install Humanise for Claude Code. The canonical skill folder is `skills/humanise/` with `SKILL.md`, `references/`, `assets/`, `scripts/`, `LICENSE`, and generated Codex TOML files that other harnesses can use. For the eleven Claude Code specialist subagents, install the authored plugin from the repository marketplace.

## Recommended: plugin marketplace

```text
/plugin marketplace add withkeshav/humanise
/plugin install humanise --marketplace withkeshav/humanise
```

The one-step in-session `/plugin install ... --marketplace` form needs Claude Code 2.1.275 or later. The plugin gives you the skill, eleven subagents, the local MCP server, and the post-edit prose lint hook. Plugin skills are namespaced, so the slash command is `/humanise:humanise`. If you already have Claude Code open, run `/reload-plugins` or start a new session.

Marketplace auto-update is off by default for most third-party marketplaces; turn it on under `/plugin` > **Marketplaces**, or install the plugin on your claude.ai account and let Claude Code sync it at the next session start (terminal account sync needs 2.1.273 or later).

## Plugin components

The authored plugin includes:

- `.claude-plugin/plugin.json`, the Claude Code manifest.
- `.mcp.json`, which starts `mcp/humanise_mcp.py` with `${CLAUDE_PLUGIN_ROOT}` and exposes the local Humanise tools.
- `hooks/hooks.json`, which runs `skills/humanise/scripts/hook_runner.py --protocol claude-code` on `PostToolUse` for edit and write tools.
- `skills/humanise/`, `agents/`, and the portable root `plugin.json`, `mcp.json`, and `hooks.json` for Agent Plugins 1.1.0 clients.

Validate the plugin from the repository root:

```bash
claude plugin validate --strict .
```

MCP server validation requires Claude Code v2.1.281 or later. The validator checks the manifest, component paths, hooks, and `.mcp.json` server entries.

## Manual skill copy

Run these commands from the repository root. Copy the skill folder into your personal or project skills folder:

```bash
mkdir -p ~/.claude/skills
cp -R skills/humanise ~/.claude/skills/
```

Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force "skills\humanise" "$HOME\.claude\skills\humanise"
```

For one project, copy it to `<project>/.claude/skills/humanise` and commit it. On Windows, `~` means `%USERPROFILE%` in Explorer or `$HOME` in PowerShell.

This route installs the skill and all playbooks. The eleven plugin subagents, MCP server, and hook come from the plugin marketplace install. Invoke the skill with `/humanise` or let Claude load it from the description.

## Update

Rerun the repository one-line installer, update the plugin from `/plugin`, or replace the copied folder with a newer release. Run `/reload-plugins` or start a new session after an update.

Official docs checked 2026-12-22: https://code.claude.com/docs/en/skills , https://code.claude.com/docs/en/plugins/install , https://code.claude.com/docs/en/plugins/manifest-reference , https://code.claude.com/docs/en/hooks
