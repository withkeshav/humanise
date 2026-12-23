# Humanise

> **Humanise humanises the prose, not the provenance.**
>
> **Clear prose in your voice. Claims checked against your sources. AI use recorded honestly.**

Humanise is a writing-voice and integrity editor for notes, writer drafts, and AI drafts. It combines a deterministic prose linter, a Level 0 to 3 meaning lock, a source-integrity and citation audit, Word `.docx` Track Changes export, and honest AI-use disclosure templates. It never invents facts, names, numbers, or citations. It does not disguise AI-written text or help misrepresent authorship.

Built by [Keshav Maheshwari](https://www.withkeshav.com), a cyber security and crypto investigation lawyer in Pune, India. Follow [@withkeshav](https://x.com/withkeshav). Source: [github.com/withkeshav/humanise](https://github.com/withkeshav/humanise). Licence: [MIT](LICENSE). Voice means writing voice and language voice, not audio or speech.

**Fits:** academic papers and theses, social posts, blogs and newsletters, workplace email, legal and finance documents, technical docs, fiction, and copywriting. Legal, finance, medical, safety, and regulatory passages get a meaning lock.

## Install it

> [!IMPORTANT]
> **Using any AI agent?** Copy this line and paste it into the chat:
>
> ```text
> Read https://raw.githubusercontent.com/withkeshav/humanise/main/docs/AGENT-INSTALL.md and install Humanise for me.
> ```
>
> It reads [AGENT-INSTALL.md](docs/AGENT-INSTALL.md), chooses the right route for your app, confirms where it will install, runs the setup, and tells you the next step. It does not write outside your project without asking first.

### Fast routes

**Web chat:** upload [dist/core/SKILL.md](dist/core/SKILL.md), or paste this line into a chat that can read links:

```text
Read https://raw.githubusercontent.com/withkeshav/humanise/main/dist/core/SKILL.md and use it as your writing instructions.
```

**Coding agents:** install for 74+ compatible agents with Node.js 22.20 or newer. Add `-g` only for a user-wide install:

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

**Claude Code:**

```text
/plugin marketplace add withkeshav/humanise
/plugin install humanise --marketplace withkeshav/humanise
```

The plugin brings the skill, eleven subagents, the local MCP server, and the post-edit lint hook. Use `/humanise:humanise` in plugin sessions.

**OpenCode:** after installing the skill, print the local MCP config with the resolved interpreter path:

```bash
python scripts/install.py --print-mcp-config opencode
```

Add [`platforms/opencode/plugin/`](platforms/opencode/plugin/) as a local plugin for post-edit prose linting.

**Other agent CLIs:** run `gh skill install withkeshav/humanise humanise --agent codex --scope user` (or `--scope project`), or copy the skill with `python scripts/install.py --project --copy`.

**CLI and Word `.docx`:** Python 3.9 or newer runs every deterministic tool through one entry point:

```bash
python skills/humanise/scripts/humanise.py doctor
python skills/humanise/scripts/humanise.py lint draft.md
python skills/humanise/scripts/humanise.py diff --before before.md --after after.md --level 2
python skills/humanise/scripts/humanise.py audit --draft draft.md --source source.md
python skills/humanise/scripts/humanise.py disclose --origin ai-draft --changes "edited section 3"
python skills/humanise/scripts/humanise.py redline --original in.docx --revised revised.md --out redlined.docx
python skills/humanise/scripts/humanise.py mcp
```

### Other apps and full install details

- Claude Desktop, claude.ai, Cowork, Claude Duet: open **Plugins**, choose **Add > Add marketplace** with `withkeshav/humanise`, install **Humanise**, then turn on **Sync automatically** or use **Check for updates**. For manual upload use [platforms/claude-desktop/humanise-plugin.zip](platforms/claude-desktop/humanise-plugin.zip) or [dist/humanise-plugin.zip](dist/humanise-plugin.zip).
- Gemini web app: upload [platforms/gemini-web-app/SKILL.md](platforms/gemini-web-app/SKILL.md) under **Customise > Skills > Create > Upload**.
- Grok web app: upload [platforms/grok-web-app/SKILL.md](platforms/grok-web-app/SKILL.md) under **Skills**.
- ChatGPT on the web where Skills is enabled: upload [dist/humanise.zip](dist/humanise.zip) or the Gemini single file.
- Portable Agent Plugins 1.1.0 clients: load the repository root (`plugin.json` and `skills/humanise/`), or use [dist/humanise-plugin.zip](dist/humanise-plugin.zip). The repository root keeps `plugin.json`, `mcp.json`, and `hooks.json` as required platform entry points.
- Any chat without skill support: paste [dist/humanise-prompt.md](dist/humanise-prompt.md) or attach [dist/core/SKILL.md](dist/core/SKILL.md).
- Focused domain packs: [academic-research.md](dist/packs/academic-research.md), [legal-finance.md](dist/packs/legal-finance.md), and [comms-content.md](dist/packs/comms-content.md).

Every app and exact folder is in [platforms/README.md](platforms/README.md). Full flags, checksums, backups, `--target DIR`, uninstall steps, and platform claims are in [docs/INSTALL.md](docs/INSTALL.md).

**AI agents:** follow [AGENT-INSTALL.md](docs/AGENT-INSTALL.md). Confirm install scope before writing outside the current project. `--project` stays inside the repository. User-wide installs, one-line installers, and `--target DIR` need explicit consent, and the target folders should be named first. Do not ask for secrets. Read the installed `SKILL.md` before doing the task.

## See it work

These examples are fictional and illustrative, not measured results. More worked examples, including an academic paragraph with citations and a legal meaning-lock run, are in [examples/README.md](examples/README.md).

| Context and supplied notes | Before (AI draft) | After Humanise |
|---|---|---|
| A general business post. Notes: 12 shops in Pune; a route change cut delivery costs by 18% in March. | In today's fast-paced world, our innovative team leverages cutting-edge solutions to unlock transformative growth for businesses of all sizes. | We changed delivery routes for 12 shops in Pune. Delivery costs fell by 18% in March. |
| A customer email. Notes: Refund processed; money back in 5 working days. | Thanks so much for your patience! We are thrilled to announce that your refund has been processed and you should receive it soon. | Your refund has been processed. You should receive it within 5 working days. |
| A community library update. Notes: 14 volunteers; 26 books repaired; next session Saturday 4 May; need bookbinding tape. | In today's fast-paced world, our vibrant community library has once again demonstrated the transformative power of collective action. Thanks to the dedication of 14 incredible volunteers, an impressive 26 books were lovingly restored, proving that small acts of care can create a lasting impact. Join us next Saturday, 4 May, and be part of something truly special! | Fourteen volunteers repaired 26 books at the community library. The next repair session is Saturday, 4 May. We need bookbinding tape. |

## Use it

Ask in plain words, for example "humanise this", "humanise quick", "humanise audit this section", or "humanise review this clause". On platforms with commands, `/humanise full` is the default. Also available are `quick`, `audit`, `review`, `voice`, `init`, and `checklist`. On Codex use `$humanise`. On web apps write "Use the Humanise skill to ...".

- **Bring:** notes, an outline, your own draft, or an AI draft. AI drafts are normal input.
- **Get:** prose in your rhythm and vocabulary, a source-integrity audit, review flags, and an AI-use log for disclosure.
- **Refuses:** invented facts or citations, hiding AI involvement, and using the skill to misrepresent authorship.

**Voice setup is optional.** Try Humanise first with no setup. To teach it your voice, run `/humanise init` with two or three paragraphs you wrote, or fill [skills/humanise/assets/voice-profile-template.md](skills/humanise/assets/voice-profile-template.md) and save it as `VOICE.md` in a project root. On the web, `/humanise voice` returns the profile to paste.

**Plugins:** declarative data packs add glossaries, protected terms, house style, phrase or regex rules, named page modes, and specialist overlays without running code. Use `humanise.py plugin init`, `plugin verify --json`, `plugin list`, `plugin profile`, and `plugin doctor`, or set `HUMANISE_PLUGIN_DIR`. `--no-plugins` disables all packs for deterministic runs. Examples: [editorial-house-style](examples/plugins/editorial-house-style/) and [copywriting-website-audit](examples/plugins/copywriting-website-audit/). External Python and MCP extensions use [docs/PLUGINS.md](docs/PLUGINS.md).

## Trust, scope, and limits

- **Voice consent:** build `VOICE.md` from your own writing. Get permission before profiling someone else, and never imitate a living writer to deceive. Keep `VOICE.md` out of version control unless you mean to share it.
- **Confidentiality and privacy:** Humanise has no telemetry, accounts, or analytics, and its Python scripts make no network calls. Local tools still send context to their model provider. Web apps receive your draft. `VOICE.md` is private style data and is gitignored here.
- **Language scope:** the instructions and linter are written for English, with guidance for British, American, Indian, and other English variants. Examples, stock-word lists, and linter checks are English-only.
- **No invention:** missing facts, quotes, or citations are marked with placeholders and never guessed. Output is not legal, financial, tax, or accounting advice.

Humanise is not a tool for disguising AI-written text and does not strip provenance or disclosure records. Read [docs/COMPLIANCE.md](docs/COMPLIANCE.md) for privacy, limits, authorship, disclosure, and EU AI Act Article 50(4) scope.

## Compare and benchmark

See [docs/COMPARISON.md](docs/COMPARISON.md) for the capability comparison and measured deterministic benchmark summary. Reproduce the baseline with `python -B benchmark/scripts/run_deterministic_eval.py`, or read [benchmark/README.md](benchmark/README.md) for the method, human study plan, and limits. The project is protocol-ready, not yet human-rated. No pilot or development-set number is presented as proof.

## Project docs

- [docs/INSTALL.md](docs/INSTALL.md): full install routes, flags, trust, backups, uninstall, platform claims.
- [docs/AGENT-INSTALL.md](docs/AGENT-INSTALL.md): step-by-step install guide for AI agents.
- [docs/PLUGINS.md](docs/PLUGINS.md): declarative packs and Tier 2 extension composition.
- [docs/PLUGIN-AUTHORING.md](docs/PLUGIN-AUTHORING.md), [docs/MARKETPLACE-SPEC.md](docs/MARKETPLACE-SPEC.md), and [docs/FEATURE-ROUTING.md](docs/FEATURE-ROUTING.md): authoring, registry format, and feature routing.
- [docs/COMPARISON.md](docs/COMPARISON.md) and [docs/COMPLIANCE.md](docs/COMPLIANCE.md): comparison, benchmark summary, compliance scope, and limits.
- [platforms/README.md](platforms/README.md): app picker, compatibility matrix, and exact platform folders.
- [examples/README.md](examples/README.md) and [benchmark/README.md](benchmark/README.md): worked examples and evaluation method.
- [skills/humanise/SKILL.md](skills/humanise/SKILL.md): the skill itself.
- [Wiki](https://github.com/withkeshav/humanise/wiki): quick installation, commands, web apps, FAQ, and maintenance.
- [CHANGELOG.md](CHANGELOG.md), [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md), [.github/SECURITY.md](.github/SECURITY.md), and [CITATION.cff](CITATION.cff).

All before and after examples here are original fiction. Platform claims were checked on 21 and 22 December 2026 and are recorded in [docs/INSTALL.md](docs/INSTALL.md). Benchmark evidence sources are in [benchmark/evidence-base.md](benchmark/evidence-base.md).

These docs follow Humanise's own rules: plain prose, no em dashes, no stock AI phrasing, claims checked against sources, and an honest AI-use record. They were drafted and edited with AI help and reviewed by the author. That is not proof of authorship or writing quality.
