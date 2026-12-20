# Install Humanise

Humanise is a writing and language voice skill by Keshav Maheshwari. See [README](README.md) for what it does and what it refuses to do.

## For AI agents installing from this repo

If a user gives you this repository and asks you to install Humanise:

1. In a local agent with shell and file access, clone the repo and run `python scripts/install.py` (or `python scripts/install.py --all` for every known user-wide folder). Without Python, run `sh install.sh --source .` on macOS or Linux, or `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Source .` on Windows. Add `--uninstall` to either installer to remove the installed copies.
2. In Claude Code, `/plugin marketplace add withkeshav/humanise` also works; then install **Humanise** from `/plugin`.
3. In a chat or hosted app that cannot run local commands (claude.ai, Claude Desktop, Claude Duet, ChatGPT web, Gemini Apps, Grok web), upload `dist/humanise.zip` or `dist/gemini/humanise/SKILL.md` under Skills. You cannot install from a repo URL alone there.
4. After install, read `skills/humanise/SKILL.md` or the installed skill before doing the task, then use `/humanise`, `$humanise`, or ask for the Humanise skill.

## One-line install

macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
```

Windows PowerShell:

```powershell
irm https://raw.githubusercontent.com/withkeshav/humanise/main/install.ps1 | iex
```

The script downloads Humanise from GitHub (`main` by default) and installs it for your user account. No admin rights, Python, Node, or git are needed. It always creates the shared folders at `~/.agents/skills/humanise`, `~/.claude/skills/humanise`, and `~/.hermes/skills/humanise`, then adds native folders for local tools already present on the machine (`~/.config/opencode/skills`, `~/.gemini/config/skills`, `~/.gemini/skills`, `~/.cursor/skills`, `~/.copilot/skills`, `~/.grok/skills`). Run the same line again to update.

Restart or reload your tool if Humanise does not appear.

## Installer behaviour and trust

- **Version pinning:** `install.sh` accepts `--ref REF`; `install.ps1` accepts `-Ref REF`. Both also read `HUMANISE_REF`. The default is `main`; pin a release tag such as `v0.1.1` for repeatable installs.
- **Checksum verification:** pass `--sha256 HASH` to `install.sh`, `-Sha256 HASH` to `install.ps1`, or set `HUMANISE_SHA256` to verify the downloaded archive before extraction. Shell installs use `sha256sum`, `shasum`, or `openssl`; Windows uses `Get-FileHash`. A mismatch stops the install. The Python installer works from a local checkout and downloads nothing.
- **Updates and local edits:** each run replaces the installed `humanise` folder in every selected target. Local edits inside an installed copy are overwritten and not merged; keep custom changes in a fork or source checkout. Add `--backup` to `install.sh`, `-Backup` to `install.ps1`, or `--backup` to `scripts/install.py` to copy the previous installed folder to `HUMANISE_BACKUP_DIR` or `~/.humanise/backups/` before replacing it. Backup folders are named `humanise-` plus a UTC timestamp and a counter.
- **Uninstall:** `install.sh --uninstall` (or `curl ... | sh -s -- --uninstall`), `install.ps1 -Uninstall`, or `python scripts/install.py --uninstall` removes `humanise` from the same target roots the installer uses. Combine with `--all`, `--project`, `--target DIR`, or `--dry-run`. Uninstall leaves `VOICE.md` and backup folders alone.
- **Dry run:** `--dry-run` or `-DryRun` prints the target folders without copying or removing anything.

## More ways to install for local agents

### Python installer

```bash
python scripts/install.py           # universal folders plus detected native tool folders
python scripts/install.py --all     # every known user-wide agent folder
python scripts/install.py --project # .agents/skills and .claude/skills in the current folder
python scripts/install.py --target DIR
python scripts/install.py --target DIR --backup
python scripts/install.py --target DIR --uninstall
```

Python 3.9 or newer is the only requirement, and the installer and linter use the standard library only. `--target` installs into `DIR/humanise` and can be repeated. `--backup` saves the previous installed copy before replacing it; `--uninstall` removes it from the selected roots. The installed folder is the full portable skill: `SKILL.md`, `LICENSE`, `references/`, `assets/`, `scripts/`, and `agents/`.

### Open skills CLI

```bash
npx skills add withkeshav/humanise
```

The CLI reads this repository, shows the `humanise` skill, and links it into the agent folders you choose. The command is `skills` (plural), not `skill`.

### Claude Code plugin marketplace

```text
/plugin marketplace add withkeshav/humanise
```

Then open `/plugin`, install **Humanise**, and use the skill. Plugin skills are namespaced by plugin and skill name, so the slash command is `/humanise:humanise`. For the plain `/humanise` command, use the one-line installer or the skills CLI instead.

### Where each agent looks

| Platform | Global skills folder | Project skills folder | How to invoke |
|---|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` | `/humanise [request]` |
| Codex (CLI, IDE, ChatGPT desktop) | `~/.agents/skills/` | `.agents/skills/` | `$humanise`, or `/skills` and pick it |
| OpenCode | `~/.agents/skills/` (native: `~/.config/opencode/skills/`) | `.opencode/skills/` or `.agents/skills/` | Ask for the Humanise skill |
| Grok Build | `~/.agents/skills/` or `~/.cursor/skills/` (Terminal UI also reads `~/.grok/skills/`) | `.agents/skills/` or `.cursor/skills/` | `/humanise` or automatic |
| Cursor | `~/.agents/skills/` or `~/.cursor/skills/` | `.agents/skills/` or `.cursor/skills/` | Ask in Agent chat |
| Gemini CLI | `~/.agents/skills/` or `~/.gemini/skills/` | `.gemini/skills/` or `.agents/skills/` | Ask for the Humanise skill |
| GitHub Copilot | `~/.agents/skills/` or `~/.copilot/skills/` | `.github/skills/` (VS Code) | Ask in Copilot Chat |
| Antigravity (App, CLI, IDE, extensions) | `~/.agents/skills/` (or `~/.gemini/config/skills/` for higher precedence) | `.agents/skills/` | `/humanise`, or automatic |
| Hermes Agent | `~/.hermes/skills/` | Not project-scoped; use `--target` or copy into `~/.hermes/skills/` | `/humanise` |

