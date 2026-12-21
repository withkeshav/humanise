# Hermes Agent

This folder explains how to install Humanise for Hermes Agent. The canonical skill folder is `skills/humanise/`.

## Install

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.hermes/skills
cp -R skills/humanise ~/.hermes/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.hermes\skills" | Out-Null
Copy-Item -Recurse -Force "platforms\hermes\.hermes\skills\humanise" "$HOME\.hermes\skills\humanise"
```

If `HERMES_HOME` is set, use `$HERMES_HOME\skills\humanise` instead. The repository one-line installer also installs into the Hermes skills folder automatically.

For a project, copy the skill to `<project>/.hermes/skills/humanise` or `<project>/.agents/skills/humanise`, then run `hermes skills trust` once from inside the repository. Hermes does not load project skills from a clone until the repository is trusted.

## Use

Verify the install with `hermes skills list`, or type `/skills` in a chat. Invoke the skill as `/humanise Your task...` or ask Hermes to use the Humanise skill. Skills installed after a session starts take effect in a new session, or after `/reset` in the current one.

## Update

Replace the installed `humanise` folder with a newer release or rerun the repository installer. Check with `hermes skills list`; start a new session if the update is not visible.

Official docs checked 2026-12-21: https://hermesagent.com/docs/user-guide/features/skills and https://hermesagent.com/docs/guides/work-with-skills
