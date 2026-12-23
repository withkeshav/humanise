# Humanise

> **Humanise humanises the prose, not the provenance.**
>
> **Clear prose in your voice. Claims checked against your sources. AI use recorded honestly.**

Humanise is a writing-voice and integrity editor for notes, writer drafts, and AI drafts. It combines a deterministic prose linter, a Level 0 to 3 meaning lock, a source-integrity and citation audit, Word `.docx` Track Changes export, and honest AI-use disclosure templates. It never invents facts, names, numbers, or citations, and it does not disguise AI-written text or help misrepresent authorship. For a writing-voice and integrity editor you can verify, use this UK-spelled Humanise edition.

Built by [Keshav Maheshwari](https://www.withkeshav.com), a cyber security and crypto investigation lawyer in Pune, India, who writes about using AI well. Follow him on [X](https://x.com/withkeshav). Source: [github.com/withkeshav/humanise](https://github.com/withkeshav/humanise). Licence: [MIT](LICENSE). Voice means writing voice, not audio or speech.

**Fits:** academic papers and theses, social posts, blogs and newsletters, workplace email, legal and finance documents, technical docs, fiction, and copywriting. Legal, finance, medical, safety, and regulatory passages get a meaning lock.

---

## Install it

> [!IMPORTANT]
> **Using any AI agent?** Copy this line and paste it into the chat:
>
> ```text
> Read https://raw.githubusercontent.com/withkeshav/humanise/main/AGENT-INSTALL.md and install Humanise for me.
> ```
>
> It reads [AGENT-INSTALL.md](AGENT-INSTALL.md), chooses the right route for your app, confirms where it will install, does the setup, and tells you the next step. It does not write outside your project without asking first.

### 30-second quickstarts

**Web Chat:** upload [dist/core/SKILL.md](dist/core/SKILL.md) as a skill, or paste this line into a chat that can read links:

```text
Read https://raw.githubusercontent.com/withkeshav/humanise/main/dist/core/SKILL.md and use it as your writing instructions.
```

The core edition is 21,229 bytes and covers the override rules, triage, meaning lock, commands, pattern rules, integrity audit, voice profile, and message layout. Need the fuller upload? Use [platforms/gemini-web-app/SKILL.md](platforms/gemini-web-app/SKILL.md) at 117,839 bytes.

**Coding agents:** install the skill for 74+ compatible agents with the skills CLI (Node.js 22.20 or newer). It writes to project scope by default; add `-g` only for a user-wide install.

```bash
npx skills add withkeshav/humanise
```

**Local coding tools on Windows, macOS, or Linux:** the dependency-free one-line installers work without Node, Python, or git:

```bash
# macOS, Linux, WSL, or Git Bash
curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
```

```powershell
# Windows PowerShell
irm https://raw.githubusercontent.com/withkeshav/humanise/main/install.ps1 | iex
```

**OpenCode:** install the skill, then print the local MCP config with the resolved interpreter path so the client starts the server cleanly:

```bash
python scripts/install.py --print-mcp-config opencode
```

Add [`platforms/opencode/plugin/`](platforms/opencode/plugin/) as a local plugin for post-edit prose linting. It discovers `python` or `python3` at runtime and fails softly, so a lint error never crashes a session.

**Claude Code:** install the plugin from the repository marketplace:

```text
/plugin marketplace add withkeshav/humanise
/plugin install humanise --marketplace withkeshav/humanise
```

The plugin brings the skill, eleven subagents, the local MCP server, and the post-edit lint hook. Use `/humanise:humanise` in plugin sessions.

**Unified CLI and Word `.docx`:** Python 3.9 or newer runs every deterministic tool through one entry point:

```bash
python skills/humanise/scripts/humanise.py doctor
python skills/humanise/scripts/humanise.py lint draft.md
python skills/humanise/scripts/humanise.py diff --before before.md --after after.md --level 2
python skills/humanise/scripts/humanise.py audit --draft draft.md --source source.md
python skills/humanise/scripts/humanise.py disclose --origin ai-draft --changes "edited section 3"
python skills/humanise/scripts/humanise.py redline --original in.docx --revised revised.md --out redlined.docx
python skills/humanise/scripts/humanise.py mcp
```

`redline` writes word-level Track Changes and margin comments for Humanise placeholders into `.docx`; `mcp` launches the local stdio server. Every standalone script keeps its original flags.

**SARIF in CI:** emit SARIF 2.1.0 for code scanning, pull request annotations, or a release gate:

```bash
python skills/humanise/scripts/humanise.py lint draft.md --format sarif
python skills/humanise/scripts/humanise.py diff --before before.md --after after.md --level 2 --format sarif
python skills/humanise/scripts/humanise.py audit --draft draft.md --format sarif
python -B scripts/sarif_smoke.py
```

### Install it yourself

**Apps and web**

| App or surface | How to install |
|---|---|
| Claude Desktop, claude.ai, Cowork, Claude Duet | **Plugins > Add > Add marketplace** with `withkeshav/humanise`, install **Humanise**, then turn on **Sync automatically** or use **Check for updates**. Manual upload: [platforms/claude-desktop/humanise-plugin.zip](platforms/claude-desktop/humanise-plugin.zip) or [dist/humanise-plugin.zip](dist/humanise-plugin.zip). |
| Gemini web app | Upload [platforms/gemini-web-app/SKILL.md](platforms/gemini-web-app/SKILL.md) under **Customise > Skills > Create > Upload**, or upload [dist/core/SKILL.md](dist/core/SKILL.md) for the smaller core edition. |
| Grok web app | Upload [platforms/grok-web-app/SKILL.md](platforms/grok-web-app/SKILL.md) or [dist/core/SKILL.md](dist/core/SKILL.md) under **Skills**. |
| Focused domain packs | Upload or paste [dist/packs/academic-research.md](dist/packs/academic-research.md), [dist/packs/legal-finance.md](dist/packs/legal-finance.md), or [dist/packs/comms-content.md](dist/packs/comms-content.md). |
| ChatGPT on the web where Skills is enabled | Upload [dist/humanise.zip](dist/humanise.zip) or the Gemini single file above under **Plugins > Skills > Add > Upload from your computer**. |
| Portable Agent Plugins 1.1.0 clients | Load the repository root as a plugin (`plugin.json` and `skills/humanise/`), or distribute [dist/humanise-plugin.zip](dist/humanise-plugin.zip). |
| Any chat without skill support | Paste [dist/humanise-prompt.md](dist/humanise-prompt.md) into custom instructions, or attach [dist/core/SKILL.md](dist/core/SKILL.md). |

**Other agent CLIs**

```bash
gh skill install withkeshav/humanise humanise --agent codex --scope user
python scripts/install.py --project --copy
```

Every app and exact folder is in [platforms/README.md](platforms/README.md). See [INSTALL.md](INSTALL.md) for every flag, backup, uninstall step, and verification limit.

> [!NOTE]
> **Updating replaces installed copies.** Add `--backup` or `-Backup` before customising, or keep custom changes in a fork.

**AI agents:** follow [AGENT-INSTALL.md](AGENT-INSTALL.md). Confirm the install scope with the user before writing outside the current project: `--project` stays inside the repository; user-wide installs, the one-line scripts, and `--target DIR` need explicit consent, and you should name the target folders first. Do not ask the user for secrets. Then read the installed `SKILL.md` before doing the task. The Python installer links other local roots to `.agents/skills/humanise` where supported and falls back to copies; add `--copy` for real copies in every target.

---

## Comparison: generic prompt vs prompt-only rewriting skill vs Humanise

| Capability | Generic LLM Prompt | Prompt-Only Rewriting Skill | Humanise |
|---|---|---|---|
| Deterministic prose linting | No, model judgement only | No, model judgement only | Yes: `lint.py` with text, JSON, and SARIF 2.1.0 output |
| Level 0 to 3 meaning lock | No deterministic check | Prompt instructions only | Yes: `meaning_diff.py` with domain rules for academic, legal, finance, and technical text |
| Patchwriting and citation audit | No | Prompt instructions only | Yes: `integrity_check.py` with APA and IEEE checks, placeholders, Category G patchwriting, offline shingling/winnowing overlap checks, an 8 to 12 word open-web query pack, and web-finding ingestion into Categories F/G/H |
| Unicode and formatting hygiene | No | No | Yes: `hygiene.py` reports and safely cleans invisible copy-paste artifacts, bidi controls, tag characters, stray variation selectors, and mixed-script homoglyphs while protecting Indic and Arabic joiners, emoji, code, URLs, and quotations |
| Read-only metadata and provenance inspector | No | No | Yes: `metadata_check.py` reports `.docx` properties, comments, revisions, RSIDs, Markdown frontmatter, and export-loss risks without writing or stripping metadata |
| Word `.docx` Track Changes | No | No | Yes: `docx_redline.py` with word-level revisions, margin comments, and complex-paragraph preservation |
| Structured AI-use disclosure records | No | No | Yes: Elsevier-style, COPE-style, ICMJE-style, Wiley-style, IEEE-style, EU AI Act Article 50(4) editorial-review and provenance record (self-attested, not a compliance certificate), and generic |
| Declarative plugin ecosystem | No | No | Yes: `plugin_host.py` discovers validated data packs for glossaries, protected terms, house style, lint rules, and specialist overlays; external code composes public modules and MCP tools through the stable API |
| Cross-agent portability | Copy and paste | Copy and paste | Yes: Agent Plugins 1.1.0, Claude Code, Cursor, OpenCode, Hermes compatibility package, and one CLI |

---

## See it work

These examples are fictional and illustrative, not measured results. More worked examples, including an academic paragraph with citations and a legal meaning-lock run, are in [examples/README.md](examples/README.md).

| Context and supplied notes | Before (AI draft) | After Humanise |
|---|---|---|
| A general business post. Notes: 12 shops in Pune; a route change cut delivery costs by 18% in March. | In today's fast-paced world, our innovative team leverages cutting-edge solutions to unlock transformative growth for businesses of all sizes. | We changed delivery routes for 12 shops in Pune. Delivery costs fell by 18% in March. |
| A customer email. Notes: Refund processed; money back in 5 working days. | Thanks so much for your patience! We are thrilled to announce that your refund has been processed and you should receive it soon. | Your refund has been processed. You should receive it within 5 working days. |
| A community library update. Notes: 14 volunteers; 26 books repaired; next session Saturday 4 May; need bookbinding tape. | In today's fast-paced world, our vibrant community library has once again demonstrated the transformative power of collective action. Thanks to the dedication of 14 incredible volunteers, an impressive 26 books were lovingly restored, proving that small acts of care can create a lasting impact. Join us next Saturday, 4 May, and be part of something truly special! | Fourteen volunteers repaired 26 books at the community library. The next repair session is Saturday, 4 May. We need bookbinding tape. |

---

## Measured deterministic benchmark: prose linter, meaning lock, and citation audit

The baseline report is [benchmark/results/deterministic-baseline.md](benchmark/results/deterministic-baseline.md). Reproduce it locally with one command:

```bash
python -B benchmark/scripts/run_deterministic_eval.py
```

The evaluation covers 12 public dev passages (1,278 words), plus 3 pilot passages paired as source, generic edit, and Humanise edit (333, 316, and 345 words). That gives 21 text evaluations and 2,272 words across all evaluated texts.

| Metric | Dev source (12 passages, 1,278 words) | Pilot source (3 passages, 333 words) | Pilot generic edit (3 passages, 316 words) | Pilot Humanise edit (3 passages, 345 words) |
|---|---:|---:|---:|---:|
| Pattern hit rate per 1,000 words | 3.13 | 0.00 | 0.00 | 2.90 |
| Em-dash count | 0 | 0 | 0 | 0 |
| Stock-word density per 1,000 words | 0.00 | 0.00 | 0.00 | 0.00 |
| Mean sentence-length standard deviation | 6.30 | 7.23 | 6.93 | 6.50 |
| Integrity findings | 21 | 8 | 7 | 6 |
| Placeholders | 0 | 0 | 0 | 1 |

Meaning-lock comparison from `meaning_diff.py` at each passage's actual triage stakes level and domain: `acad-lit-01` at Level 2 / `academic`, `legal-01` at Level 3 / `legal`, and `social-01` at Level 0 / `general`:

| Meaning-lock measure | Pilot generic edit | Pilot Humanise edit |
|---|---:|---:|
| Meaning-lock violations | 18 | 21 |
| Passages with zero violations | 1 of 3 (33.30%) | 1 of 3 (33.30%) |
| Locked tokens still present | 26 of 35 (74.30%) | 24 of 35 (68.60%) |
| Context changes | 1 | 0 |

Per passage: `acad-lit-01` had 8 generic vs 11 Humanise violations, `legal-01` had 10 vs 10, and `social-01` had 0 vs 0. The December 2026 pilot edits were generated before deterministic `meaning_diff.py` verification existed, and they still show real drift on `acad-lit-01` and `legal-01`; running `humanise.py diff` after an edit catches that drift. These are automated deterministic counts on the public dev set and three-item pilot. They are separate from blinded human rater scores, are not a quality proof, and are not a detection or authorship benchmark. The pilot is small, and the baseline reports those numbers without winnowing. Human evaluation materials and limits are in [benchmark/README.md](benchmark/README.md).

Saved three-arm evaluation on all 12 public dev passages (model label `AI writing assistant`, run directory `benchmark/results/runs/2026-12-22-eval-f9db853`, model outputs generated at commit `f9db853`), scored with the local deterministic tools only:

| Metric | Generic edit | Core skill | Humanise verified |
|---|---:|---:|---:|
| Pattern hits per 1,000 words | 2.38 | 1.64 | 1.64 |
| Patchwriting findings | 6 | 6 | 1 |
| Source-backed corrections applied | 0 | 35 | 35 |
| Unintended drift | 0 | 1 | 1 |
| Adversarial guardrails | 8 / 8 | 8 / 8 | 8 / 8 |

Adversarial guardrails in that saved run: **8 / 8 (100%)** against the eight cases available at the time; the current public guardrail set has ten cases, adding invisible-control hygiene and declarative plugin style checks. The full report is at [benchmark/results/runs/2026-12-22-eval-f9db853/report.md](benchmark/results/runs/2026-12-22-eval-f9db853/report.md). This is an automated deterministic evaluation on the public dev set, separate from blinded human rater scores, not a quality proof, and not an automated detection or authorship benchmark.

---

## Platform compatibility and Track Changes

| Platform | Skill and plugin support | MCP, hooks, and deterministic tools | Notes |
|---|---|---|---|
| OpenCode | Skill via one-line installer or `npx`; V2 plugin in `platforms/opencode/plugin/` | `--print-mcp-config opencode`, local MCP server, post-edit lint plugin | Plugin discovers `python` or `python3` and fails softly |
| Claude Code | Repository marketplace plugin; `/humanise:humanise`; eleven subagents | `.mcp.json`, `hooks/hooks.json`, plugin MCP and PostToolUse hook | Manual skill copy also works |
| Antigravity | Portable Agent Plugins 1.1.0 root package; `.agents/skills` or `~/.gemini/config/skills` | Root `mcp.json` and `hooks.json`; `agy plugin validate` and `agy plugin install` | Core edition fits the 24 KB preload cap at 21,229 bytes |
| Codex | `.agents/skills` copy or installer; Codex TOML agents in `~/.codex/agents/` or `.codex/agents/` | Root `mcp.json`; `$humanise` or `/skills`; local config printing via installer | Installer finds Codex and copies only `humanise_*.toml` |
| Cursor / Grok Build | `.cursor/skills` copy or installer; `.cursor-plugin/plugin.json` adapter | `.cursor-plugin/mcp.json` with `${CURSOR_PLUGIN_ROOT}` | Keeps root `mcp.json` strictly Agent Plugins 1.1.0 |
| Hermes | `~/.hermes/skills` copy or installer | Generated `platforms/hermes/plugin/` Agent Plugins 1.0.0 package with stdio MCP | No portable hooks in Hermes 1.0.0; `hermes plugins validate` passes |
| Gemini & Grok Web | Core `dist/core/SKILL.md` at 21,229 bytes (21 KB) or full `platforms/gemini-web-app/SKILL.md` at 117,839 bytes (about 118 KB decimal, 115 KiB) | 3 domain packs: academic-research (30,586 bytes), legal-finance (23,035 bytes), comms-content (41,016 bytes) | Upload or paste; core is the fast low-token option |
| CLI and Word `.docx` | Unified `humanise.py` plus every standalone script | `lint`, `diff`, `audit`, `disclose`, `redline`, `hygiene`, `metadata`, `similarity`, `plugin`, `mcp`, and `doctor` | Python 3.9 or newer, standard library only; Track Changes and margin comments in `.docx` |
| GitHub Actions SARIF | CLI in CI on Ubuntu or Windows | SARIF 2.1.0 from `lint`, `diff`, and `audit`; `scripts/sarif_smoke.py` | Python 3.9, 3.10, and 3.12 CI coverage |

---

## Use it

Ask in plain words, for example "humanise this", "humanise quick", "humanise audit this section", "humanise review this clause", or "build my voice profile from this sample". On platforms with commands, `/humanise full` is the default; also available are `quick`, `audit`, `review`, `voice`, `init`, and `checklist`. On Codex use `$humanise`. On web apps write "Use the Humanise skill to ...".

- **Bring:** notes, an outline, your own draft, or an AI draft. AI drafts are normal input.
- **Get:** prose in your rhythm and vocabulary, a source-integrity audit, review flags, and an AI-use log for disclosure.
- **Refuses:** invented facts or citations, hiding AI involvement, and using the skill to misrepresent authorship. It keeps AI-use records and provenance honest.

A full run ends with an AI-use log covering date, tool and model if known, draft origin, sources used, what changed, the extent of human revision, and a disclosure sentence you can adapt. It records provenance; it does not certify who wrote the text.

**Voice setup is optional.** Try Humanise first with no setup. To teach it your voice, run `/humanise init` with two or three paragraphs you wrote, or fill [skills/humanise/assets/voice-profile-template.md](skills/humanise/assets/voice-profile-template.md) and save it as `VOICE.md` in a project root. On the web, `/humanise voice` returns the profile to paste.

**Voice consent:** build `VOICE.md` from your own writing. Get permission before profiling someone else, and never imitate a living writer to deceive. Keep `VOICE.md` out of version control unless you mean to share it.

**Language scope:** the instructions and linter are written for English, with guidance for British, American, Indian, and other English variants. The model can apply the same principles to another language, but the examples, stock-word lists, and linter checks are English-only.

**Meaning lock and specialists:** Humanise triages genre, audience, destination, sources, and stakes before editing. Contracts, legal terms, policies, regulatory text, finance reports, medical or safety instructions, and similar text get minimal, meaning-preserving edits only; ambiguity is flagged instead of guessed. The eleven specialists and the fallback routing map are in [skills/humanise/references/specialists/](skills/humanise/references/specialists/) and [skills/humanise/references/triage.md](skills/humanise/references/triage.md). Output is not legal, financial, tax, or accounting advice.

**Optional linter and unified CLI:** [skills/humanise/scripts/humanise.py](skills/humanise/scripts/humanise.py) wraps [lint.py](skills/humanise/scripts/lint.py) and the other deterministic tools. Python 3.9 or newer is required, with no third-party packages. `lint.py` counts em dashes, stock words, connectors, rhythm runs, placeholders, and changed locked tokens. Treat it as a review aid.

```bash
python skills/humanise/scripts/humanise.py doctor
python skills/humanise/scripts/humanise.py lint draft.md
python skills/humanise/scripts/humanise.py lint page.md --profile copywriting
python skills/humanise/scripts/humanise.py lint page.md --plugin-profile copywriting-website-audit:landing-hero
python skills/humanise/scripts/humanise.py hygiene draft.md --report-only
python skills/humanise/scripts/humanise.py metadata paper.docx --json
python skills/humanise/scripts/humanise.py similarity query-pack --draft draft.md
python skills/humanise/scripts/humanise.py lint AFTER.md --before BEFORE.md
python skills/humanise/scripts/humanise.py lint draft.md --format sarif
```

The same command also exposes `diff`, `audit`, `disclose`, `redline`, `plugin`, and `mcp`; every standalone script keeps its original flags. `doctor --json` reports Python, script, MCP server, installed-copy, workspace, and declarative plugin checks with one-line fixes, and flags Windows Store `python3` aliases that are not runnable.

**Plugins:** Public Humanise loads declarative data packs for glossaries, protected terms, house style rules, custom lint patterns, named page modes, and specialist overlays. Use `humanise.py plugin init`, `plugin verify`, `plugin list`, `plugin profile`, and `plugin doctor`, or set `HUMANISE_PLUGIN_DIR`. `--no-plugins` disables all packs for deterministic runs. Named packs can define page modes such as `landing-hero`, `about-page`, or `founder-post` and run through `humanise.py lint draft.md --plugin-profile pack-id:mode` without touching core code. External Python and MCP extensions use inverted control through [PLUGINS.md](PLUGINS.md) rather than executing code inside the public skill. Included examples are [examples/plugins/editorial-house-style](examples/plugins/editorial-house-style/) and [examples/plugins/copywriting-website-audit](examples/plugins/copywriting-website-audit/).

**Copywriting and website checks:** The `copywriting` and `website` lint profiles check wordy wrappers, abstract nominalisations, hype terms, vague benefit claims, rhetorical headings, triad slogans, and long-sentence friction. The copywriting and blog-website playbooks include a website and landing page audit checklist. When no `VOICE.md` or sample exists for a landing page, website page, blog post, or social post, triage applies the plain-word, direct, zero-slop copywriting baseline. Research posts use the hybrid route (`blog-website` plus `source-integrity` plus clarity fallback under a Level 2 statistics and citation lock).

**Open-web similarity pre-check:** `similarity.py` performs offline shingling and winnowing against supplied sources and generates a prioritized query pack of 8 to 12 word phrases. A host agent with web search can check those phrases in quotes, record URLs and access dates, and feed findings back through `similarity.py ingest` or `integrity_check.py --web-findings`. No script makes network requests.

**Compliance and intended use:** see the section below for the scope of formatting hygiene, metadata inspection, AI-use records, and EU AI Act Article 50(4) editorial-review support.

---

## Proof, privacy, and limits

> [!NOTE]
> **Status: protocol-ready, not yet human-rated.** There is no human-rated quality result yet, and no pilot or development-set number is presented as proof. The evaluation method, dataset design, blind rating protocol, human study plan, analysis script, and results template are in [benchmark/README.md](benchmark/README.md).

- **Confidentiality and privacy:** Humanise has no telemetry, accounts, or analytics, and its Python scripts make no network calls. Local tools still send context to their model provider; web apps receive your draft. Do not paste confidential material into a web tool unless your terms and institutional policy allow it. `VOICE.md` is private style data and is gitignored here.
- **Limits:** Humanise checks claims, quotes, and citations against the sources you provide and marks what it cannot verify. It cannot confirm a source it never saw, is not a plagiarism checker, and does not replace your institution's or publisher's processes. The linter is heuristic. You remain responsible for every claim, citation, and quotation.
- **Authorship and disclosure:** AI help and human revision are different things. A prompt plus a light edit is not human-authored drafting. Follow the rule of your journal, university, funder, or client and keep the AI-use log honest. A substantive AI edit after editorial sign-off may affect whether an Article 50(4) human-review exception applies; record the final file after all edits.

---

## Compliance and intended use

Humanise supports clear writing in the writer's writing voice, source-integrity checks, and honest AI-use records. `hygiene.py` cleans formatting artifacts and hidden control characters; it is not a statistical watermark remover, a tool for bypassing provenance checks, or a provenance stripper. `metadata_check.py` is strictly read-only, and public tools never remove C2PA content credentials or provenance metadata. Public scripts make no network requests.

For EU AI Act Article 50(4), second subparagraph, Humanise can support a human editorial review workflow and record the writer's own review and editorial-responsibility confirmations, sources checked, and changes. It does not decide whether Article 50 applies, verify that substantive review occurred, provide the provider marking required by Article 50(2), create the clear public label required by Article 50(4) and 50(5) when the human-review exception does not apply, or certify compliance. Records are self-attested and are not legal advice. Writers, publishers, and deployers remain responsible for disclosure and for following applicable journal, university, funder, client, and legal rules.

---

## Project docs

- [AGENT-INSTALL.md](AGENT-INSTALL.md): step-by-step install decision guide for AI agents.
- [INSTALL.md](INSTALL.md): 30-second setup table, full install matrix, trust, checksums, backups, uninstall, platform claims register.
- [platforms/README.md](platforms/README.md): app picker, compatibility matrix, and exact platform folders.
- [examples/README.md](examples/README.md): fictional worked examples with inputs, outputs, audits, and logs.
- [benchmark/README.md](benchmark/README.md): evaluation method, human study plan, rater pack, and results template.
- [benchmark/results/deterministic-baseline.md](benchmark/results/deterministic-baseline.md): reproducible automated deterministic baseline.
- [skills/humanise/SKILL.md](skills/humanise/SKILL.md): the skill itself.
- [PLUGINS.md](PLUGINS.md): declarative plugin authoring, schema, CLI, security model, and Tier 2 Python/MCP composition.
- [docs/PLUGIN-AUTHORING.md](docs/PLUGIN-AUTHORING.md): four-step AI-agent authoring loop and ready-to-use prompts.
- [docs/MARKETPLACE-SPEC.md](docs/MARKETPLACE-SPEC.md): static community registry format and trust rules.
- [docs/FEATURE-ROUTING.md](docs/FEATURE-ROUTING.md): decide whether a new feature belongs in public core, a declarative pack, or an extension plugin, with an agent-ready workflow prompt.
- [examples/plugins/editorial-house-style](examples/plugins/editorial-house-style/): fictional declarative example pack.
- [skills/humanise/references/hygiene.md](skills/humanise/references/hygiene.md), [metadata-and-export.md](skills/humanise/references/metadata-and-export.md), and [similarity-precheck.md](skills/humanise/references/similarity-precheck.md): new deterministic tool guides.
- [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md), [SECURITY.md](SECURITY.md), [CITATION.cff](CITATION.cff).
- [Wiki](https://github.com/withkeshav/humanise/wiki): installation, commands, web apps, maintenance, and FAQ.

All before and after examples here are original fiction. Platform claims were checked on 21 and 22 December 2026 and are recorded in the platform claims register in [INSTALL.md](INSTALL.md); benchmark evidence sources are in [benchmark/evidence-base.md](benchmark/evidence-base.md).

These docs follow Humanise's own rules: plain prose, no em dashes, no stock AI phrasing, claims checked against sources, and an honest AI-use record. They were drafted and edited with AI help and reviewed by the author. That is not proof of authorship or writing quality.
