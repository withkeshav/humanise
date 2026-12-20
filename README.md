# Humanise

A writing and language voice Agent Skill. Humanise edits notes and drafts into clear prose in the writer's own writing voice, then audits every claim, quote, and citation for source integrity.

Built by [Keshav Maheshwari](https://www.withkeshav.com), a cyber security and crypto investigation lawyer in Pune, India, who writes about using AI well. Follow him on X at [@withkeshav](https://x.com/withkeshav).

- Repository: [github.com/withkeshav/humanise](https://github.com/withkeshav/humanise)
- Licence: [MIT](LICENSE)
- Skill ID: `humanise`

"Voice" here means writing voice and language voice: how a writer shapes sentences, rhythm, vocabulary, stance, and emphasis. It does not mean audio, speech, or voice cloning.

Humanise gives a draft the writer's voice. It does two jobs at once:

1. **Writing voice.** Give the draft the writer's voice: their rhythm, emphasis, vocabulary, and specific detail.
2. **Integrity.** Make sure every claim, quote, and source holds up: no invented facts or citations, no patchwriting, gaps marked for the writer.

A sentence can be fully original and still sound generic. It can also sound like the writer and still be plagiarised. Humanise checks both.

**What it does not do:** Humanise does not take AI-written text and disguise it as human, does not evade AI detectors, and does not promise a detector score. It gives a draft the writer's own writing voice and improves it for human readers. The safe position is genuine authorship, a draft history, and honest AI-use disclosure. The skill writes an AI-use log line so that disclosure is easy to make.

## Install in one line

macOS or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
```

Windows PowerShell:

```powershell
irm https://raw.githubusercontent.com/withkeshav/humanise/main/install.ps1 | iex
```

The script downloads the current release from GitHub and installs Humanise for your user account. No admin rights, Python, Node, or git are needed. It always creates the shared folders at `~/.agents/skills/humanise` and `~/.claude/skills/humanise` and `~/.hermes/skills/humanise`, then adds native folders for local tools that are already present on the machine (`~/.config/opencode/skills`, `~/.gemini/config/skills`, `~/.gemini/skills`, `~/.cursor/skills`, `~/.copilot/skills`, `~/.grok/skills`). Run the same line again to update.

Restart or reload your tool if Humanise does not appear.

## Commands and modes

Use a command where your platform supports arguments, or say the same words in plain language anywhere else.

| Command | What it does |
|---|---|
| `/humanise full` | Full protocol: rhythm plan, revised text, integrity audit table, source manifest, rhythm report, questions, AI use log entry. Default for drafts with sources, academic work, citations, or an integrity audit. |
| `/humanise quick` | Quick edit for a short unsourced text. Revised text first, then only notes you must act on. |
| `/humanise audit` | Audit only: integrity audit table, source manifest, questions. No rewrite. |
| `/humanise review` | Review only: findings on passages, without rewriting or editing files. |
| `/humanise voice` | Builds a reusable writing voice profile from a writing sample using the Voice profile template. |
| `/humanise init` | Builds the writing voice profile and saves it as `VOICE.md` in the project root when file tools are available. |
| `/humanise checklist` | Marks the submission checklist from the evidence in the draft and flags what only the writer can confirm. |

On Codex, use `$humanise` instead of `/humanise`. On Gemini Apps, Grok web, ChatGPT web, and claude.ai, write "Use the Humanise skill to ..." or name the command in your request, for example "humanise audit this section". On Claude Code, Antigravity, Hermes, and Grok Build, `/humanise` works.

### Your writing voice file

Writing voice setup is optional and can wait. Try Humanise on a draft first; it works from the draft's existing register with no setup. When you want Humanise to learn your writing voice, run `/humanise init` with two or three paragraphs you wrote, or fill `skills/humanise/assets/voice-profile-template.md` yourself, and save the result as `VOICE.md` in a project root. `VOICE.md` is a writing and language voice profile, not an audio sample. Later runs read `VOICE.md` first and use it as the writing sample. On the web, `/humanise voice` returns the completed profile so you can paste it into a message or a project instruction.

## Triage, specialists, and meaning lock

Before editing, Humanise triages the writing: genre, audience, destination, sources, and stakes. It then routes the work to one or more of eleven specialists and decides how much freedom a style edit may have.

| Stakes | Examples | Freedom to edit |
|---|---|---|
| Level 0, expressive | Social posts, personal essays, fiction | High. Real-world facts still cannot be invented. |
| Level 1, professional | Workplace email, web copy, marketing, blogs | Preserve offers, commitments, evidence, prices, links, and disclosures. |
| Level 2, evidence-based | Academic work, research, technical docs, journalism | Preserve claims, data, citations, qualifications, and uncertainty. |
| Level 3, meaning-critical | Contracts, legal terms, policies, regulatory text, finance reports, investment or tax text, medical or safety instructions | **Meaning lock.** Minimal, meaning-preserving edits only. Flag ambiguity instead of guessing. |

**In the name of giving voice, Humanise never changes the soul of the writing.** Under meaning lock, no defined term, operative verb, negation, condition, scope, right, duty, number, unit, period, date, forecast, risk factor, qualifier, disclaimer, or cross-reference is changed for style. Ambiguity is marked with `[LEGAL REVIEW NEEDED: ...]`, `[FINANCE REVIEW NEEDED: ...]`, or `[CITATION NEEDED: ...]`. Output is not legal, financial, tax, or accounting advice. When genres overlap, the higher-stakes specialist and meaning lock win.

The eleven specialists:

| Specialist | Use for |
|---|---|
| academic-writing | papers, theses, literature reviews, research reports, grant proposals |
| social-media | LinkedIn, X, Instagram, Threads, short video scripts |
| copywriting | ads, landing pages, product pages, sales emails, calls to action |
| blog-website | blog posts, newsletters, personal essays, About and service pages |
| email-workplace | emails, memos, status updates, meeting notes, chat messages |
| fiction-narrative | fiction, memoir, narrative nonfiction, scripts |
| technical-docs | READMEs, API docs, tutorials, release notes, help center |
| voice-rhythm | `VOICE.md`, writing voice matching, rhythm diagnosis, English variants |
| source-integrity | citation, quote, reference, plagiarism, and claim audits |
| legal-writing | contracts, terms, policies, legal memos, regulatory text |
| finance-writing | finance reports, earnings text, investor memos, finance policies |

Local harnesses that support subagents get eleven Claude Code plugin agents and eleven Codex TOML agents. Every other platform, including web apps, reads the matching playbook from the single-file edition.

## Which file do I need?

| Where you use it | File or folder | How it gets there |
|---|---|---|
| Claude Code, Codex, OpenCode, Cursor, Gemini CLI, GitHub Copilot, Antigravity, Hermes, Grok Build, ChatGPT desktop | `skills/humanise/` | One-line installer, Python installer, `npx skills add`, or copy the folder |
| Gemini Apps (web and Mac app) | `dist/gemini/humanise/SKILL.md` | Customize > Skills > Create > Upload, choose the single file |
| Grok (web, iOS, Android) | `dist/gemini/humanise/SKILL.md` | grok.com > Plugins > Skills > New Skill, upload the single file |
| claude.ai and Claude Desktop | `dist/humanise.zip` | Customize > Skills > Add > Upload skill |
| ChatGPT on the web (where Skills is enabled) | `dist/humanise.zip` or the single `SKILL.md` | Plugins > Skills > Add > Upload from your computer |
| Any chat tool without skill support | `dist/humanise-prompt.md` | Paste into custom instructions, or attach it and ask the model to follow it |

## More ways to install for local agents

### Python installer

```bash
python scripts/install.py           # universal folders plus detected native tool folders
python scripts/install.py --all     # every known user-wide agent folder
python scripts/install.py --project # .agents/skills and .claude/skills in the current folder
python scripts/install.py --target DIR
```

Python 3.9 or newer is the only requirement, and the installer and linter use the standard library only. `--target` installs into `DIR/humanise` and can be repeated. The installed folder is the full portable skill: `SKILL.md`, `LICENSE`, `references/`, `assets/`, `scripts/`, and `agents/`.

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
- **Antigravity** reads `.agents/skills/` in the workspace and `~/.agents/skills/` globally. `~/.gemini/config/skills/` takes precedence if you install there instead. Antigravity caps a preloaded `SKILL.md` body at 24 KB and each read at 800 lines or 45 KiB; the portable `SKILL.md` body is about 23.3 KiB and 225 lines, and its references load separately, so it fits. Use the portable folder here, not the single-file web edition.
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

- The single file keeps only `name: humanise` and the description in its frontmatter. It is about 129,300 characters, well within the 500,000 character instructions limit in Google's Gemini skills documentation.
- This is the current Humanise single-file edition. If you uploaded an earlier build, replace it with the new single file.
- If Gemini shows "Use kebab-case for the skill name in SKILL.md" and "Include a SKILL.md file in the main folder" together with "couldn't save your skill", those two bullets are the upload dialog's standing requirements and may not be the actual fault. That save error has also been reported as a Gemini-side failure on multi-file packages and skills with scripts. The single-file edition avoids the package-side causes. If it still fails, refresh the page, try another browser, or use **Create > Create manually** with name `humanise`, the same description, and the body of `dist/gemini/humanise/SKILL.md` pasted as the instructions.
- To update later, rebuild with `python scripts/install.py --gemini` and upload the new single file again, or use **Replace skill** on the Skills page.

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

## Usage examples

- **Full protocol:** "Use Humanise on this section. Here are my notes and the source PDFs. Use APA 7th. My writing sample is below."
- **Quick edit:** "Humanise this email in quick mode so it sounds less stiff. Keep it under 150 words."
- **Audit only:** "Humanise audit this literature review for patchwriting and missing citations. Don't rewrite it."
- **Contract or finance review:** "Humanise review this clause for clarity. Do not change its legal effect. Flag anything ambiguous."
- **Writing voice setup:** "Humanise init from the three paragraphs below and save it as VOICE.md."
- **Writing voice only:** "Humanise voice on this sample. Don't rewrite anything yet."
- **Checklist:** "Humanise checklist this chapter before I submit it."
- **Writing voice match:** "Match the writing voice in `VOICE.md`. No em dashes. Mark anything you cannot source."

The skill asks for little before starting. If sources or a writing sample are missing, it makes a usable first pass and marks what it needs with `[CITATION NEEDED: what is missing]` or `[UNVERIFIED: check DOI or URL]`.

## What is inside

```text
README.md, CHANGELOG.md, CONTRIBUTING.md, SECURITY.md, CITATION.cff, LICENSE
install.sh, install.ps1              one-line cross-platform installers
.gitignore, .gitattributes           Git housekeeping and line endings
.github/
  workflows/ci.yml                   runs tests and checks that dist/ is current
  ISSUE_TEMPLATE/                    bug report, feature request, contact links
  PULL_REQUEST_TEMPLATE.md           contributor checklist
.claude-plugin/
  plugin.json                        Claude Code plugin manifest (v0.1.0, MIT)
  marketplace.json                   lets Claude Code install from this repo
agents/                              eleven Claude Code plugin specialist agents
skills/humanise/
  SKILL.md                           core instructions (licence MIT)
  LICENSE                            MIT licence copy carried with every install
  references/
    triage.md                        genre, stakes, routing, meaning-lock checklist
    specialists/                     eleven specialist playbooks with Subagent briefs
    patterns.md                      36 machine-writing patterns with before/after examples
    integrity-audit.md               categories A to H, placeholders, citation checks, table templates
    submit-checklist.md              pre-submission checklist for authorship, similarity, and style
    research.md                      how Turnitin, watermarks, and provenance systems work, and why "undetectable" is the wrong goal
  assets/voice-profile-template.md   fill-in voice profile; save yours as VOICE.md
  scripts/lint.py                    optional stdlib-only prose linter
  agents/                            openai.yaml and eleven Codex TOML specialist agents
scripts/install.py                   installer, packager, and specialist manifest generator
tests/test_lint.py                   unit tests for linter, package, installer, manifests, and distributions
dist/
  gemini/humanise/SKILL.md           single-file web edition for Gemini Apps and Grok
  gemini/humanise.zip                same single file zipped with humanise/ at the top (fallback)
  humanise.zip                       full multi-file package for claude.ai, Claude Desktop, ChatGPT
  humanise-prompt.md                 paste-ready prompt for chats without skill support
```

The single-file edition, paste-ready prompt, Claude specialist agents, and Codex specialist agents are generated from `skills/humanise/` by `scripts/install.py`. Edit the source, not the generated copies.

## Optional linter

`skills/humanise/scripts/lint.py` counts the countable parts of the self-check. It is not an AI detector and never produces a score. The single-file web edition and paste-ready prompt have no scripts, so the model does those checks by reading.

```bash
python skills/humanise/scripts/lint.py draft.md
python skills/humanise/scripts/lint.py draft.md --json
python skills/humanise/scripts/lint.py draft.md --fail-on-findings
```

It reports em dashes and spaced double hyphens; stock words and phrases; mechanical connectors; negative parallelism; trailing `-ing` clauses; sentence length range, median, mean, standard deviation, and similar-length runs; paragraph lengths; repeated openers; and placeholders. A single hit is often fine in context. Review the flagged passages instead of chasing a zero count.

## Tests

```bash
python -B -m unittest discover -s tests -v
```

The tests cover the linter, portable frontmatter, licence, commands, specialist playbooks, generated Claude and Codex agents, triage and meaning lock, installer target detection, ZIP reproducibility, and the single-file web edition.

## Rebuild and update

```bash
python scripts/install.py --gemini        # dist/gemini/humanise/SKILL.md, dist/gemini/humanise.zip, dist/humanise-prompt.md
python scripts/install.py --zip           # dist/humanise.zip (full multi-file package)
python scripts/install.py --gemini --zip  # both packages, plus fresh specialist manifests
python scripts/install.py --all           # refresh every known user-wide agent install
```

## Project docs

- [Wiki](https://github.com/withkeshav/humanise/wiki): installation, commands, web apps, meaning lock, maintenance, and FAQ.
- [CHANGELOG.md](CHANGELOG.md): what changed in each release.
- [CONTRIBUTING.md](CONTRIBUTING.md): how to help, the style rules, and the pull request checklist.
- [SECURITY.md](SECURITY.md): how to report a security problem privately.
- [CITATION.cff](CITATION.cff): citation details for academic use.

## Publishing and marketplaces

- Repository: [github.com/withkeshav/humanise](https://github.com/withkeshav/humanise). Share the one-line installers for local tools, `npx skills add withkeshav/humanise`, the single file for Gemini Apps and Grok, and `dist/humanise.zip` for claude.ai, Claude Desktop, and ChatGPT.
- **No official marketplace listing yet.** Official Claude and ChatGPT plugin directories need review processes and real usage evidence. The GitHub repo, one-line installers, skills CLI, uploadable packages, and Claude Code's repo-based plugin marketplace are enough to prove the skill first. Apply for listings later, once there are users and feedback to point to.
- Impeccable-style installer polish (interactive provider detection, update command, hooks, and a dedicated site) is optional future work.

## Credits and sources

- *Human writing and integrity protocol* by Keshav Maheshwari (December 2026), included in this repository as `Human writing and integrity protocol.pdf`. The skill structure, voice workflow, A to H audit, output formats, and submission checklist come from it.
- Pattern research draws on Wikipedia's *Signs of AI writing* (WikiProject AI Cleanup), and on the public discussion of humaniser skills such as `blader/humanizer`. All before/after examples here are original.
- Packaging and context-file ideas (`VOICE.md`, commands, specialist subagents, multi-agent manifests) are inspired by [Impeccable](https://github.com/pbakaus/impeccable) by Paul Bakaus. No Impeccable content is included here.
- Turnitin product claims and provider watermark and provenance details in `references/research.md` were checked against primary sources on 20 December 2026. Figures the original brief could not trace are flagged and are not repeated as fact.
- Platform packaging was checked against current documentation on 20 December 2026 for Gemini Apps, Grok, Claude skills, Claude Code plugins, ChatGPT and Codex skills, OpenCode, Antigravity, Hermes Agent, and the skills CLI.

## How these docs are written

These docs follow Humanise's own rules: plain prose, no em dashes, no stock AI phrasing, claims checked against sources, and an honest AI-use record. They are drafted and edited with AI help and reviewed by the author. They are not offered as proof of detector evasion or human authorship.

## Author

Keshav Maheshwari is a lawyer in cyber security and crypto investigation based in Pune, India. He investigates crypto-related incidents, builds tools to examine evidence, and writes about using AI well.

- Website: [withkeshav.com](https://www.withkeshav.com)
- X: [@withkeshav](https://x.com/withkeshav)
- GitHub: [@withkeshav](https://github.com/withkeshav)

## Licence

MIT, for the whole repository: skill text, references, docs, scripts, tests, and data files. See [LICENSE](LICENSE). Anyone may use, copy, modify, merge, publish, distribute, sublicense, or sell copies of the work, including commercially, provided the copyright notice and permission notice are kept. The work comes with no warranty.

MIT is the right single licence here because the repository ships executable scripts, tests, and plugin manifests as well as writing. Creative Commons itself advises against using CC BY 4.0 for software. If attribution for the written work needs to be stronger later, the text can be dual-licensed under CC BY 4.0 while the scripts stay MIT.

## Disclaimer

Humanise does not promise any detector result and should not be used to hide AI use. Follow your institution's, publisher's, or client's AI disclosure rules. You remain responsible for every claim, citation, and quotation in your work.