Platform notes:

- **Codex** scans `.agents/skills` in the current folder and each parent up to the repository root, plus `~/.agents/skills`. Its picker lists skills by name; type `$` in the CLI or IDE extension to mention one.
- **OpenCode** reads `~/.agents/skills/`, `~/.claude/skills/`, `~/.config/opencode/skills/`, and the project-level `.opencode/skills/`, `.claude/skills/`, and `.agents/skills/`. Installing the default already covers OpenCode.
- **Grok Build** reads `.agents/skills/` and `.cursor/skills/` in the workspace and home folder, and also loads skills from Claude and Codex directories. Its Terminal UI adds `~/.grok/skills/`. Ask for the skill by name on the Agents Window, or use `/humanise` in the CLI.
- **Antigravity** reads `.agents/skills/` in the workspace and `~/.agents/skills/` globally. `~/.gemini/config/skills/` takes precedence if you install there instead. Antigravity caps a preloaded `SKILL.md` body at 24 KB and each read at 800 lines or 45 KiB; the portable `SKILL.md` body is about 22.9 KiB and 225 lines, and its references load separately, so it fits. Use the portable folder here, not the single-file web edition.
- **Hermes Agent** keeps all skills in `~/.hermes/skills/`. The one-line installer, `python scripts/install.py --all`, or `--target ~/.hermes/skills` copies it there. Check with `hermes skills list`; start a new session, or use `/reset` or `--now`, if it does not appear in the current one.
- **ChatGPT desktop and Codex** also read `~/.agents/skills/`. On the ChatGPT web app, use the upload flow under "ChatGPT" below.

## Gemini Apps (web and Mac app)

Gemini Apps loads only `SKILL.md` reliably. Reference files can be ignored or fail to load, scripts are not run, and multi-file folder or ZIP uploads have been reported to fail at saving. Humanise therefore ships a **single-file web edition**: every reference, the triage and meaning lock protocol, and all eleven specialist playbooks are inlined into one `SKILL.md`, with no scripts, no extra files, and no web addresses.

