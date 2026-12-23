# Humanise install instructions for AI agents

You are installing Humanise for a user. Read this whole file, choose the right route for their app, confirm the scope, install it, verify it, and tell them how to use it. Do not guess an app or write outside the scope the user approved.

The skill is a writing and source-integrity skill. It edits notes, drafts, or AI drafts into clear prose in the writer's voice and checks claims, quotes, and citations against supplied sources.

The repository is at `https://github.com/withkeshav/humanise`. If you need local copy paths and do not have a checkout, clone or download the repository into a temporary folder with the user's approval, for example `git clone --depth 1 https://github.com/withkeshav/humanise.git humanise-install`, then use the paths below from that folder. The one-line installers download the public release package and verify its checksum themselves and need no clone.

## 1. Find out where they will use it

Ask one short question if the app or environment is unclear: "Which app or coding tool do you want Humanise in?" Then match it to the routes below.

| Where the user works | Route |
|---|---|
| Claude Desktop, claude.ai, Cowork, or Claude Duet | Use the repository marketplace: **Plugins > Add > Add marketplace**, enter `withkeshav/humanise`, install **Humanise**, then tell the user to turn on **Sync automatically** or use **Check for updates**. If they cannot use the marketplace, give them `platforms/claude-desktop/humanise-plugin.zip` (or `dist/humanise-plugin.zip`) to upload as a plugin. A manual upload becomes a My Uploads plugin and needs manual replacement on updates. |
| Claude Code | Ask whether they want user scope or project scope. User scope: run `/plugin marketplace add withkeshav/humanise` then `/plugin install humanise --marketplace withkeshav/humanise` with their approval, or copy `skills/humanise` to `~/.claude/skills/humanise`. Project scope: copy it to `<project>/.claude/skills/humanise`. |
| Codex CLI or Codex IDE extension | Copy `skills/humanise` to `~/.agents/skills/humanise` for user scope or `<project>/.agents/skills/humanise` for project scope. Use `$humanise` or `/skills`. The repository installers also copy the eleven `humanise_*.toml` custom agents to `~/.codex/agents/` (or `$CODEX_HOME/agents/`) when Codex is detected or `--all` is used, and to `<project>/.codex/agents/` with `--project`. `npx` and `gh` skill installs do not copy custom agents. |
| Cursor or Grok Build Agents Window | Copy `skills/humanise` to `~/.cursor/skills/humanise` for user scope or `<project>/.cursor/skills/humanise` for project scope. |
| Grok CLI | Copy `skills/humanise` to `~/.grok/skills/humanise` for user scope or `<project>/.grok/skills/humanise` for project scope. |
| OpenCode | Copy `skills/humanise` to `~/.config/opencode/skills/humanise` for user scope or `<project>/.opencode/skills/humanise` for project scope. |
| Hermes Agent | Copy `skills/humanise` to `$HERMES_HOME/skills/humanise` when `HERMES_HOME` is set; otherwise use `~/.hermes/skills/humanise` on POSIX or `$HOME\AppData\Local\hermes\skills\humanise` on Windows. Project scope: `<project>/.hermes/skills/humanise`. Project skills need `hermes skills trust` once per repository. |
| Antigravity | Copy `skills/humanise` to `<project>/.agents/skills/humanise` or `~/.gemini/config/skills/humanise` for user scope. Its legacy `.agent/skills` path also works. |
| Gemini web app | You cannot upload from a URL for this app. Give the user `dist/core/SKILL.md` for a compact single-file option or `platforms/gemini-web-app/SKILL.md` for the fuller edition, and tell them to open **Customise > Skills > Create > Upload**, select that file, and use **More > Replace skill** on updates. |
| Grok web app | Give the user `dist/core/SKILL.md` or `platforms/grok-web-app/SKILL.md` to upload under **Skills**. Menu labels vary by build. |
| ChatGPT on the web where Skills is enabled | If the user can upload, give them `dist/humanise.zip` or `platforms/gemini-web-app/SKILL.md` and tell them to use **Plugins > Skills > Add > Upload from your computer**. Workspace eligibility and settings apply. If upload is unavailable, give them `dist/humanise-prompt.md` or `dist/core/SKILL.md` to paste into custom instructions or attach. |
| Any other agent or chat | Try `npx skills add withkeshav/humanise` or `gh skill install withkeshav/humanise humanise --agent <agent-id> --scope user` or `--scope project` if the user has Node.js 22.20 or GitHub CLI 2.90.0 or newer and approves the scope. Otherwise give them `platforms/README.md` and the closest matching folder. For a chat with no skill support, give them `dist/humanise-prompt.md`. |
| Local coding tools on Windows, macOS, or Linux | Prefer the repository installer. Ask for project scope or user-wide scope before running it. In a repository checkout, use `python scripts/install.py --project` for project scope, or `sh install.sh --source . --project` on macOS/Linux and `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Source . -Project` on Windows. For a user-wide install, use the one-line command below with explicit approval. |

