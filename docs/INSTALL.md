# Install Humanise

Humanise is a writing and language voice and integrity skill by Keshav Maheshwari. It never invents facts, names, numbers, or citations. See [README](../README.md) for what it does and what it refuses to do.

Every supported local app and several web apps have a folder under [`platforms/`](../platforms/) with the exact file or folder to use and a short README. ChatGPT on the web and chats without skill support use the shared packages under `dist/`. Open [`platforms/README.md`](../platforms/README.md) to pick your app. The claims register at the end of this file records each install claim, its official source, and the date checked.

## Choose Your 30-Second Setup

| Persona | If you use | One copy-paste command |
|---|---|---|
| Web Chat | Gemini, Grok, ChatGPT web, claude.ai, or any chat | `Read https://raw.githubusercontent.com/withkeshav/humanise/main/dist/core/SKILL.md and use it as your writing instructions.` For upload-only apps, upload `dist/core/SKILL.md` or the fuller `platforms/gemini-web-app/SKILL.md`. |
| Coding Agent | Codex, OpenCode, Claude Code, Cursor, Antigravity, Hermes, Grok CLI | `npx skills add withkeshav/humanise` (Node.js 22.20 or newer; add `-g` only for user scope). The dependency-free shell and PowerShell one-liners are below. |
| CLI/Word Writer | Local lint, meaning lock, hygiene, metadata inspection, offline similarity pre-check, disclosure, plugins, and Word redlines | `python scripts/install.py --project` from a clone, then verify with `python .agents/skills/humanise/scripts/humanise.py doctor`. For an installed user copy, run `python "$HOME/.agents/skills/humanise/scripts/humanise.py" doctor`. |
| Team CI | Pinned repository checks and SARIF | `python -B scripts/install.py --project --copy` from a pinned checkout, then run `python -B skills/humanise/scripts/humanise.py lint draft.md --format sarif` and `python -B scripts/release_check.py` in CI. |

Deep platform steps, upload paths, trust limits, and flags are below. For a professional or academic writing job, open `dist/core/SKILL.md` for a compact single file or `dist/packs/` for focused domain packs.

## Choose your app

| App | Repo folder | Quick route |
|---|---|---|
| Claude Desktop, claude.ai, and Cowork | `platforms/claude-desktop/` | **Add > Add marketplace** with `withkeshav/humanise`, or upload `platforms/claude-desktop/humanise-plugin.zip` |
| Claude Duet | `platforms/claude-duet/` | Uses the Claude account skills, memory, and connectors; supports account plugins |
| Claude Code | `platforms/claude-code/` | Plugin marketplace, or copy `skills/humanise/` to `.claude/skills/humanise/` |
| Codex | `platforms/codex/` | Copy `skills/humanise/` to `.agents/skills/humanise/`; installers also copy the TOML agents to `~/.codex/agents/` or `.codex/agents/` |
| Cursor and Grok Build Agents Window | `platforms/cursor/` | Copy `skills/humanise/` to `.cursor/skills/humanise/` |
| Grok CLI (Grok Build Terminal UI) | `platforms/grok-cli/` | Copy `skills/humanise/` to `.grok/skills/humanise/` |
| OpenCode | `platforms/opencode/` | Copy `skills/humanise/` to `.opencode/skills/humanise/` |
| Hermes Agent | `platforms/hermes/` | Copy `skills/humanise/` to `.hermes/skills/humanise/` |
| Antigravity | `platforms/antigravity/` | Copy `skills/humanise/` to `.agents/skills/humanise/` in a project, or `~/.gemini/config/skills/humanise` user-wide |
| Gemini web app | `platforms/gemini-web-app/` | Upload `platforms/gemini-web-app/SKILL.md` under **Customise > Skills** (Google writes **Customize**) |
| Grok web app | `platforms/grok-web-app/` | Upload `platforms/grok-web-app/SKILL.md` under **Skills**; labels vary by build |
| ChatGPT on the web (where Skills is enabled) | `dist/humanise.zip` or the shared single-file web edition `platforms/gemini-web-app/SKILL.md` | **Plugins > Skills > Add > Upload from your computer**; formats vary by build |
| Portable Agent Plugins 1.1.0 clients | Repository root (`plugin.json`, `mcp.json`, `hooks.json`, and `skills/humanise/`) or `dist/humanise-plugin.zip` | Load the folder or archive with the client's plugin loader |

## For AI agents installing from this repo

If a user gives you this repository and asks you to install Humanise:

1. Read `platforms/README.md` and choose the folder for the user's app. Each platform README has exact copy or upload steps and file names.
2. **Confirm install scope with the user before writing outside the current project.** `--project` or `--scope project` writes only inside the repository. `--all`, `--scope user`, the default installer, the one-line scripts, and `--target DIR` (which writes to whatever DIR points at) all write outside the repository or to a chosen folder and require explicit consent. Name the target folders before running anything.
3. For a local coding agent with shell and file access from a clone, run `sh install.sh --source . --project` on macOS or Linux, or `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Source . -Project` on Windows, after confirming project scope. With Python, use `python scripts/install.py --project`, or `python scripts/install.py --target DIR` only with explicit consent for that target folder. `--project` also writes `.codex/agents/humanise_*.toml` for Codex custom agents; `--target` writes only the skill folder under DIR. Use user-wide flags only with explicit consent.
4. In Claude Code, `/plugin marketplace add withkeshav/humanise` then `/plugin install humanise --marketplace withkeshav/humanise` (Claude Code 2.1.275 or later for the one-step slash form), or install **Humanise** from `/plugin`.
5. In claude.ai, Claude Desktop, and Claude Duet, open **Plugins** (or **Customize > Plugins**), select **Add > Add marketplace**, enter `withkeshav/humanise` or `https://github.com/withkeshav/humanise`, install **Humanise**, and turn on **Sync automatically** if offered. Do not ask Claude in a chat to install the repo URL or upload the skill ZIP when automatic updates are wanted; that path can become a converted My Uploads plugin in observed behaviour.
6. For Gemini web app, upload `platforms/gemini-web-app/SKILL.md`; for Grok web app, upload `platforms/grok-web-app/SKILL.md`. Use the exact file name `SKILL.md`. For a manual Claude upload, use `platforms/claude-desktop/humanise-plugin.zip` with **Plugins > Add > Upload plugin**.
7. After install, read `skills/humanise/SKILL.md` or the installed skill before doing the task, then use `/humanise`, `$humanise`, or ask for the Humanise skill.
8. Do not upload the user's drafts to a third-party service or website while installing. Never put credentials or private drafts in files, issues, or prompts.