1. Run `python scripts/install.py --gemini` (alias: `--web`) or download `dist/gemini/humanise/SKILL.md` from the repository. It is also a release asset.
2. Open [gemini.google.com](https://gemini.google.com), go to **Customize > Skills**, then click **Create > Upload**.
3. Choose **`dist/gemini/humanise/SKILL.md`**, the single file, using the file picker. If your picker only accepts a folder or ZIP, choose the `dist/gemini/humanise/` folder (it directly contains `SKILL.md`, and its name matches `name: humanise`) or `dist/gemini/humanise.zip`.
4. Review the name and description, then click **Create**. Make sure the skill is active on the Skills page.
5. In any chat, type `/` (or `@`) and pick **humanise**, or say "Use the Humanise skill to ...".

Notes for Gemini:

- The single file keeps only `name: humanise` and the description in its frontmatter. It is about 140,100 characters, well within the 500,000 character instructions limit in Google's Gemini skills documentation.
- This is the current Humanise single-file edition. If you uploaded an earlier build, replace it with the new single file.
- If Gemini shows "Use kebab-case for the skill name in SKILL.md" and "Include a SKILL.md file in the main folder" together with "couldn't save your skill", those two bullets are the upload dialog's standing requirements and may not be the actual fault. That save error has also been reported as a Gemini-side failure on multi-file packages and skills with scripts. The single-file edition avoids the package-side causes. If it still fails, refresh the page, try another browser, or use **Create > Create manually** with name `humanise`, the same description, and the body of `dist/gemini/humanise/SKILL.md` pasted as the instructions.
- To update later, rebuild with `python scripts/install.py --gemini` and upload the new single file again, or use **Replace skill** on the Skills page.
- The single file intentionally inlines the full catalogue and all eleven specialist playbooks. A lite edition would drop material that Gemini and Grok cannot load from separate reference files, so Humanise ships one complete web edition instead of a reduced copy.

## Grok (web, iOS, Android)

Grok has native skills on grok.com, iOS, and Android. Upload the same single-file edition:

1. Run `python scripts/install.py --gemini` or download `dist/gemini/humanise/SKILL.md`.
2. On [grok.com](https://grok.com), open **Plugins** in the sidebar, select the **Skills** tab, then choose **New Skill** and upload `dist/gemini/humanise/SKILL.md` (or the ZIP fallback if the UI asks for one).
3. In a chat, ask for the skill by name: "Use the Humanise skill to edit this draft in my voice and audit its citations." Use the same command words in the request (`audit`, `quick`, `voice`, and so on).

Grok Build reads the portable folder from `~/.agents/skills/humanise`, so the one-line installer or `npx skills add` covers it. The web and mobile apps use the uploaded single file.

## claude.ai and Claude Desktop

Upload `dist/humanise.zip` at [claude.ai/customize/skills/yours](https://claude.ai/customize/skills/yours) or, in the desktop app, under **Customize > Skills > Add > Upload skill**. The archive's top level is the `humanise/` folder, with `SKILL.md`, `LICENSE`, `references/`, `assets/`, `scripts/`, and `agents/` inside. Claude also accepts a `.skill` file, or a single `.md` file whose frontmatter has `name` and `description` (the single-file `dist/gemini/humanise/SKILL.md` works as that fallback). Turn the skill on after upload.

## ChatGPT

On the web, open **Plugins > Skills**, select **Add > Upload from your computer**, and choose `dist/humanise.zip` (the full package) or `dist/gemini/humanise/SKILL.md` (the single file). Skills are available on eligible ChatGPT Business, Enterprise, Healthcare, and Edu workspaces, subject to workspace settings and rollout. In a chat, type `@` to select the skill. Uploaded skills are scanned before they become available and may be marked for review.

## Any chat without skill support

Use `dist/humanise-prompt.md`, the single-file instructions without YAML frontmatter: no scripts, no external files, no web addresses.

- Paste it into the custom instructions of a custom GPT, a Claude Project, a Gemini Gem, or any assistant that accepts long instructions.
- Or attach it to a conversation and say: "Follow the Humanise instructions in this file for this draft."
