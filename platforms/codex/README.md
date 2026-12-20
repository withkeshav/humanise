# Codex

This folder carries the portable Humanise skill for Codex CLI, the Codex IDE extension, and ChatGPT desktop: `platforms/codex/.agents/skills/humanise/`. It includes `SKILL.md`, `references/`, `assets/`, `scripts/`, `LICENSE`, and the eleven Codex TOML subagents in `agents/`.

## Install

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.agents/skills
cp -R platforms/codex/.agents/skills/humanise ~/.agents/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
Copy-Item -Recurse -Force "platforms\codex\.agents\skills\humanise" "$HOME\.agents\skills\humanise"
```

For a project, copy `platforms/codex/.agents/skills/humanise` to `<project>/.agents/skills/humanise` and commit it. Codex scans `.agents/skills` in the current folder and each parent up to the repository root.

You can also use the repository one-line installer, `npx skills add withkeshav/humanise`, or `gh skill install withkeshav/humanise --agent codex --scope user` (or `--scope project`).

## Use

Start a new session. Type `$humanise`, or run `/skills` and pick `humanise`. Codex discovers the TOML specialist subagents in `agents/` automatically. In ChatGPT desktop, select the skill with `@humanise`.

## Update

Replace the installed `humanise` folder with a newer release, rerun the one-line installer, or use the package manager update command. Codex detects skill changes automatically; restart Codex if it does not appear.

Official docs: https://developers.openai.com/codex/skills
