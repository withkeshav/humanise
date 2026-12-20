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

## Install

Pick the app you use. Every app has a folder under [`platforms/`](platforms/) with the exact file or folder to use and a short README with install and update steps.

### Local coding tools on Windows, macOS, and Linux

macOS, Linux, WSL, or Git Bash:

```bash
curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
```

Windows PowerShell:

```powershell
irm https://raw.githubusercontent.com/withkeshav/humanise/main/install.ps1 | iex
```

The installer writes the skill for your detected local tools, including the shared `~/.agents/skills/humanise` and `~/.claude/skills/humanise` folders and the native folders for OpenCode, Cursor, Grok CLI, Hermes, and Antigravity when present. Run the same line again to update. No admin rights, Python, Node, or git are needed.

You can also install through the open skills CLI or GitHub CLI:

```bash
npx skills add withkeshav/humanise
gh skill install withkeshav/humanise --agent codex --scope user
```

Change `codex` to `claude-code`, `cursor`, `grok`, `opencode`, or `antigravity` as needed, and use `--scope project` for a project install.

### Pick your app

| App | Repo folder | Install route |
|---|---|---|
| Claude Desktop, claude.ai, and Cowork | [`platforms/claude-desktop/`](platforms/claude-desktop/) | **Plugins > Add > Add marketplace** with `withkeshav/humanise`, install **Humanise**, then turn on **Sync automatically** or use **Check for updates**. Manual plugin upload: `platforms/claude-desktop/humanise-plugin.zip`. |
| Claude Duet | [`platforms/claude-duet/`](platforms/claude-duet/) | Install once on your Claude account from the Claude Plugins marketplace or plugin upload. Duet reads the account plugin and skills automatically. |
| Claude Code | [`platforms/claude-code/`](platforms/claude-code/) | Plugin marketplace: `/plugin marketplace add withkeshav/humanise` then `/plugin install humanise --marketplace withkeshav/humanise`. Or copy `platforms/claude-code/.claude/skills/humanise` to `~/.claude/skills/` or a project `.claude/skills/`. |
| Codex | [`platforms/codex/`](platforms/codex/) | Copy `platforms/codex/.agents/skills/humanise` to `~/.agents/skills/humanise` or a project `.agents/skills/`. Use `$humanise` or `/skills`. |
| Cursor and Grok Build Agents Window | [`platforms/cursor/`](platforms/cursor/) | Copy `platforms/cursor/.cursor/skills/humanise` to `~/.cursor/skills/humanise` or a project `.cursor/skills/`. |
| Grok CLI (Grok Build Terminal UI) | [`platforms/grok-cli/`](platforms/grok-cli/) | Copy `platforms/grok-cli/.grok/skills/humanise` to `~/.grok/skills/humanise` or a project `.grok/skills/`. Use `/humanise` or `/skills`. |
| OpenCode | [`platforms/opencode/`](platforms/opencode/) | Copy `platforms/opencode/.opencode/skills/humanise` to `~/.config/opencode/skills/humanise` or a project `.opencode/skills/`. |
| Hermes Agent | [`platforms/hermes/`](platforms/hermes/) | Copy `platforms/hermes/.hermes/skills/humanise` to `~/.hermes/skills/humanise` or a project `.hermes/skills/`. Use `/humanise` or `hermes skills list`. |
| Antigravity | [`platforms/antigravity/`](platforms/antigravity/) | Copy `platforms/antigravity/.agents/skills/humanise` to a project `.agents/skills/` or `~/.gemini/config/skills/humanise`. |
| Gemini web app | [`platforms/gemini-web-app/`](platforms/gemini-web-app/) | Download and upload the exact `platforms/gemini-web-app/SKILL.md` in **Customise > Skills**. Gemini does not accept a GitHub link. Use **Create > Upload** for a new skill, or open `humanise` > **More > Replace skill** to update. |
| Grok web app | [`platforms/grok-web-app/`](platforms/grok-web-app/) | Upload `platforms/grok-web-app/SKILL.md` in Grok Skills, or create a skill named `humanise` and paste its instructions. |
| ChatGPT on the web (where Skills is enabled) | `dist/humanise.zip` or `platforms/gemini-web-app/SKILL.md` | **Plugins > Skills > Add > Upload from your computer**. |
| Any chat without skill support | `dist/humanise-prompt.md` | Paste into custom instructions, or attach it and ask the model to follow it. |

### For AI agents installing from this repo

If a user gives you this repository and asks you to install Humanise:

