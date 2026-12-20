# OpenCode

This folder carries the native OpenCode copy of Humanise: `platforms/opencode/.opencode/skills/humanise/`.

## Install

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.config/opencode/skills
cp -R platforms/opencode/.opencode/skills/humanise ~/.config/opencode/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.config\opencode\skills" | Out-Null
Copy-Item -Recurse -Force "platforms\opencode\.opencode\skills\humanise" "$HOME\.config\opencode\skills\humanise"
```

For one project, copy `platforms/opencode/.opencode/skills/humanise` to `<project>/.opencode/skills/humanise` and commit it. OpenCode also reads `.claude/skills/` and `.agents/skills/` (and their global `~/.claude/skills/` and `~/.agents/skills/` compatibility folders), so the repository one-line installer, `npx skills add withkeshav/humanise`, or `gh skill install withkeshav/humanise --agent opencode --scope user` (or `--scope project`) works too.

## Use

In an OpenCode session, ask for the Humanise skill by name, or describe the writing task and let the agent load the skill. All references and the eleven specialist playbooks are in the skill folder. The optional linter runs with `python .../scripts/lint.py <file>` when Python 3 is available.

## Update

Replace the installed `humanise` folder with a newer release or rerun the repository installer. Start a new OpenCode session if the skill list has not refreshed.

Official docs: https://opencode.ai/docs/skills/
