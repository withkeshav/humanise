# Install Humanise

Humanise is a writing and language voice skill by Keshav Maheshwari. See [README](README.md) for what it does and what it refuses to do.

Every supported app has a folder under [`platforms/`](platforms/) with the exact file or folder to use and a short README. Open [`platforms/README.md`](platforms/README.md) to pick your app.

## Choose your app

| App | Repo folder | Quick route |
|---|---|---|
| Claude Desktop, claude.ai, and Cowork | `platforms/claude-desktop/` | **Add > Add marketplace** with `withkeshav/humanise`, or upload `platforms/claude-desktop/humanise-plugin.zip` |
| Claude Duet | `platforms/claude-duet/` | Uses the Claude account plugin and skills. Install once on the account. |
| Claude Code | `platforms/claude-code/` | Plugin marketplace, or copy `.claude/skills/humanise/` |
| Codex | `platforms/codex/` | Copy `.agents/skills/humanise/` |
| Cursor and Grok Build Agents Window | `platforms/cursor/` | Copy `.cursor/skills/humanise/` |
| Grok CLI (Grok Build Terminal UI) | `platforms/grok-cli/` | Copy `.grok/skills/humanise/` |
| OpenCode | `platforms/opencode/` | Copy `.opencode/skills/humanise/` |
| Hermes Agent | `platforms/hermes/` | Copy `.hermes/skills/humanise/` |
| Gemini web app | `platforms/gemini-web-app/` | Upload `platforms/gemini-web-app/SKILL.md` under **Customise > Skills** |
| Grok web app | `platforms/grok-web-app/` | Upload `platforms/grok-web-app/SKILL.md` under Skills |
| Antigravity | `platforms/antigravity/` | Copy `.agents/skills/humanise/` |
| ChatGPT on the web | `dist/humanise.zip` or `platforms/gemini-web-app/SKILL.md` | **Plugins > Skills > Add > Upload from your computer** |

## For AI agents installing from this repo

If a user gives you this repository and asks you to install Humanise:

1. Read `platforms/README.md` and choose the folder for the user's app. Each platform README has exact copy or upload steps and exact file names.
2. For a local coding agent with shell and file access, clone the repo and run `python scripts/install.py` (or `python scripts/install.py --all` for every known user-wide folder). Without Python, run `sh install.sh --source .` on macOS or Linux, or `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Source .` on Windows. Add `--uninstall` or `-Uninstall` to either installer to remove installed copies. `--project` installs `.agents/skills`, `.claude/skills`, and `.grok/skills` in the current folder; `--target DIR` installs into a chosen skills root.
3. In Claude Code, `/plugin marketplace add withkeshav/humanise` then install **Humanise** from `/plugin`, or run `/plugin install humanise --marketplace withkeshav/humanise` in one step on Claude Code 2.1.275 or later.
4. In claude.ai, Claude Desktop, or Claude Duet, add the repository as a plugin marketplace: open **Plugins** (or **Customize > Plugins** if the sidebar still says Customize), select **Add > Add marketplace**, enter `withkeshav/humanise` or `https://github.com/withkeshav/humanise`, install **Humanise**, and turn on **Sync automatically** if the option appears. Do not ask Claude in a chat to install from the repo URL or upload the skill ZIP if the user wants automatic updates; that path can become a My Uploads converted skill plugin.
5. For Gemini web app, upload `platforms/gemini-web-app/SKILL.md`. For Grok web app, upload `platforms/grok-web-app/SKILL.md`. Use the exact file name `SKILL.md`; neither accepts a repository URL import. For a manual Claude upload, use `platforms/claude-desktop/humanise-plugin.zip` with **Plugins > Add > Upload plugin**. For ChatGPT web, use `dist/humanise.zip` or `platforms/gemini-web-app/SKILL.md` under **Plugins > Skills**.
6. After install, read `skills/humanise/SKILL.md` or the installed skill before doing the task, then use `/humanise`, `$humanise`, or ask for the Humanise skill.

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

The script downloads Humanise from GitHub (`main` by default) and installs it for your user account. No admin rights, Python, Node, or git are needed. It always creates the shared folders at `~/.agents/skills/humanise`, `~/.claude/skills/humanise`, and `~/.hermes/skills/humanise`, then adds native folders for local tools already present on the machine (`~/.config/opencode/skills`, `~/.gemini/config/skills`, `~/.cursor/skills`, `~/.grok/skills`). Run the same line again to update.