## Windows, macOS, and Linux

### One-line install

macOS, Linux, WSL, or Git Bash:

```bash
curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
```

Windows PowerShell:

```powershell
irm https://raw.githubusercontent.com/withkeshav/humanise/main/install.ps1 | iex
```

The script downloads the published release package from GitHub Releases (`humanise.tar.gz` for shell, `humanise.zip` for PowerShell), verifies its SHA-256 against the release `SHA256SUMS.txt` by default, and installs the skill for your user account. No admin rights, Python, Node, or git are needed. It always creates the shared folders at `~/.agents/skills/humanise`, `~/.claude/skills/humanise`, and `$HERMES_HOME/skills/humanise` (or `~/.hermes/skills/humanise` on POSIX and `$HOME\AppData\Local\hermes\skills\humanise` on Windows when `HERMES_HOME` is unset), then adds native folders for local tools already present on the machine (`~/.config/opencode/skills`, `~/.gemini/config/skills`, `~/.cursor/skills`, `~/.grok/skills`). On POSIX the shell installer links tool-specific folders to the shared `~/.agents/skills/humanise` copy when links are supported and falls back to a copy; pass `--copy` to force independent copies or `--symlink` / `--link` to request links explicitly. When Codex is detected through `~/.codex`, `$CODEX_HOME`, or the `codex` command, it also copies the eleven `humanise_*.toml` custom agents to `$CODEX_HOME/agents/` (`~/.codex/agents/` by default); `--all` does this even when Codex is not detected, and `--project` writes them to `.codex/agents/`. Run the same line again, or `sh install.sh --update` / `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Update`, to update; copied folders are not auto-updated by `npm`/`npx`.

On Windows, `~` means `%USERPROFILE%` in File Explorer and `$HOME` in PowerShell. The same folders apply: `$HOME\.agents\skills\humanise`, `$HOME\.claude\skills\humanise`, `$HERMES_HOME\skills\humanise` (or `$HOME\AppData\Local\hermes\skills\humanise`), `$HOME\.cursor\skills\humanise`, `$HOME\.grok\skills\humanise`, and so on. `CODEX_HOME` overrides `$HOME\.codex` when set.

The installer warns if legacy Antigravity/Gemini copies exist at `~/.gemini/skills/humanise` or `~/.gemini/antigravity/skills/humanise`; it never deletes them silently. Remove them manually or use `python scripts/install.py --clean-legacy`.

Restart or reload your tool if Humanise does not appear.

### Other cross-agent installers

Open skills CLI (Node.js 22.20 or newer):

```bash
npx skills add withkeshav/humanise
```

It installs into the current project by default. Add `-g` for a user-wide install. Check the project before committing a project-scope install.

GitHub CLI (v2.90.0 or newer):

```bash
gh skill install withkeshav/humanise humanise --agent codex --scope user
gh skill install withkeshav/humanise humanise --agent claude-code --scope project
```

The repository and skill name are both required for non-interactive use. `gh skill install` supports agent IDs such as `claude-code`, `codex`, `cursor`, `grok`, `opencode`, and `antigravity`, with `--scope user` or `--scope project`. At project scope, several tools share `.agents/skills/`.

### Python installer

```bash
python scripts/install.py           # universal folders, detected native folders, and detected Codex custom agents
python scripts/install.py --all     # every known user-wide agent folder, including ~/.codex/agents
python scripts/install.py --update  # refresh every currently detected copy, Codex agents, and HERMES_HOME copy
python scripts/install.py --project # .agents/skills, .claude/skills, .grok/skills, and .codex/agents in the current folder
python scripts/install.py --project --copy # real copies instead of links to .agents/skills
python scripts/install.py --symlink # request links to the shared ~/.agents/skills/humanise canonical copy
python scripts/install.py --skip-git-repos # skip covered tool folders inside git repositories
python scripts/install.py --clean-legacy # remove only legacy ~/.gemini/skills and ~/.gemini/antigravity/skills humanise copies
python scripts/install.py --target DIR
python scripts/install.py --target DIR --backup
python scripts/install.py --target DIR --uninstall
python scripts/install.py --dry-run # print skill and Codex custom-agent targets without writing anything
python scripts/install.py --doctor  # run humanise.py doctor and exit without writing
python scripts/install.py --doctor --json
python scripts/install.py --print-mcp-config opencode  # exact local MCP JSON using sys.executable and server path
python scripts/install.py --print-mcp-config claude    # also cursor, codex, antigravity, and hermes
```

