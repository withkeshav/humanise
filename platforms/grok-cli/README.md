# Grok CLI (Grok Build Terminal UI)

This folder explains how to install Humanise for the Grok CLI in the Grok Build Terminal UI. The canonical skill folder is `skills/humanise/`.

## Install

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.grok/skills
cp -R skills/humanise ~/.grok/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.grok\skills" | Out-Null
Copy-Item -Recurse -Force "platforms\grok-cli\.grok\skills\humanise" "$HOME\.grok\skills\humanise"
```

For one project, copy `skills/humanise` to `<project>/.grok/skills/humanise`. The Terminal UI finds `./.grok/skills/` by walking up to the repository root. It also reads `~/.grok/skills/` and the shared `~/.agents/skills/` folder; one-line installers and `gh skill install withkeshav/humanise humanise --agent grok --scope user` (GitHub CLI 2.90.0 or later) write a shared copy there. Grok also reads Claude Code skills and plugins for compatibility.

## Use

Run `/humanise` in the terminal interface, or open `/skills` to inspect loaded skills. The Agents Window, covered in `platforms/cursor/`, reads `.cursor/skills/` and `.agents/skills/`; user-level `~/.agents/skills/` works in both Grok surfaces.

## Update

Replace the installed `humanise` folder with a newer release or rerun the repository installer. Restart the session if the updated skill does not appear.

Official docs checked 2026-12-21: https://docs.grok.com/build/features/skills-plugins-marketplaces and https://docs.grok.com/build/agents-window/help/customization/skills