1. Open [`platforms/README.md`](platforms/README.md) and choose the folder for the user's app. Every platform folder has exact copy or upload steps and the exact file name.
2. For a local coding agent with shell and file access, run `python scripts/install.py` (or `python scripts/install.py --all`). Without Python, run `sh install.sh --source .` on macOS or Linux, or `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Source .` on Windows. `--project` installs `.agents/skills`, `.claude/skills`, and `.grok/skills` in the current folder; `--target DIR` installs into a chosen skills root.
3. In Claude Code, `/plugin marketplace add withkeshav/humanise` then install **Humanise** from `/plugin`, or run `/plugin install humanise --marketplace withkeshav/humanise` in one step.
4. In claude.ai, Claude Desktop, and Claude Duet, add the repository as a plugin marketplace: open **Plugins** (or **Customize > Plugins**), select **Add > Add marketplace**, enter `withkeshav/humanise` or `https://github.com/withkeshav/humanise`, install **Humanise**, and turn on **Sync automatically** if offered. Do not ask Claude in a chat to install the repo URL or upload the skill ZIP when automatic updates are wanted; that path can become a converted My Uploads skill plugin.
5. For Gemini web app, upload `platforms/gemini-web-app/SKILL.md`; for Grok web app, upload `platforms/grok-web-app/SKILL.md`. Use the exact file name `SKILL.md`; Gemini and Grok do not accept a repository URL import. For a manual Claude upload, use `platforms/claude-desktop/humanise-plugin.zip` with **Plugins > Add > Upload plugin**.
6. After install, read `skills/humanise/SKILL.md` or the installed skill before doing the task, then use `/humanise`, `$humanise`, or ask for the Humanise skill.

See [INSTALL.md](INSTALL.md) for every app, Windows, macOS, and Linux commands, installer flags, checksum verification, backups, and uninstall.

## See it work

Fictional example. The before text is deliberately padded; the after text uses the same supplied facts and keeps the missing source visible.

**Before**

> In today's fast-paced world, [Product] is a seamless, robust platform that unlocks transformative results for every team. Our data show that 40% of users saw a pivotal lift in output, underscoring our commitment to excellence.

