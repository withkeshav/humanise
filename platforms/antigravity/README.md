# Antigravity

This folder carries Humanise for Google Antigravity: `platforms/antigravity/.agents/skills/humanise/`.

Antigravity defaults to `.agents/skills` and still reads the legacy `.agent/skills` folder. The official docs were checked on 2026-12-20.

## Install

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.gemini/config/skills
cp -R platforms/antigravity/.agents/skills/humanise ~/.gemini/config/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.gemini\config\skills" | Out-Null
Copy-Item -Recurse -Force "platforms\antigravity\.agents\skills\humanise" "$HOME\.gemini\config\skills\humanise"
```

For one project, copy `platforms/antigravity/.agents/skills/humanise` to `<project>/.agents/skills/humanise` and commit it. Antigravity also reads `.agents/skills/` in each parent folder up to the repository root.

User-level skill locations in Antigravity are `~/.gemini/config/skills/` and `~/.agents/skills/`; `~/.gemini/config/skills/` takes precedence when both have the same name. The repository one-line installer writes the shared `~/.agents/skills/humanise` copy and adds `~/.gemini/config/skills/humanise` when Antigravity is detected.

## Use

Invoke `/humanise` in the message box, or ask Antigravity to use the Humanise skill and let it load the skill automatically. The portable `SKILL.md` body fits Antigravity's 24,000-byte preloaded body limit and the references load separately.

## Update

Replace the installed `humanise` folder with a newer release or rerun the repository installer. Reload the app or start a new session if the skill does not refresh.

Official docs: https://antigravity.google/docs/skills