## 2. Confirm scope before writing

- **Project scope** stays inside the user's project folder: `--project` with the repository installer, or a copy into `<project>/.claude/skills/`, `<project>/.agents/skills/`, `<project>/.grok/skills/`, `<project>/.cursor/skills/`, `<project>/.opencode/skills/`, or `<project>/.hermes/skills/`. Codex project scope also copies custom agents to `<project>/.codex/agents/`.
- **User-wide scope** writes into the user's home folder, such as `~/.agents/skills/humanise`, `~/.claude/skills/humanise`, `~/.config/opencode/skills/humanise`, `~/.gemini/config/skills/humanise`, `~/.cursor/skills/humanise`, `~/.grok/skills/humanise`, `$HERMES_HOME/skills/humanise` (or `~/.hermes/skills/humanise` / `$HOME\AppData\Local\hermes\skills\humanise`), or `$CODEX_HOME/agents/` (`~/.codex/agents/`).
- If a target config folder is a git repo, never stage, commit, or push it; report it to the user or rely on `~/.agents/skills` when supported.
- Before any user-wide install, any `--target DIR`, or any copy outside the current project, name the exact target folders and ask the user for explicit consent. Never run the user-wide installer silently.
- Ask for no passwords, tokens, or secrets. The installer only downloads the public release package or source archive from GitHub.

One-line installers for local coding tools, only with user approval:

- macOS, Linux, WSL, or Git Bash: `curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh`
- Windows PowerShell: `irm https://raw.githubusercontent.com/withkeshav/humanise/main/install.ps1 | iex`

Useful installer flags:

- `--project` writes project-local skill folders and `.codex/agents/humanise_*.toml`.
- `--all` installs every known user-wide folder (tool-specific folders link to the shared `~/.agents/skills/humanise` copy when supported), including Codex agents.
- `--update` refreshes every currently detected installed copy, Codex custom-agent folder, and `HERMES_HOME` copy without repeating the original flags.
- `--symlink` / `--link` links tool-specific folders to the shared `~/.agents/skills/humanise` canonical copy on POSIX and falls back to copying on Windows or unsupported filesystems; `--copy` forces independent copies.
- `--skip-git-repos` skips covered tool-specific folders inside a git repository when `~/.agents/skills/humanise` already covers that tool. Never stage or commit those folders.
- `--clean-legacy` removes only legacy `humanise` copies under `~/.gemini/skills/humanise` and `~/.gemini/antigravity/skills/humanise` after reporting them; the installer warns first and never deletes them silently.
- `--target DIR` installs only `DIR/humanise` and leaves Codex agents alone.
- `--backup` / `-Backup` saves the previous skill copy and existing `humanise_*.toml` Codex agents before replacing them.
- `--dry-run` / `-DryRun` prints targets, downloads nothing, and writes nothing.
- `--ref TAG` / `-Ref TAG` pins a release tag instead of the latest release. The default downloads the latest release asset and verifies its SHA-256 against `SHA256SUMS.txt`. Branch or commit refs download a source archive and verify only when a SHA-256 digest is also supplied.
- `--copy` makes the Python installer copy the skill into each target instead of linking other targets to `.agents/skills/humanise` where links are supported. The default links `.claude` and `.grok` project roots to `.agents`, and user-wide roots to `~/.agents/skills/humanise`, with automatic copy fallback.
- `--uninstall` removes installed skill copies and only files named `humanise_*.toml` in selected Codex agent folders. It leaves `VOICE.md`, other agents, and backups alone.
- `--print-mcp-config <opencode|claude|cursor|codex|antigravity|hermes>` prints a local MCP config snippet with the resolved Python executable and server path, then exits without writing.
- `--doctor` runs `humanise.py doctor` from the checkout; add `--json` for machine output. The installed copy has its own `scripts/humanise.py doctor` command and reports canonical copies, symlinks, version drift, Codex `.toml` status, legacy paths, git-tracked config folders, and `update_hint`.