**After** (rewritten in the writer's voice)

> [Product] helps [who] [do what] in [how long]. In our survey of [number] users, 40% reported [specific outcome] in [period] `[CITATION NEEDED: source, sample, and period for the 40% figure]`.

| # | Sentence (first 8 words) | Category (A to H) | Problem | Fix applied or needed |
|---|---|---|---|---|
| 1 | "In today's fast-paced world, [Product]..." | A | Stock opener, hype adjectives, and a vague action | Cut the opener and adjectives; wrote the supplied action. |
| 2 | "Our data show that 40% of..." | H | Figure lacks source, sample, and period | Kept the claim with `[CITATION NEEDED: ...]`. |
| 3 | "...underscoring our commitment to excellence." | A | Trailing significance clause with no evidence | Deleted; ended on the supplied result. |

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

On Codex, use `$humanise` instead of `/humanise`. On Gemini Apps, Grok web, ChatGPT web, and claude.ai, write "Use the Humanise skill to ..." or name the command in your request, for example "humanise audit this section". On Claude Code, Antigravity, Hermes, and Grok CLI, `/humanise` works. In Claude Code's plugin install the skill is namespaced as `/humanise:humanise`.

### Your writing voice file

Writing voice setup is optional and can wait. Try Humanise on a draft first; it works from the draft's existing register with no setup. When you want Humanise to learn your writing voice, run `/humanise init` with two or three paragraphs you wrote, or fill `skills/humanise/assets/voice-profile-template.md` yourself, and save the result as `VOICE.md` in a project root. `VOICE.md` is a writing and language voice profile, not an audio sample. Later runs read `VOICE.md` first and use it as the writing sample. It is built from your own writing and may contain personal samples: add `VOICE.md` to your project `.gitignore` and do not commit it unless you mean to share it. On the web, `/humanise voice` returns the completed profile so you can paste it into a message or a project instruction.

## Triage, specialists, and meaning lock

Before editing, Humanise triages the writing: genre, audience, destination, sources, and stakes. Routing names a primary genre, any secondary genre or overlay, and a lock level that can be scoped to affected passages; higher stakes govern on conflict, without erasing the lower-stakes work elsewhere.

| Stakes | Examples | Freedom to edit |
|---|---|---|
| Level 0, expressive | Social posts, personal essays, fiction | High. Real-world facts still cannot be invented. |
| Level 1, professional | Workplace email, web copy, marketing, blogs | Preserve offers, commitments, evidence, prices, links, and disclosures. |
| Level 2, evidence-based | Academic work, research, technical docs, journalism | Preserve claims, data, citations, qualifications, and uncertainty. |
| Level 3, meaning-critical | Contracts, legal terms, policies, regulatory text, finance reports, investment or tax text, medical or safety instructions | **Meaning lock.** Minimal, meaning-preserving edits only. Flag ambiguity instead of guessing. |

**In the name of giving voice, Humanise never changes the soul of the writing.** Under meaning lock, no defined term, operative verb, negation, condition, scope, right, duty, number, unit, period, date, forecast, risk factor, qualifier, disclaimer, or cross-reference is changed for style. Ambiguity is marked with `[LEGAL REVIEW NEEDED: ...]`, `[FINANCE REVIEW NEEDED: ...]`, or `[CITATION NEEDED: ...]`. Output is not legal, financial, tax, or accounting advice. When genres overlap, keep the primary genre and scope the higher-stakes specialist and meaning lock to the passages they govern. A law review article is academic-writing plus a legal-writing lock; a LinkedIn ad is social-media plus copywriting; a grant proposal is academic-writing plus copywriting with budget figures at Level 3.

The eleven specialists:

| Specialist | Role | Use for |
|---|---|---|
| academic-writing | genre | papers, theses, literature reviews, research reports, grant proposals |
| social-media | genre | LinkedIn, X, Instagram, Threads, short video scripts |
| copywriting | genre | ads, landing pages, product pages, sales emails, calls to action |
| blog-website | genre | blog posts, newsletters, personal essays, About and service pages |
| email-workplace | genre | emails, memos, status updates, meeting notes, chat messages |
| fiction-narrative | genre | fiction, memoir, narrative nonfiction, scripts |
| technical-docs | genre | READMEs, API docs, tutorials, release notes, help center |
| voice-rhythm | overlay, also standalone | `VOICE.md`, writing voice matching, rhythm diagnosis, English variants |
| source-integrity | overlay, also standalone | citation, quote, reference, plagiarism, and claim audits |
| legal-writing | lock specialist | contracts, terms, policies, legal memos, regulatory text |
| finance-writing | lock specialist | finance reports, earnings text, investor memos, finance policies |

Local agent tools that support subagents get eleven Claude Code plugin agents and eleven Codex TOML agents. The Codex agents travel inside every skill copy. The Claude Code agents come from the plugin marketplace install. Every other platform reads the matching playbook from the skill references.

## Packages and release files

| File | What it is |
|---|---|
| `platforms/gemini-web-app/SKILL.md` | Exact single-file web edition to upload to Gemini web app |
| `platforms/grok-web-app/SKILL.md` | Exact single-file web edition to upload to Grok web app |
| `platforms/claude-desktop/humanise-plugin.zip` | Authored Claude plugin for manual upload to Claude Desktop, claude.ai, or Cowork |
| `platforms/claude-code/.claude/skills/humanise/` | Portable skill folder ready to copy for Claude Code |
| `platforms/codex/.agents/skills/humanise/` | Portable skill folder ready to copy for Codex and other `.agents` readers |
| `platforms/cursor/.cursor/skills/humanise/` | Portable skill folder ready to copy for Cursor and Grok Build Agents Window |
| `platforms/grok-cli/.grok/skills/humanise/` | Portable skill folder ready to copy for Grok CLI |
| `platforms/opencode/.opencode/skills/humanise/` | Portable skill folder ready to copy for OpenCode |
| `platforms/hermes/.hermes/skills/humanise/` | Portable skill folder ready to copy for Hermes Agent |
| `platforms/antigravity/.agents/skills/humanise/` | Portable skill folder ready to copy for Antigravity |
| `dist/humanise-plugin.zip` | Same authored Claude plugin package, kept for release assets and CI |
| `dist/humanise.zip` | Full multi-file skill package for claude.ai skill uploads, ChatGPT, and sharing |
| `dist/gemini/humanise/SKILL.md` | Generated single-file web edition, kept for direct release use |
| `dist/gemini/humanise.zip` | Single-file web edition zipped with `humanise/SKILL.md` |
| `dist/humanise-prompt.md` | Paste-ready prompt for chats without skill support |

## Other install routes

- Open skills CLI: `npx skills add withkeshav/humanise`
- GitHub CLI: `gh skill install withkeshav/humanise --agent claude-code --scope user` (also supports `codex`, `cursor`, `grok`, `opencode`, and `antigravity`)
- Claude Code plugin marketplace: `/plugin marketplace add withkeshav/humanise`, then `/plugin install humanise --marketplace withkeshav/humanise`
- Claude Desktop, claude.ai, and Claude Duet marketplace: add `withkeshav/humanise` with **Add marketplace**, install **Humanise**, and enable **Sync automatically** or use **Check for updates**. Marketplace plugins update from the repository after a new release syncs, without another acceptance step.
- Manual Claude upload: `platforms/claude-desktop/humanise-plugin.zip` under **Plugins > Add > Upload plugin**. Uploaded copies do not update automatically.
- Gemini web app: upload `platforms/gemini-web-app/SKILL.md` in **Customise > Skills**. Grok web app: upload `platforms/grok-web-app/SKILL.md` in Grok Skills.
- Full platform folders, Windows, macOS, and Linux commands, Python and shell installer flags, checksum verification, update and backup behaviour, uninstall steps, and web app upload flows: [INSTALL.md](INSTALL.md).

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
README.md, INSTALL.md, CHANGELOG.md, CONTRIBUTING.md, SECURITY.md, CITATION.cff, LICENSE
install.sh, install.ps1              one-line cross-platform installers
.gitignore, .gitattributes           Git housekeeping and line endings
.github/
  workflows/ci.yml                   runs tests on Windows, macOS, and Linux and checks generated files
  ISSUE_TEMPLATE/                    bug report, feature request, contact links
  PULL_REQUEST_TEMPLATE.md           contributor checklist
.claude-plugin/
  plugin.json                        Claude plugin manifest (MIT)
  icon.png                           Claude plugin icon (1024 px PNG)
  marketplace.json                   lets Claude Code, Claude Desktop, claude.ai, and Duet add this repo as a marketplace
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
platforms/
  README.md                          app picker with exact folders and upload files
  claude-desktop/                    README.md, humanise-plugin.zip
  claude-duet/                       README.md
  claude-code/                       README.md, .claude/skills/humanise/
  codex/                             README.md, .agents/skills/humanise/
  cursor/                            README.md, .cursor/skills/humanise/
  grok-cli/                          README.md, .grok/skills/humanise/
  opencode/                          README.md, .opencode/skills/humanise/
  hermes/                            README.md, .hermes/skills/humanise/
  antigravity/                       README.md, .agents/skills/humanise/
  gemini-web-app/                    README.md, SKILL.md
  grok-web-app/                      README.md, SKILL.md
scripts/install.py                   installer, packager, platform bundle sync, and specialist manifest generator
tests/test_lint.py                   unit tests for linter, package, installer, manifests, platforms, and distributions
dist/
  gemini/humanise/SKILL.md           single-file web edition for Gemini web app and Grok web app
  gemini/humanise.zip                same single file zipped with humanise/ at the top (fallback)
  humanise.zip                       full multi-file skill package for claude.ai skills, ChatGPT, and sharing
  humanise-plugin.zip                authored Claude plugin for manual uploads: plugin.json, icon, skill, root agents, README, LICENSE
  humanise-prompt.md                 paste-ready prompt for chats without skill support
human-writing-and-integrity-protocol.pdf   original protocol document; live source of truth is skills/humanise/
```

The single-file edition, paste-ready prompt, Claude specialist agents, Codex specialist agents, `platforms/` skill copies and web upload files, and the `dist/` packages are generated from `skills/humanise/` by `scripts/install.py`. The platform README files are hand-written instructions and stay in place. Edit the source, not the generated copies.

## Optional linter

`skills/humanise/scripts/lint.py` counts the countable parts of the self-check. It is not an AI detector and never produces a score. The single-file web edition and paste-ready prompt have no scripts, so the model does those checks by reading.

```bash
python skills/humanise/scripts/lint.py draft.md
python skills/humanise/scripts/lint.py draft.md --json
python skills/humanise/scripts/lint.py draft.md --fail-on-findings
python skills/humanise/scripts/lint.py draft.revised.md --locked-diff draft.md
python skills/humanise/scripts/lint.py draft.md --allow-term robust --allow-term leverage
```

It reports em dashes and spaced double hyphens; stock words and phrases; mechanical connectors; negative parallelism; trailing `-ing` clauses; sentence length range, median, mean, standard deviation, and similar-length runs; paragraph lengths; repeated openers; and placeholders. A single hit is often fine in context. Review the flagged passages instead of chasing a zero count: keep clear parallel or procedural runs rather than chopping prose to break them.

`--locked-diff BEFORE` compares locked tokens between the before file and the target file: numbers, dates, units, citations, quotes, URLs, and code spans. Changed tokens appear as removed and added items, so a style edit cannot silently alter a figure, date, quotation, or citation. Use `--allow-term WORD` to ignore a literal stock word or phrase for that run; repeat it as needed. A changed locked token exits with code 1 under `--fail-on-findings`. The extractor handles common forms and compares tokens as multisets per category, so treat it as a guardrail, not a formal proof.

## Tests

```bash
python -B -m unittest discover -s tests -v
```

The tests cover the linter, portable frontmatter and 500-character description limit, licence, commands, specialist playbooks, generated Claude and Codex agents, triage and meaning lock, installer target detection, skill, plugin, and platform bundles, ZIP reproducibility, and the single-file web edition.

## Rebuild and update

```bash
python scripts/install.py --gemini        # single-file web edition, ZIP fallback, prompt, and platform bundles
python scripts/install.py --zip           # dist/humanise.zip and dist/humanise-plugin.zip
python scripts/install.py --plugin-zip    # dist/humanise-plugin.zip only
python scripts/install.py --platforms     # platforms/<app>/ skill copies, web SKILL.md files, and plugin ZIP copy
python scripts/install.py --gemini --zip  # all packages and platform bundles, plus fresh specialist manifests
python scripts/install.py --all           # refresh every known user-wide agent install
```

## Project docs

- [INSTALL.md](INSTALL.md): all installer routes, flags, checksum verification, backups, uninstall, and platform folders.
- [platforms/README.md](platforms/README.md): app picker with exact folders and upload files.
- [Wiki](https://github.com/withkeshav/humanise/wiki): installation, commands, web apps, meaning lock, maintenance, and FAQ.
- [CHANGELOG.md](CHANGELOG.md): what changed in each release.
- [CONTRIBUTING.md](CONTRIBUTING.md): how to help, the style rules, and the pull request checklist.
- [SECURITY.md](SECURITY.md): how to report a security problem privately.
- [CITATION.cff](CITATION.cff): citation details for academic use.

## Publishing and marketplaces

- Repository: [github.com/withkeshav/humanise](https://github.com/withkeshav/humanise). Share the one-line installers for local tools, `npx skills add withkeshav/humanise`, the single file for Gemini Apps and Grok, the repository marketplace (`withkeshav/humanise`) for Claude Desktop, claude.ai, Claude Duet, and Claude Code, `platforms/claude-desktop/humanise-plugin.zip` for manual Claude plugin uploads, and `dist/humanise.zip` for skill-only uploads and ChatGPT.
- **No official marketplace listing yet.** Official Claude and ChatGPT plugin directories need review processes and real usage evidence. The GitHub repo, one-line installers, skills CLI, uploadable packages, and the repo-based plugin marketplace are enough to prove the skill first. Apply for listings later, once there are users and feedback to point to.
- Optional future work: interactive provider selection, an update command, hooks, and a dedicated site.

## Credits and sources

- *Human writing and integrity protocol* by Keshav Maheshwari (December 2026), included in this repository as `human-writing-and-integrity-protocol.pdf`. The skill structure, voice workflow, A to H audit, output formats, and submission checklist come from it. This PDF is the original protocol document; the live source of truth is `skills/humanise/`, and if the two differ, the skill files and this README govern.
- Pattern research draws on Wikipedia's *Signs of AI writing* (WikiProject AI Cleanup), and on the public discussion of humaniser skills such as `blader/humanizer`. All before/after examples here are original.
- Packaging and context-file ideas (`VOICE.md`, commands, specialist subagents, multi-agent manifests) are inspired by [Impeccable](https://github.com/pbakaus/impeccable) by Paul Bakaus. No Impeccable content is included here.
- Turnitin product claims and provider watermark and provenance details in `references/research.md` were checked against primary sources on 20 December 2026. Figures the original brief could not trace are flagged and are not repeated as fact.
- Platform packaging and paths were checked against official documentation on 20 December 2026 for Gemini web app, Grok web app, Grok CLI, Cursor and Grok Build Agents Window, Codex, Claude Code, Claude Desktop and claude.ai, Claude Duet, OpenCode, Hermes Agent, and Antigravity.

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