On Windows, `~` means `%USERPROFILE%` in File Explorer and `$HOME` in PowerShell. The same folders apply: `$HOME\.agents\skills\humanise`, `$HOME\.claude\skills\humanise`, `$HOME\.hermes\skills\humanise`, `$HOME\.cursor\skills\humanise`, `$HOME\.grok\skills\humanise`, and so on.

Restart or reload your tool if Humanise does not appear.

### Other cross-agent installers

Open skills CLI:

```bash
npx skills add withkeshav/humanise
```

GitHub CLI:

```bash
gh skill install withkeshav/humanise --agent codex --scope user
gh skill install withkeshav/humanise --agent claude-code --scope project
```

`gh skill install` supports `claude-code`, `codex`, `cursor`, `grok`, `opencode`, `antigravity`, and other agents. Use `--scope user` for a user-wide copy or `--scope project` for a project copy. At project scope, several tools share `.agents/skills/`.

### Python installer

```bash
python scripts/install.py           # universal folders plus detected native tool folders
python scripts/install.py --all     # every known user-wide agent folder
python scripts/install.py --project # .agents/skills, .claude/skills, and .grok/skills in the current folder
python scripts/install.py --target DIR
python scripts/install.py --target DIR --backup
python scripts/install.py --target DIR --uninstall
```

Python 3.9 or newer is the only requirement, and the installer, linter, and package generator use the standard library only. `--target` installs into `DIR/humanise` and can be repeated. `--backup` saves the previous installed copy before replacing it; `--uninstall` removes it from the selected roots. The installed folder is the full portable skill: `SKILL.md`, `LICENSE`, `references/`, `assets/`, `scripts/`, and `agents/`.

## Installer behaviour and trust

- **Version pinning:** `install.sh` accepts `--ref REF`; `install.ps1` accepts `-Ref REF`. Both also read `HUMANISE_REF`. The default is `main`; pin a release tag such as `v0.1.3` for repeatable installs.
- **Checksum verification:** pass `--sha256 HASH` to `install.sh`, `-Sha256 HASH` to `install.ps1`, or set `HUMANISE_SHA256` to verify the downloaded archive before extraction. Shell installs use `sha256sum`, `shasum`, or `openssl`; Windows uses `Get-FileHash`. A mismatch stops the install. The Python installer works from a local checkout and downloads nothing.
- **Updates and local edits:** each run replaces the installed `humanise` folder in every selected target. Local edits inside an installed copy are overwritten and not merged; keep custom changes in a fork or source checkout. Add `--backup` to `install.sh`, `-Backup` to `install.ps1`, or `--backup` to `scripts/install.py` to copy the previous installed folder to `HUMANISE_BACKUP_DIR` or `~/.humanise/backups/` before replacing it. Backup folders are named `humanise-` plus a UTC timestamp and a counter.
- **Uninstall:** `install.sh --uninstall` (or `curl ... | sh -s -- --uninstall`), `install.ps1 -Uninstall`, or `python scripts/install.py --uninstall` removes `humanise` from the same target roots the installer uses. Combine with `--all`, `--project`, `--target DIR`, or `--dry-run`. Uninstall leaves `VOICE.md` and backup folders alone.
- **Dry run:** `--dry-run` or `-DryRun` prints the target folders without copying or removing anything.

## Claude Desktop, claude.ai, and Cowork

The recommended route installs the authored plugin from this repository and enables automatic updates from GitHub. See [`platforms/claude-desktop/README.md`](platforms/claude-desktop/README.md).

