# OpenCode

This folder explains how to install Humanise for OpenCode. The canonical skill folder is `skills/humanise/`.

## Install the skill

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.config/opencode/skills
cp -R skills/humanise ~/.config/opencode/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.config\opencode\skills" | Out-Null
Copy-Item -Recurse -Force "skills\humanise" "$HOME\.config\opencode\skills\humanise"
```

For one project, copy `skills/humanise` to `<project>/.opencode/skills/humanise` and commit it. OpenCode also reads `.claude/skills/` and `.agents/skills/` (and their global `~/.claude/skills/` and `~/.agents/skills/` compatibility folders), so the repository one-line installer, `npx skills add withkeshav/humanise`, or `gh skill install withkeshav/humanise humanise --agent opencode --scope user` (or `--scope project`, GitHub CLI 2.90.0 or later) works too.

## MCP server

The repository root `mcp.json` declares the local `humanise` stdio server for Agent Plugins clients. For OpenCode, run this from the repository root:

```bash
opencode mcp add humanise -- python3 mcp/humanise_mcp.py
opencode mcp list
```

You can also use the example in [`opencode.jsonc`](opencode.jsonc) or add the server to your `opencode.jsonc` under `mcp.servers`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "humanise": {
        "type": "local",
        "command": ["python3", "mcp/humanise_mcp.py"],
        "cwd": "."
      }
    }
  }
}
```

The server exposes four deterministic tools: `humanise_lint`, `humanise_meaning_diff`, `humanise_citation_audit`, and `humanise_patchwrite_check`.

## Plugin for post-edit prose linting

`platforms/opencode/plugin/` is a thin V2 `@opencode/plugin` adapter using `Plugin.define({ id, setup(ctx) { ... } })` and `ctx.tool.hook("execute.after", ...)`. It detects edit and write tools, resolves `python3` or `python`, runs `skills/humanise/scripts/lint.py` on prose files, appends compact findings to the tool result, and fails softly so a lint error never crashes a session.

Add the local plugin directory to `opencode.jsonc`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "plugins": ["./platforms/opencode/plugin"]
}
```

Alternatively, copy `platforms/opencode/plugin` to `.opencode/plugins/humanise` for automatic discovery. `opencode.jsonc` in this folder shows both the plugin and MCP entries together.

## Use

In an OpenCode session, ask for the Humanise skill by name, mention `@humanise` where the UI supports skill mentions, or describe the writing task and let the agent load the skill. All references and the eleven specialist playbooks are in the skill folder. The optional linter runs with `python .../scripts/lint.py <file>` when Python 3 is available.

## Update

Replace the installed `humanise` folder with a newer release or rerun the repository installer. Start a new OpenCode session if the skill list has not refreshed. Rebuild local plugin artifacts with `python scripts/install.py --platforms`.

Official docs checked 2026-12-22: https://opencode.ai/docs/skills/ , https://opencode.ai/docs/build/plugins/ , https://opencode.ai/docs/build/plugins/server/ , https://opencode.ai/docs/mcp-servers/