### How updates work

Copied folders are not auto-updated by `npm` or `npx`. Refresh every detected install in one command from a checkout with `python scripts/install.py --update`, or with `sh install.sh --update` on macOS/Linux and `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Update` on Windows. If the user installed with `npx skills add withkeshav/humanise`, rerun `npx skills add withkeshav/humanise`, then copy `skills/humanise/agents/humanise_*.toml` to `~/.codex/agents/` (or `$CODEX_HOME/agents/`) for the Codex specialist agents. Manual Claude plugin and web uploads are replaced separately.

With `npx`, add `-g` only if the user approves a user-wide install; without it the install is project-local. With `gh`, use `--scope project` or `--scope user` only as approved.

## 3. Install and verify

1. Confirm the exact target folder or upload file with the user.
2. Run or copy the selected route. Do not skip `--backup` when replacing an existing install whose changes the user wants to keep.
3. Verify the installed `SKILL.md` exists in the target folder. For a local install, check its frontmatter says `name: humanise` and report the version shown there. If Python 3.9 or newer is available, run `python <installed-skill>/scripts/humanise.py doctor --json` and report whether it says `"healthy": true`. The installer prints the exact verify command and the installed copy also keeps standalone scripts with their original flags.
4. For browser-only apps, do not claim the skill is installed. Give the exact file to upload and the click path, and ask the user to confirm when it is uploaded.
5. Tell the user how to invoke it:
   - Claude Desktop, Cowork, Claude Duet, Claude Code plugin, Hermes, Antigravity, Grok CLI: ask for Humanise or use `/humanise` (Claude Code plugin uses `/humanise:humanise`).
   - Codex: `$humanise` or `/skills`.
   - OpenCode, Cursor, and other skills tools: ask to use the Humanise skill.
   - Gemini Apps, Grok web, ChatGPT web, claude.ai: say "Use the Humanise skill to edit this draft in my voice and check its citations."
6. Tell the user to restart or reload the app if Humanise does not appear. Updates replace installed copies only when the user reruns the installer or update command; copied folders are not auto-updated by `npm`/`npx`. For `npx skills` installs, rerun `npx skills add withkeshav/humanise` and add the Codex `.toml` agents separately. For manual web uploads, the user must upload the new file again.
7. If the user asks for a custom glossary, house style, lint rule, or specialist overlay, scaffold a declarative pack with `python <installed-skill>/scripts/humanise.py plugin init NAME --template glossary|lint-rules|specialist-overlay --dir <folder>`, edit only the pack data, and run `plugin verify <folder> --json` until it passes. Ask before writing into `~/.config/humanise/plugins/`. For local code, corpora, profiles, or LLM experiments, scaffold `--template extension` outside the public skill and follow `docs/FEATURE-ROUTING.md`.

## 4. If something goes wrong

- Do not invent paths or installed tool names. Read `platforms/README.md` and `docs/INSTALL.md` for exact current platform steps and the claims register.
- Do not collect analytics or ask for a draft before installation.
- Do not help hide AI involvement or remove AI-use records. If the user asks for that, say no and point them to clear prose and honest disclosure instead.