1. Open **Plugins** in the sidebar, or go to [claude.ai/plugins](https://claude.ai/plugins). If the sidebar still shows **Customize**, open **Customize > Plugins**.
2. Select **Add > Add marketplace** and enter `withkeshav/humanise` or `https://github.com/withkeshav/humanise`. On Team and Enterprise plans, an Owner may need to allow personal marketplaces.
3. Install **Humanise** from the marketplace. Open the plugin page to confirm it lists the `humanise` skill, the icon, and the current version. The eleven specialist subagents load in Cowork and Claude Code; chat ignores agents and uses the skill playbooks.
4. Turn on **Sync automatically** for the marketplace if the option appears, or select **Check for updates** to pull the latest release. Automatic sync on GitHub uses a webhook and may ask for the Claude GitHub App and admin access to the repository; the repository owner can grant it. Without automatic sync, use **Check for updates** after a release.

Updates work this way: after a new release is pushed to GitHub with a higher version in `.claude-plugin/plugin.json`, a synced marketplace picks it up and the plugin updates on your account without another acceptance step. A marketplace with automatic sync off updates when you select **Check for updates**. If the plugin does not appear or an update stalls, remove the marketplace and add it again, and check that an older My Uploads copy with the same name is not installed.

### Manual plugin upload

If you prefer a file upload, use `platforms/claude-desktop/humanise-plugin.zip`, generated by `python scripts/install.py --platforms` (also built at `dist/humanise-plugin.zip`). The archive has one top-level folder, `humanise/`, containing `.claude-plugin/plugin.json`, `.claude-plugin/icon.png`, `skills/humanise/`, the eleven root `agents/*.md` subagents, `README.md`, and `LICENSE`.

1. Open **Plugins > Add > Upload plugin** (in the older UI, open [claude.ai/customize/plugins/yours](https://claude.ai/customize/plugins/yours)).
2. Choose `humanise-plugin.zip`, upload it, and turn the plugin on.
3. To update later, remove the old uploaded copy and upload the rebuilt plugin ZIP. Uploaded copies have no GitHub source link, so they do not update automatically.

### Skill-only upload fallback

`dist/humanise.zip` is the portable skill package, with `humanise/` at the top level containing `SKILL.md`, `LICENSE`, `references/`, `assets/`, `scripts/`, and Codex TOML files in `agents/`. You can upload it at [claude.ai/customize/skills/yours](https://claude.ai/customize/skills/yours), or under **Plugins > Add > Upload plugin** in the unified UI (previously **Customize > Skills > Add > Upload skill**). Claude also accepts a `.skill` file, or a single `.md` file whose frontmatter has `name` and `description`.

Claude Desktop converts a skill-only upload into a plugin under **My Uploads**: the skill lands at `skills/humanise/SKILL.md`, while Claude Desktop creates a minimal `.claude-plugin/plugin.json` with only a name and description. The `SKILL.md` description is kept at 500 characters or fewer so that wrapper does not cut it off. The wrapper still has no root subagents, version, repository link, or README, and it does not update automatically. Use this fallback only when you want a standalone skill or the marketplace and plugin upload paths are unavailable. To update it, upload the new ZIP or remove the old copy first and upload again.

Do not rely on asking Claude in a chat to install the repository URL. That flow can upload the skill and produce a converted My Uploads plugin instead of adding the repository as a marketplace, which loses the authored plugin metadata and automatic updates.

## Claude Duet

Claude Duet uses your Claude account. Skills, memory, connectors, and plugins set up in Claude are there from the first message. There is no separate Duet upload or update step.

1. Install Humanise on your Claude account using the Claude Desktop or claude.ai marketplace steps above, or upload `platforms/claude-desktop/humanise-plugin.zip`.
2. Make sure the plugin is turned on for your account.
3. Open Claude Duet or go to `claude.ai/duet` and ask for Humanise in a task or thread.

See [`platforms/claude-duet/README.md`](platforms/claude-duet/README.md).

## Claude Code

See [`platforms/claude-code/README.md`](platforms/claude-code/README.md).

Plugin marketplace (includes the skill and eleven subagents):

```text
/plugin marketplace add withkeshav/humanise
/plugin install humanise --marketplace withkeshav/humanise
```

Then open `/plugin` if you still need to install **Humanise**, and use the skill. Plugin skills are namespaced by plugin and skill name, so the slash command is `/humanise:humanise`. For the plain `/humanise` command, use the one-line installer, copy the skill folder, or use the skills CLI.

Marketplace auto-update is off by default for most third-party marketplaces in Claude Code. Turn it on for `humanise` under `/plugin` > **Marketplaces**, or install the plugin on your claude.ai account and let Claude Code sync it at the next session start. When an update is available, run `/reload-plugins` or start a new session.

Manual skill copy, without plugin subagents:

```bash
mkdir -p ~/.claude/skills
cp -R platforms/claude-code/.claude/skills/humanise ~/.claude/skills/
```

For one project, copy `platforms/claude-code/.claude/skills/humanise` to `<project>/.claude/skills/humanise` and commit it. Invoke with `/humanise`.

## Codex

See [`platforms/codex/README.md`](platforms/codex/README.md).

Codex reads `.agents/skills` in the current folder and each parent up to the repository root, plus `~/.agents/skills` for the current user. Copy `platforms/codex/.agents/skills/humanise` to `~/.agents/skills/humanise` or a project's `.agents/skills/humanise`. The folder includes the Codex TOML specialist subagents in `agents/`.

Invoke with `$humanise` in Codex CLI or the IDE extension, or run `/skills` and pick `humanise`. In ChatGPT desktop, use `@humanise`. Codex detects skill changes automatically; restart Codex if an update does not appear.

## Cursor and Grok Build Agents Window

See [`platforms/cursor/README.md`](platforms/cursor/README.md).

Copy `platforms/cursor/.cursor/skills/humanise` to `~/.cursor/skills/humanise` or a project's `.cursor/skills/humanise`. In a monorepo, a nested `.cursor/skills/` folder is scoped to files inside that subfolder. Both Cursor and the Grok Build Agents Window also read `.agents/skills/` and `~/.agents/skills/`.

Personal skills in `~/.cursor/skills/` stay local until you turn on **Sync Skills for Cloud Agents** under Settings > Agents > Context and Tools. Only `~/.cursor/skills/` syncs to Cloud Agents.

## Grok CLI (Grok Build Terminal UI)

See [`platforms/grok-cli/README.md`](platforms/grok-cli/README.md).

Copy `platforms/grok-cli/.grok/skills/humanise` to `~/.grok/skills/humanise` or a project's `.grok/skills/humanise`. The Terminal UI discovers `./.grok/skills/` by walking up to the repository root, plus `~/.grok/skills/` and the shared `~/.agents/skills/` folder. The repository installer writes both the shared copy and `.grok/skills` when Grok is detected. Use `/humanise`, or open `/skills` to inspect loaded skills.

## OpenCode

See [`platforms/opencode/README.md`](platforms/opencode/README.md).

Copy `platforms/opencode/.opencode/skills/humanise` to `~/.config/opencode/skills/humanise` or a project's `.opencode/skills/humanise`. OpenCode also reads `.claude/skills/`, `.agents/skills/`, `~/.claude/skills/`, and `~/.agents/skills/` for compatibility. Ask for the Humanise skill by name in an OpenCode session. The optional linter can run with `python .../scripts/lint.py <file>`.

## Hermes Agent

See [`platforms/hermes/README.md`](platforms/hermes/README.md).

Hermes keeps all skills in `~/.hermes/skills/` (or `$HERMES_HOME/skills/`). Copy `platforms/hermes/.hermes/skills/humanise` there, or use the repository installer. For a project, copy the skill to `<project>/.hermes/skills/humanise` or `<project>/.agents/skills/humanise`, then run `hermes skills trust` once from inside the repository. Hermes does not load project skills from a clone until the repository is trusted.

Verify with `hermes skills list` or `/skills`. Invoke `/humanise Your task...`. A newly installed skill takes effect in a new session, or after `/reset` in the current session.

## Gemini web app

See [`platforms/gemini-web-app/README.md`](platforms/gemini-web-app/README.md). Gemini does not import a repository URL or other link. Upload the exact file `platforms/gemini-web-app/SKILL.md`.

1. Go to [gemini.google.com](https://gemini.google.com) and sign in.
2. Open **Customise > Skills**. If Customise is hidden, open **More** first.
3. For a new skill, select **Create > Upload** and choose `platforms/gemini-web-app/SKILL.md`. If the file picker accepts folders or ZIPs instead, choose the `platforms/gemini-web-app/` folder or a ZIP with `SKILL.md` at its root.
4. Select **Open**, review the skill, and select **Upload** and then **Create**.
5. To update an existing skill, open **humanise** under Installed, select **More > Replace skill**, choose the new `SKILL.md`, and select **Save**.

The single file inlines every reference and all eleven specialist playbooks. It has no scripts and no external files. Gemini's limits are 100 MB total, 100 files, and a `SKILL.md` under 10 MB; this file stays far below them. The description is under 1,024 characters and the name is kebab-case.

Official docs: https://support.google.com/gemini/answer/17094296 and https://support.google.com/gemini/answer/18977944.

## Grok web app

See [`platforms/grok-web-app/README.md`](platforms/grok-web-app/README.md).

1. Go to [grok.com](https://grok.com) or open the Grok app and sign in.
2. Open **Skills** under **Settings** or **Customise**; labels vary by build.
3. Choose **Upload** and select `platforms/grok-web-app/SKILL.md`.
4. If your build shows only **New Skill**, create a skill named `humanise`, copy the description from the YAML frontmatter into the description field, and paste the body after the frontmatter into the instructions field. Save it.
5. In a new chat, ask for Humanise by name or describe the writing task.

Grok web does not sync skills from GitHub. Update the skill by editing or replacing it with the new `SKILL.md` from this folder.

Official sources: https://grok.com/news/grok-skills and https://docs.grok.com/build/agents-window/help/customization/skills.

## Antigravity

See [`platforms/antigravity/README.md`](platforms/antigravity/README.md).

Antigravity defaults to `.agents/skills` and still reads the legacy `.agent/skills` folder. Copy `platforms/antigravity/.agents/skills/humanise` to a project's `.agents/skills/humanise`, or copy the folder to `~/.gemini/config/skills/humanise` for user-wide use. Antigravity also reads `~/.agents/skills/`; `~/.gemini/config/skills/` takes precedence for user installs. The repository installer writes the shared `~/.agents/skills/humanise` copy and adds `~/.gemini/config/skills/humanise` when Antigravity is detected. Invoke `/humanise` where supported, or ask for the Humanise skill.

## ChatGPT

On the web, open **Plugins > Skills**, select **Add > Upload from your computer**, and choose `dist/humanise.zip` (the full package) or `platforms/gemini-web-app/SKILL.md` (the single file). Skills are available on eligible ChatGPT Business, Enterprise, Healthcare, and Edu workspaces, subject to workspace settings and rollout. In a chat, type `@` to select the skill. Uploaded skills are scanned before they become available and may be marked for review.

ChatGPT desktop and Codex read the shared `~/.agents/skills/` folder, so the Codex steps or one-line installer cover them.

## Any chat without skill support

Use `dist/humanise-prompt.md`, the single-file instructions without YAML frontmatter: no scripts, no external files, no web addresses.

- Paste it into the custom instructions of a custom GPT, a Claude Project, a Gemini Gem, or any assistant that accepts long instructions.
- Or attach it to a conversation and say: "Follow the Humanise instructions in this file for this draft."

## Where each agent looks

| Platform | Global skills folder | Project skills folder | How to invoke |
|---|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` | `/humanise` or `/humanise:humanise` in the plugin |
| Codex (CLI, IDE, ChatGPT desktop) | `~/.agents/skills/` | `.agents/skills/` | `$humanise`, or `/skills` and pick it; `@humanise` in ChatGPT desktop |
| OpenCode | `~/.config/opencode/skills/` (also `~/.claude/skills/` and `~/.agents/skills/`) | `.opencode/skills/` (also `.claude/skills/` and `.agents/skills/`) | Ask for the Humanise skill |
| Cursor and Grok Build Agents Window | `~/.cursor/skills/` and `~/.agents/skills/` | `.cursor/skills/` and `.agents/skills/` | `/humanise` or `/` picker |
| Grok CLI (Terminal UI) | `~/.grok/skills/` and `~/.agents/skills/` | `.grok/skills/` | `/humanise` or `/skills` |
| Hermes Agent | `~/.hermes/skills/` or `$HERMES_HOME/skills/` | `.hermes/skills/` and `.agents/skills/` (run `hermes skills trust`) | `/humanise` |
| Antigravity | `~/.gemini/config/skills/` or `~/.agents/skills/` | `.agents/skills/` (legacy `.agent/skills/` also read) | `/humanise`, or automatic |

Platform notes:

- **Codex** scans `.agents/skills` in the current folder and each parent up to the repository root, plus `~/.agents/skills`. Its picker lists skills by name; type `$` in the CLI or IDE extension to mention one.
- **OpenCode** reads `~/.config/opencode/skills/`, `~/.claude/skills/`, `~/.agents/skills/`, and project `.opencode/skills/`, `.claude/skills/`, `.agents/skills/`. Installing the default `.agents` and `.claude` copy already covers OpenCode.
- **Grok CLI and Grok Build** read `.grok/skills/` and `~/.grok/skills/` for the Terminal UI, and `.cursor/skills/`, `~/.cursor/skills/`, `.agents/skills/`, `~/.agents/skills/` for the Agents Window. `~/.agents/skills/` is shared by both Grok surfaces. Grok also reads Claude Code and Codex skill folders for compatibility.
- **Hermes Agent** keeps all skills in `~/.hermes/skills/`. Project skills live in `.hermes/skills/` or `.agents/skills/` and require `hermes skills trust` once per repository. Check with `hermes skills list`; start a new session or use `/reset` if a new skill is not visible.
- **Antigravity** defaults to `.agents/skills/` and still reads `.agent/skills/` for compatibility. User-level skills live in `~/.gemini/config/skills/` (higher precedence) or `~/.agents/skills/`. Its preloaded `SKILL.md` body cap is 24,000 bytes; the portable body is 23,464 bytes and fits.
- **Claude Desktop, claude.ai, and Claude Duet** use account plugins and skills. Add the repository as a marketplace, install Humanise, and turn on **Sync automatically** or use **Check for updates**. Manual plugin uploads use `platforms/claude-desktop/humanise-plugin.zip`.
- **Gemini web app and Grok web app** use uploaded files, not local folders or repository links. Gemini takes `platforms/gemini-web-app/SKILL.md`; Grok takes `platforms/grok-web-app/SKILL.md`.