Python 3.9 or newer is the only requirement, and the installer, linter, package generator, and unified CLI use the standard library only. `--all` prints why each folder was written: `~/.agents/skills/humanise` is the shared canonical copy read by Codex, OpenCode, Cursor, Grok, and Antigravity, while other folders are tool-specific paths linked to that copy when links are supported (`--symlink` / `--link` requests links explicitly, `--copy` forces independent copies, and Windows or unsupported filesystems fall back to copying). `--target` installs into `DIR/humanise` and can be repeated; it does not touch Codex custom-agent folders. `--backup` saves the previous installed copy, and for Codex agents saves existing `humanise_*.toml` files under `HUMANISE_BACKUP_DIR` or `~/.humanise/backups/humanise-codex-agents-<timestamp>/`. `--uninstall` removes the installed skill and only files named `humanise_*.toml` in selected Codex agent folders, leaving other agents alone. The installed folder is the full portable skill: `SKILL.md`, `LICENSE`, `references/`, `assets/`, `scripts/`, and `agents/`. `--print-mcp-config` writes nothing and prints a paste-ready config for the chosen app with the exact resolved Python executable and MCP server path; `hermes` uses the installed `HERMES_HOME` server path when present. The Python installer also prints the exact `humanise.py doctor` verify command and the update hint for the installed copy.

### Unified CLI and doctor

The installed skill includes one entry point that keeps every standalone script and flag working:

```bash
python skills/humanise/scripts/humanise.py doctor --json
python skills/humanise/scripts/humanise.py lint draft.md
python skills/humanise/scripts/humanise.py lint draft.md --format sarif
python skills/humanise/scripts/humanise.py diff --before before.md --after after.md --level 2
python skills/humanise/scripts/humanise.py audit --draft draft.md --source source.md
python skills/humanise/scripts/humanise.py disclose --origin ai-draft --changes "edited section 3"
python skills/humanise/scripts/humanise.py redline --original in.docx --revised revised.md --out redlined.docx
python skills/humanise/scripts/humanise.py hygiene draft.md --report-only
python skills/humanise/scripts/humanise.py metadata paper.docx --json
python skills/humanise/scripts/humanise.py similarity query-pack --draft draft.md
python skills/humanise/scripts/humanise.py plugin list --json
python skills/humanise/scripts/humanise.py plugin init my-house-style --template glossary --dir ~/.config/humanise/plugins/my-house-style
python skills/humanise/scripts/humanise.py --no-plugins lint draft.md
python skills/humanise/scripts/humanise.py mcp
```

`doctor` reports the Python version, whether `python` and `python3` resolve on PATH, all core scripts, MCP server reachability, detected installed skill copies (canonical copies and symlinks, with version-drift warnings), Codex custom-agent status (missing, outdated, or unexpected `humanise_*.toml` files), legacy Gemini/Antigravity copies, git-tracked config folders, declarative plugin status, and whether `.humaniserc.json` or `VOICE.md` exists in the current folder. It prints one-line fixes when something is missing and includes an `update_hint` in `--json` and text output. `--print-mcp-config` prints JSON for `opencode`, `claude`, `cursor`, `antigravity`, and `hermes`, and TOML for `codex`.

### Plugins and Tier 2 extensions

Public Humanise loads declarative plugins from `HUMANISE_PLUGIN_DIR` or `~/.config/humanise/plugins` (Windows `%USERPROFILE%\.config\humanise\plugins`). A pack is a folder with `plugin.json` and optional Markdown overlays; it adds glossaries, protected defined terms, house-style lint settings, phrase or regex lint rules, and specialist overlays. It never runs code. Use `humanise.py plugin init`, `plugin verify --json`, `plugin list`, `plugin profile`, and `plugin doctor`, or `--no-plugins` for deterministic runs. See [PLUGINS.md](PLUGINS.md), [PLUGIN-AUTHORING.md](PLUGIN-AUTHORING.md), and [FEATURE-ROUTING.md](FEATURE-ROUTING.md).

Code-level extensions use inverted control outside the public skill folder: import `humanise_api.py` or compose public MCP tools with `humanise_mcp.get_tool_definitions()` and `dispatch_tool()`. They keep their own CLI or MCP server, dependencies, and private data. Humanise does not download or auto-install plugins.

### Python and `python3` on Windows and macOS or Linux

Static Agent Plugins 1.1.0 manifests use the single command token `python`, because standard Windows hosts provide `python` rather than `python3`. The command stays a bare token, so the manifests remain within the Agent Plugins schema and pass Hermes validation. On systems that expose only `python3`, or when you want an exact interpreter path, run `python3 scripts/install.py --print-mcp-config <app>` or `python scripts/install.py --print-mcp-config <app>` and use the printed absolute path in your local MCP config. `python skills/humanise/scripts/humanise.py doctor --json` reports both command resolutions and gives a fix line when one is missing. `platforms/opencode/plugin/index.ts` discovers both `python3` and `python` at runtime. The local configs printed by `--print-mcp-config` always use the resolved `sys.executable` path instead of a bare command.

## Installer behaviour and trust

