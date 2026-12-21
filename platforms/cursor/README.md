# Cursor and Grok Build Agents Window

This folder explains how to install Humanise for Cursor and the Grok Build Agents Window. The canonical skill folder is `skills/humanise/`.

## Install

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.cursor/skills
cp -R skills/humanise ~/.cursor/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.cursor\skills" | Out-Null
Copy-Item -Recurse -Force "platforms\cursor\.cursor\skills\humanise" "$HOME\.cursor\skills\humanise"
```

For one project, copy `skills/humanise` to `<project>/.cursor/skills/humanise`. In a monorepo, a nested `.cursor/skills/` folder is scoped to files inside that subfolder.

Cursor and Grok Build also read `.agents/skills/` and `~/.agents/skills/`, so the repository one-line installer or `gh skill install withkeshav/humanise humanise --agent cursor --scope user` (or `--scope project`) works too. The `gh` route needs GitHub CLI 2.90.0 or later. Personal skills in `~/.cursor/skills/` stay on your machine until you turn on **Sync Skills for Cloud Agents** under Settings > Agents > Context and Tools. Only `~/.cursor/skills/` syncs to Cloud Agents.

## Use

Open a chat and type `/` to pick `humanise`, use `/humanise`, or mention the skill in the request. You can also type `@` to attach it as context where available.

## Update

Replace the installed `humanise` folder with a newer release or rerun the repository installer. Restart the app if the updated skill does not appear.

Official docs checked 2026-12-21: https://cursor.com/docs/context/skills and https://docs.grok.com/build/agents-window/help/customization/skills
