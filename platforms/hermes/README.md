# Hermes Agent

This folder explains how to install Humanise for Hermes Agent. The canonical skill folder is `skills/humanise/`.

## Install the skill

Run these commands from the repository root.

User-wide on macOS, Linux, or WSL:

```bash
mkdir -p ~/.hermes/skills
cp -R skills/humanise ~/.hermes/skills/
```

User-wide on Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$HOME\.hermes\skills" | Out-Null
Copy-Item -Recurse -Force "skills\humanise" "$HOME\.hermes\skills\humanise"
```

If `HERMES_HOME` is set, use `$HERMES_HOME/skills/humanise` instead of `~/.hermes/skills/humanise`. When `HERMES_HOME` is unset, the default is `~/.hermes/skills/humanise` on macOS, Linux, and WSL and `$HOME\AppData\Local\hermes\skills\humanise` on Windows. `scripts/install.py`, `scripts/install.py --uninstall`, `scripts/install.py --print-mcp-config hermes`, `humanise.py doctor`, and `scripts/release_check.py --check-installed` all honour `HERMES_HOME`. The repository one-line installer also installs into the Hermes skills folder automatically.

For a project, copy the skill to `<project>/.hermes/skills/humanise` or `<project>/.agents/skills/humanise`, then run `hermes skills trust` once from inside the repository. Hermes does not load project skills from a clone until the repository is trusted.

## Portable plugin compatibility package

The repository root stays on Agent Plugins 1.1.0. Hermes v1.0.8 validates portable packages against Agent Plugins 1.0.0 and supports the portable subset of skills and stdio MCP servers, so `python scripts/install.py --platforms` (also run by `--gemini --zip`) generates a self-contained compatibility package at `platforms/hermes/plugin/`:

- `plugin.json` with the Agent Plugins 1.0.0 schema.
- `mcp.json` with the local `humanise` stdio server using the single-token `python` command.
- `mcp/humanise_mcp.py`, a compatibility launcher for the canonical server at `skills/humanise/scripts/humanise_mcp.py`, plus `skills/humanise/`.

Validate it locally from the repository root and check the JSON `security scan` detail is `safe`:

```bash
python scripts/install.py --platforms
hermes plugins validate platforms/hermes/plugin --json
```

The test suite checks the JSON fields, not only the exit code, and fails when `HUMANISE_REQUIRE_HERMES=1` is set without the scanner CLI. Wording in every shipped file under `skills/humanise/` and `platforms/hermes/plugin/` is also checked by a fast local regression test.

Hermes portable packages are disabled after installation unless enabled. Install the compatibility package subdirectory, never the repository root: `hermes plugins install withkeshav/humanise/platforms/hermes/plugin --no-enable`, then `hermes plugins enable humanise`. The repository root uses Agent Plugins 1.1.0, which Hermes 1.0.8 rejects for portable packages. Hermes namespaces plugin skills as `humanise:humanise`; portable hooks are not part of the Hermes 1.0.0 subset.

## Use

Verify the installed skill with `hermes skills list`, or type `/skills` in a chat. Invoke the skill as `/humanise Your task...` or ask Hermes to use the Humanise skill. Skills installed after a session starts take effect in a new session, or after `/reset` in the current one.

## Update

Replace the installed `humanise` folder with a newer release, rerun the repository installer, or run `python scripts/install.py --update` / `sh install.sh --update` / `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Update` to refresh every detected copy including `$HERMES_HOME`, or reinstall the compatibility package. Copied folders are not auto-updated by `npm` or `npx`. Check with `hermes skills list`; start a new session if the update is not visible.

Official docs checked 2026-12-22: https://hermesagent.com/docs/user-guide/features/skills , https://hermesagent.com/docs/guides/work-with-skills , https://hermes-agent.nousresearch.com/docs/guides/build-a-hermes-plugin/