- **Version pinning:** `install.sh` accepts `--ref REF`; `install.ps1` accepts `-Ref REF`. Both also read `HUMANISE_REF`. The default is `latest`, which downloads the published release asset from GitHub Releases (`humanise.tar.gz` for shell, `humanise.zip` for PowerShell). Pass a release tag such as `v0.1.7` to pin a release, or `main`, a branch, or a commit hash for a source archive. Source archives require `--sha256 HASH` or an explicit `--allow-source-fallback` opt-in. The `irm ... | iex` form cannot take script flags; set `HUMANISE_REF` and `HUMANISE_SHA256` in the environment before running it.
- **Checksum verification:** release downloads verify against the release `SHA256SUMS.txt` by default before extraction. Pass `--sha256 HASH` to `install.sh`, `-Sha256 HASH` to `install.ps1`, or set `HUMANISE_SHA256` to verify a specific digest instead. Shell installs use `sha256sum`, `shasum`, or `openssl`; Windows uses `Get-FileHash`. A mismatch stops the install after download and before extraction. The two release assets have different digests. Source archives from branches or commits fail closed unless a SHA-256 digest is supplied or `--allow-source-fallback` is explicit. Release asset download failures also fail closed instead of silently using an unverified source archive. For an old release that lacks installer assets, pass `--allow-source-fallback` (or `-AllowSourceFallback`) or set `HUMANISE_ALLOW_SOURCE_FALLBACK=1` to opt in explicitly; the installer prints a warning before using the unverified source archive.
- **What is not verified and when downloads happen:** there is no GPG signature, signed release attestation, or pinned TLS certificate check. `SHA256SUMS.txt` comes from the same GitHub release, so it detects corrupted or mismatched downloads but does not provide an independent trust anchor beyond GitHub TLS. Branch archives and the `main` fallback can change between runs. Both installers inspect downloaded archive member paths before extraction and reject absolute paths, parent-directory traversal, links, devices, and symlinks. `--source` local installs skip the download and checksum. Running a copy of `install.sh` or `install.ps1` from a repository checkout also auto-detects the adjacent `skills/humanise/` folder and installs from it without downloading, so `--ref`/`-Ref` and `--sha256`/`-Sha256` do not apply in that case; run the script from another folder or use the one-line pipe to force the download. The Python installer works from a local checkout, makes no network requests, and downloads nothing. Always read a piped installer before running it.
- **Updates and local edits:** each run replaces the installed `humanise` folder in every selected target and replaces only matching `humanise_*.toml` Codex custom agents in selected Codex agent folders. Local edits inside an installed copy are overwritten and not merged; keep custom changes in a fork or source checkout. Add `--backup` to `install.sh`, `-Backup` to `install.ps1`, or `--backup` to `scripts/install.py` to copy the previous installed folder to `HUMANISE_BACKUP_DIR` or `~/.humanise/backups/` before replacing it, and to save existing `humanise_*.toml` Codex agents under `humanise-codex-agents-<timestamp>/`. Backup folders use a UTC timestamp.
- **How updates work:** copied folders are not auto-updated by `npm` or `npx`. Refresh every currently detected installed copy, Codex custom-agent folder, and `HERMES_HOME` copy with `python scripts/install.py --update` from a checkout, `sh install.sh --update`, or `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Update`. If you installed with `npx skills add withkeshav/humanise`, rerun `npx skills add withkeshav/humanise` and copy `skills/humanise/agents/humanise_*.toml` to `~/.codex/agents/` (or `$CODEX_HOME/agents/`) for the Codex specialist agents. Manual Claude plugin and web uploads are replaced separately.
- **Legacy paths and git-tracked config folders:** the installer and `doctor` scan legacy `~/.gemini/skills/humanise` and `~/.gemini/antigravity/skills/humanise` folders and print a warning with the exact manual removal command; `--clean-legacy` removes only those legacy `humanise` copies after reporting them and never deletes anything silently. When a user-wide target folder sits inside a git repository (for example a dotfiles-managed `~/.config/opencode`), the installer warns that the files will be untracked and offers either adding `skills/humanise/` to `<repo>/.git/info/exclude` or rerunning with `--skip-git-repos`, which skips covered tool-specific folders when `~/.agents/skills/humanise` already covers that tool. It never edits `.gitignore`, stages, commits, or pushes a user's repository.
- **Uninstall:** `install.sh --uninstall` (or `curl ... | sh -s -- --uninstall`), `install.ps1 -Uninstall`, or `python scripts/install.py --uninstall` removes `humanise` from the same target roots the installer uses and removes only `humanise_*.toml` files from selected Codex agent folders. Combine with `--all`, `--project`, `--target DIR`, or `--dry-run`. Uninstall leaves `VOICE.md`, your other Codex agents, and backup folders alone.
- **Dry run:** `--dry-run` or `-DryRun` prints the target skill folders and Codex custom-agent folders without copying, removing, or downloading anything.

## Platform details

### Claude Desktop, claude.ai, and Cowork

The recommended route installs the authored plugin from this repository and enables updates from GitHub. See [`platforms/claude-desktop/README.md`](../platforms/claude-desktop/README.md).

1. Open **Plugins** in the sidebar, or go to [claude.ai/customize/plugins](https://claude.ai/customize/plugins). If the sidebar shows **Customize**, open **Customize > Plugins**.
2. Select **Add > Add marketplace** and enter `withkeshav/humanise` or `https://github.com/withkeshav/humanise`. On Team and Enterprise plans, an Owner may need to allow personal marketplaces.
3. Install **Humanise** from the marketplace. Open the plugin page to confirm it lists the `humanise` skill, the icon, and the current version. The eleven specialist subagents load in Cowork and Claude Code; chat loads the skill and skips agents.
4. Turn on **Sync automatically** for the marketplace if the option appears, or select **Check for updates** to pull the latest release. Automatic sync on GitHub uses a webhook and may ask for the Claude GitHub App and admin access to the repository; the repository owner can grant it. Without automatic sync, use **Check for updates** after a release.

After a new release is pushed with a higher version in `.claude-plugin/plugin.json`, a synced marketplace picks it up. If the plugin does not appear or an update stalls, remove the marketplace and add it again, and check that an older My Uploads copy with the same name is not installed.

#### Manual plugin upload

Use `platforms/claude-desktop/humanise-plugin.zip`, generated by `python scripts/install.py --platforms` (also at `dist/humanise-plugin.zip`). The archive has one top-level folder, `humanise/`, containing `.claude-plugin/plugin.json`, `.claude-plugin/icon.png`, `.mcp.json`, `hooks/hooks.json`, the portable Agent Plugins `plugin.json`, `mcp.json`, `hooks.json`, `.cursor-plugin/plugin.json`, `.cursor-plugin/mcp.json`, `mcp/humanise_mcp.py`, `skills/humanise/`, the eleven root `agents/*.md` subagents, `README.md`, and `LICENSE`.

1. Open **Plugins > Add > Upload plugin** (in the older UI, open [claude.ai/customize/plugins/yours](https://claude.ai/customize/plugins/yours)).
2. Choose `humanise-plugin.zip`, upload it, and turn the plugin on.
3. To update later, remove the old uploaded copy and upload the rebuilt plugin ZIP. Uploaded copies have no GitHub source link, so they do not update automatically.

#### Skill-only upload fallback

`dist/humanise.zip` is the portable skill package, with `humanise/` at the top level containing `SKILL.md`, `LICENSE`, `references/`, `assets/`, `scripts/`, and Codex TOML files in `agents/`. You can upload it at [claude.ai/customize/skills/yours](https://claude.ai/customize/skills/yours), or under **Plugins > Add > Upload plugin** in the unified UI. Claude also documents `.skill` files and single `.md` files with `name` and `description` frontmatter.

In observed Claude Desktop behaviour, a skill-only upload becomes a plugin under **My Uploads**: the skill lands at `skills/humanise/SKILL.md`, while the wrapper has minimal metadata, no root subagents, version, repository link, or README, and no automatic updates. The `SKILL.md` description is kept at 500 characters or fewer as a safety margin for that wrapper; the official Agent Skills limit is 1,024. Use this fallback only when the marketplace and plugin upload paths are unavailable. To update, upload the new ZIP or remove the old copy first.

Do not rely on asking Claude in a chat to install the repository URL. In observed behaviour that can upload the skill and produce a converted My Uploads plugin instead of adding the repository as a marketplace, losing the authored plugin metadata and automatic updates.

### Claude Duet

Claude Duet runs on your Claude account. Memory, skills, and connectors set up in Claude are available there from the first message, and Claude Duet supports plugins. There is no separate Duet upload or update step.

1. Install Humanise on your Claude account using the Claude Desktop or claude.ai marketplace steps above, or upload `platforms/claude-desktop/humanise-plugin.zip`.
2. Make sure the plugin is turned on for your account.
3. Open Claude Duet or go to `claude.ai/duet` and ask for Humanise in a task or thread.

See [`platforms/claude-duet/README.md`](../platforms/claude-duet/README.md).

### Claude Code

See [`platforms/claude-code/README.md`](../platforms/claude-code/README.md).

Plugin marketplace (includes the skill and eleven subagents):

```text
/plugin marketplace add withkeshav/humanise
/plugin install humanise --marketplace withkeshav/humanise
```

The one-step in-session form needs Claude Code 2.1.275 or later; the shell form `claude plugin install ... --marketplace` needs 2.1.292 or later. Use `/humanise:humanise` for the plugin skill. For plain `/humanise`, use the one-line installer, copy the skill folder, or use the skills CLI.

Marketplace auto-update is off by default for most third-party marketplaces in Claude Code. Turn it on for `humanise` under `/plugin` > **Marketplaces**, or install the plugin on your claude.ai account and let Claude Code sync it at the next session start (2.1.273 or later for terminal account sync). When an update is available, run `/reload-plugins` or start a new session.

Manual skill copy, without plugin subagents:

```bash
mkdir -p ~/.claude/skills
cp -R skills/humanise ~/.claude/skills/
```

For one project, copy `skills/humanise` to `<project>/.claude/skills/humanise` and commit it. Invoke with `/humanise`.

### Codex

See [`platforms/codex/README.md`](../platforms/codex/README.md).

Codex CLI and the IDE extension read `.agents/skills` in the current folder and each parent up to the repository root, plus `~/.agents/skills` for the current user. Copy `skills/humanise` to `~/.agents/skills/humanise` or a project's `.agents/skills/humanise`.

Codex custom agents are standalone TOML files in `$CODEX_HOME/agents/` (`~/.codex/agents/` by default) or `.codex/agents/`, not files discovered inside a skill's `agents/` folder. The generated TOMLs ship inside the skill; the repository Python, shell, and PowerShell installers copy the eleven `humanise_*.toml` files to `$CODEX_HOME/agents/` when Codex is detected or `--all` is used, and to `.codex/agents/` with `--project`. Existing `humanise_*.toml` files are replaced; `--backup` saves copies first, `--dry-run`/`-DryRun` prints targets without writing, and uninstall removes only `humanise_*.toml` files, leaving other custom agents intact. `humanise.py doctor` checks all eleven files when Codex is detected, reports missing, outdated, or unexpected agents, and prints the exact copy command. The `npx skills add` and `gh skill install` routes install the skill only; copy `skills/humanise/agents/humanise_*.toml` to `$CODEX_HOME/agents/` yourself or rerun `npx skills add withkeshav/humanise` and add the TOMLs if you use them.

Invoke with `$humanise` in Codex CLI or the IDE extension, or run `/skills` and pick `humanise`. In ChatGPT desktop, type `@` to select a skill where skills are available. Codex detects skill changes automatically; restart Codex if an update does not appear.

### Cursor and Grok Build Agents Window

See [`platforms/cursor/README.md`](../platforms/cursor/README.md).

Copy `skills/humanise` to `~/.cursor/skills/humanise` or a project's `.cursor/skills/humanise`. In a monorepo, a nested `.cursor/skills/` folder is scoped to files inside that subfolder. Both Cursor and the Grok Build Agents Window also read `.agents/skills/` and `~/.agents/skills/`, and both read `.claude/skills/` and `.codex/skills/` compatibility folders.

Personal skills in `~/.cursor/skills/` stay local until you turn on **Sync Skills for Cloud Agents** under Settings > Agents > Context and Tools. Only `~/.cursor/skills/` syncs to Cloud Agents.

### Grok CLI (Grok Build Terminal UI)

See [`platforms/grok-cli/README.md`](../platforms/grok-cli/README.md).

Copy `skills/humanise` to `~/.grok/skills/humanise` or a project's `.grok/skills/humanise`. The Terminal UI discovers `./.grok/skills/` by walking up to the repository root, plus `~/.grok/skills/` and the shared `~/.agents/skills/` folder. The repository installer writes both the shared copy and `.grok/skills` when Grok is detected. Use `/humanise`, or open `/skills` to inspect loaded skills.

### OpenCode

See [`platforms/opencode/README.md`](../platforms/opencode/README.md).

Copy `skills/humanise` to `~/.config/opencode/skills/humanise` or a project's `.opencode/skills/humanise`. OpenCode also reads `.claude/skills/`, `.agents/skills/`, `~/.claude/skills/`, and `~/.agents/skills/` for compatibility. Ask for the Humanise skill by name or mention it as a skill where supported. The optional linter can run with `python .../scripts/lint.py <file>`.

### Hermes Agent

See [`platforms/hermes/README.md`](../platforms/hermes/README.md).

Hermes keeps all skills in `$HERMES_HOME/skills/`. When `HERMES_HOME` is unset, the default is `~/.hermes/skills/` on POSIX and `$HOME\AppData\Local\hermes\skills\` on Windows; the repository installer, `humanise.py doctor`, `scripts/release_check.py --check-installed`, `install.py --uninstall`, and `--print-mcp-config hermes` all honour it. Copy `skills/humanise` there, or use the repository installer. For a project, copy the skill to `<project>/.hermes/skills/humanise` or `<project>/.agents/skills/humanise`, then run `hermes skills trust` once from inside the repository. Hermes does not load project skills from a clone until the repository is trusted.

Verify with `hermes skills list` or `/skills`. Invoke `/humanise Your task...`. A newly installed skill takes effect in a new session, or after `/reset` in the current session.

### Gemini web app

See [`platforms/gemini-web-app/README.md`](../platforms/gemini-web-app/README.md). Gemini does not document a repository URL import. Download and upload the exact file `platforms/gemini-web-app/SKILL.md`.

1. Go to [gemini.google.com](https://gemini.google.com) and sign in.
2. Open **Customise > Skills** (Google's docs use **Customize**). If it is hidden, open **More** first.
3. For a new skill, select **Create > Upload** and choose `platforms/gemini-web-app/SKILL.md`. If the file picker accepts folders or ZIPs instead, choose the `platforms/gemini-web-app/` folder or a ZIP with `SKILL.md` at its root.
4. Select **Open**, review the skill, and select **Upload** and then **Create**.
5. To update an existing skill, open **humanise** under Installed, select **More > Replace skill**, choose the new `SKILL.md`, and select **Save**.

The compact web edition keeps the skill instructions, integrity audit, submission checklist, voice profile template, triage and meaning lock, a quick pattern guide with all 36 pattern titles and Tell lines, condensed specialist rules for all eleven domains, and the message layout and names appendix. Full pattern examples and full specialist playbooks live in the repository skill. It has no scripts and no external files. Google's documented limits are 100 MB total, 100 files, a `SKILL.md` under 10 MB, a kebab-case name up to 64 characters, and a description up to 1,024 characters. This file is below the 120,000-character compact budget and far below the vendor size limits. The current web edition is 117,830 bytes (about 118 KB decimal, roughly 18,574 whitespace tokens), down from about 141 KB (roughly 22,000 tokens), which uses noticeably more context per conversation than a local install and must be replaced manually after each release.

### Grok web app

See [`platforms/grok-web-app/README.md`](../platforms/grok-web-app/README.md).

1. Go to [grok.com](https://grok.com) or open the Grok app and sign in.
2. Open **Skills** under **Settings** or **Customise**; labels vary by build and no official web help page documents the exact menu.
3. Choose **Upload** and select `platforms/grok-web-app/SKILL.md`.
4. If your build shows only **New Skill**, create a skill named `humanise`, paste the description from the YAML frontmatter, and paste the body after the frontmatter into the instructions field. Save it.
5. In a new chat, ask for Humanise by name or describe the writing task.

Grok web has no documented GitHub sync for personal skills. Update the skill by editing or replacing it with the new `SKILL.md` from this folder.

### Antigravity

See [`platforms/antigravity/README.md`](../platforms/antigravity/README.md).

Antigravity defaults to `.agents/skills` and still reads the legacy `.agent/skills` folder. Copy `skills/humanise` to a project's `.agents/skills/humanise`, or copy the folder to `~/.gemini/config/skills/humanise` for user-wide use. Antigravity also reads `~/.agents/skills/`; `~/.gemini/config/skills/` takes precedence for user installs. The repository installer writes the shared `~/.agents/skills/humanise` copy and adds `~/.gemini/config/skills/humanise` when Antigravity is detected. Invoke `/humanise` where supported, or ask for the Humanise skill.

The portable `SKILL.md` body is about 22.8 KiB (23,318 bytes), under Antigravity's 24,000-byte preload limit with 682 bytes to spare. References load separately.

### ChatGPT

On the web, open **Plugins > Skills**, select **Add > Upload from your computer**, and choose `dist/humanise.zip` (the full package) or `platforms/gemini-web-app/SKILL.md` (the single file). Official help documents skills on eligible ChatGPT Business, Enterprise, Healthcare, and Edu workspaces, subject to workspace settings and rollout, but does not list accepted upload formats; formats vary by build. In a chat, type `@` to select a skill. Uploaded skills are scanned before they become available and may be marked for review or blocked.

For local files, Codex CLI and the IDE extension read `~/.agents/skills/`. ChatGPT desktop documents standalone skills and `@` selection, but its local skill loading path is not documented in the Codex skills page; do not assume it reads `~/.agents/skills/` without checking your build.

### Any chat without skill support

Use `dist/humanise-prompt.md`, the single-file instructions without YAML frontmatter: no scripts, no external files, no web addresses.

- Paste it into the custom instructions of a custom GPT, a Claude Project, a Gemini Gem, or any assistant that accepts long instructions.
- Or attach it to a conversation and say: "Follow the Humanise instructions in this file for this draft."

### Where each agent looks

| Platform | Global skills folder | Project skills folder | How to invoke |
|---|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` | `/humanise` or `/humanise:humanise` in the plugin |
| Codex (CLI and IDE extension) | `~/.agents/skills/` | `.agents/skills/` | `$humanise`, or `/skills` and pick it |
| OpenCode | `~/.config/opencode/skills/` (also `~/.claude/skills/` and `~/.agents/skills/`) | `.opencode/skills/` (also `.claude/skills/` and `.agents/skills/`) | Ask for the Humanise skill or mention it where supported |
| Cursor and Grok Build Agents Window | `~/.cursor/skills/` and `~/.agents/skills/` | `.cursor/skills/` and `.agents/skills/` | `/humanise` or `/` picker |
| Grok CLI (Terminal UI) | `~/.grok/skills/` and `~/.agents/skills/` | `.grok/skills/` | `/humanise` or `/skills` |
| Hermes Agent | `~/.hermes/skills/` or `$HERMES_HOME/skills/` | `.hermes/skills/` and `.agents/skills/` (run `hermes skills trust`) | `/humanise` |
| Antigravity | `~/.gemini/config/skills/` or `~/.agents/skills/` | `.agents/skills/` (legacy `.agent/skills` also read) | `/humanise`, or automatic |

Platform notes:

- **Codex** scans `.agents/skills` in the current folder and each parent up to the repository root, plus `~/.agents/skills`. Its picker lists skills by name; type `$` in the CLI or IDE extension to mention one. Custom agents live in `~/.codex/agents/` or `.codex/agents/`.
- **OpenCode** reads `~/.config/opencode/skills/`, `~/.claude/skills/`, `~/.agents/skills/`, and project `.opencode/skills/`, `.claude/skills/`, `.agents/skills/`.
- **Grok CLI and Grok Build** read `.grok/skills/` and `~/.grok/skills/` for the Terminal UI, and `.cursor/skills/`, `~/.cursor/skills/`, `.agents/skills/`, `~/.agents/skills/` for the Agents Window. `~/.agents/skills/` is shared by both Grok surfaces. Grok also reads Claude Code and Codex skill folders for compatibility.
- **Hermes Agent** keeps all skills in `~/.hermes/skills/`. Project skills live in `.hermes/skills/` or `.agents/skills/` and require `hermes skills trust` once per repository. Check with `hermes skills list`; start a new session or use `/reset` if a new skill is not visible.
- **Antigravity** defaults to `.agents/skills/` and still reads `.agent/skills/` for compatibility. User-level skills live in `~/.gemini/config/skills/` (higher precedence) or `~/.agents/skills/`. Its preloaded `SKILL.md` body cap is 24,000 bytes; the portable body is 23,318 bytes and fits with 682 bytes to spare.
- **Claude Desktop, claude.ai, and Claude Duet** use account plugins and skills. Add the repository as a marketplace, install Humanise, and turn on **Sync automatically** or use **Check for updates**. Manual plugin uploads use `platforms/claude-desktop/humanise-plugin.zip`.
- **Gemini web app and Grok web app** use uploaded files, not local folders or repository links. Gemini takes `platforms/gemini-web-app/SKILL.md`; Grok takes `platforms/grok-web-app/SKILL.md`.

## Platform claims register

Checked 21 and 22 December 2026 against the sources below. App menus change; recheck before a release.

| Claim | Official source URL | Date checked |
|---|---|---|
| Claude plugin marketplace add, install, update, Sync automatically, manual plugin upload, and upload archive layout | https://claude.com/docs/plugins/overview | 2026-12-21 |
| Claude plugin component support by app (chat loads skills and skips agents; Cowork and Claude Code load agents) | https://claude.com/docs/plugins/platform-support | 2026-12-21 |
| Claude plugin manifest fields, validation, and repository marketplace layout | https://claude.com/docs/plugins/build ; https://code.claude.com/docs/en/plugins/manifest-reference ; https://code.claude.com/docs/en/plugins/create-marketplace | 2026-12-21 |
| Claude skill upload formats and `claude.ai/customize/skills/yours` | https://claude.com/docs/skills/how-to | 2026-12-21 |
| Claude Code one-step slash plugin install requires 2.1.275 (shell form 2.1.292); third-party auto-update default off; account sync 2.1.273+ | https://code.claude.com/docs/en/plugins/install ; https://code.claude.com/docs/en/plugins/loading | 2026-12-21 |
| Claude Code skill paths `~/.claude/skills/`, `.claude/skills/`, namespaced plugin skill `/humanise:humanise` | https://code.claude.com/docs/en/skills | 2026-12-21 |
| Claude Duet account memory, skills, connectors, and plugin support | https://support.claude.com/en/articles/17631495-get-started-with-claude-duet | 2026-12-21 |
| Codex `.agents/skills` discovery, `$skill`, `/skills`, automatic change detection | https://developers.openai.com/codex/skills | 2026-12-21 |
| Codex custom agents live in `~/.codex/agents/` or `.codex/agents/`, not inside a skill folder | https://learn.chatgpt.com/docs/agent-configuration/subagents | 2026-12-21 |
| ChatGPT Skills UI, upload, workspace eligibility, scan states, `@` selection | https://help.openai.com/en/articles/20001066-skills-in-chatgpt | 2026-12-21 |
| Cursor and Grok Build Agents Window skill paths, directory scoping, cloud sync setting | https://cursor.com/docs/context/skills ; https://docs.grok.com/build/agents-window/help/customization/skills | 2026-12-21 |
| Grok CLI `.grok/skills`, `~/.grok/skills`, `~/.agents/skills`, `/skills`, plugin and compatibility support | https://docs.grok.com/build/features/skills-plugins-marketplaces | 2026-12-21 |
| OpenCode skill discovery paths and compatibility folders | https://opencode.ai/docs/skills/ | 2026-12-21 |
| Hermes Agent paths, project trust, `hermes skills list`, `/reset` | https://hermesagent.com/docs/user-guide/features/skills ; https://hermesagent.com/docs/guides/work-with-skills | 2026-12-21 |
| Antigravity `.agents/skills` default, legacy `.agent/skills`, user paths, precedence, 24,000-byte preload cap | https://antigravity.google/docs/skills | 2026-12-21 |
| Gemini web app upload and replace flow, limits, name and description rules, no documented URL import | https://support.google.com/gemini/answer/17094296 ; https://support.google.com/gemini/answer/18977944 | 2026-12-21 |
| Grok web app skills on web and mobile; upload or create from scratch; no documented personal-skill GitHub sync | https://grok.com/news/grok-skills | 2026-12-21 |
| `npx skills add` usage, Node.js 22.20+, project default and `-g` user scope | https://github.com/vercel-labs/skills | 2026-12-21 |
| `gh skill install <repo> <skill> --agent --scope`, agent IDs, GitHub CLI v2.90.0+ | https://cli.github.com/manual/gh_skill_install | 2026-12-21 |
| Agent Skills `name` and `description` constraints | https://agentskills.io/specification | 2026-12-21 |
| Agent Plugins 1.1.0 root `plugin.json` manifest fields, closed schema, and `skills/` discovery | https://agent-plugins.org/plugin-authors/manifest ; https://agent-plugins.org/schemas/1.1.0/plugin.schema.json | 2026-12-21 |
| Agent Plugins 1.1.0 portable `mcp.json` and `hooks.json` schemas, command containment, `${PLUGIN_ROOT}` expansion rules, and hook input/output shapes | https://agent-plugins.org/specification ; https://agent-plugins.org/plugin-authors/hooks ; https://agent-plugins.org/schemas/1.1.0/mcp.schema.json ; https://agent-plugins.org/schemas/1.1.0/hooks.schema.json | 2026-12-22 |
| OpenCode V2 `@opencode/plugin` `Plugin.define`, `ctx.tool.hook("execute.after")`, `mcp.servers` local config, and `opencode mcp add` | https://opencode.ai/docs/build/plugins/ ; https://opencode.ai/docs/build/plugins/server/ ; https://opencode.ai/docs/mcp-servers/ | 2026-12-22 |
| Claude Code plugin hooks, `.mcp.json`, `${CLAUDE_PLUGIN_ROOT}`, and `claude plugin validate` | https://code.claude.com/docs/en/plugins/manifest-reference ; https://code.claude.com/docs/en/hooks | 2026-12-22 |
| Cursor and Grok Build `.cursor-plugin/plugin.json` adapter and `${CURSOR_PLUGIN_ROOT}` MCP expansion | https://cursor.com/docs/plugins ; https://cursor.com/docs/reference/plugins | 2026-12-22 |
| Antigravity Agent Plugins 1.1.0 support, portable `mcp.json` and `hooks.json`, `agy plugin validate`, and `agy plugin install` | https://antigravity.google/docs/build-plugins/ ; https://antigravity.google/docs/plugins/ ; https://antigravity.google/docs/mcp/ | 2026-12-22 |
| Codex portable Agent Plugins root layout and `skills/` and `mcp.json` support | https://developers.openai.com/codex/skills-and-plugins ; https://developers.openai.com/plugins/build/plugins | 2026-12-22 |
| Hermes Agent portable Agent Plugins 1.0.0 compatibility subset, `hermes plugins validate`, and plugin enable flow | https://hermes-agent.nousresearch.com/docs/guides/build-a-hermes-plugin/ ; https://hermesagent.com/docs/guides/work-with-skills | 2026-12-22 |

Claims that are observed behaviour rather than documented vendor rules are labelled as observed in the platform sections: Claude Desktop My Uploads conversion details, the 500-character description safety margin, Grok web menu labels, and ChatGPT upload format support.
