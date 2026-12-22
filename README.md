# Humanise

> **Humanise humanises the prose, not the provenance.**
>
> **Clear prose in your voice. Claims checked against your sources. AI use recorded honestly.**

Humanise edits notes, drafts, or AI drafts into clear prose in your writing voice, checks claims, quotes, and citations against the sources you supply, and records how AI helped. It never invents facts, names, numbers, or citations.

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

### Install it yourself

**Local coding tools on Windows, macOS, or Linux** (Codex, OpenCode, Cursor, Hermes, Antigravity, Grok CLI, and others)

```bash
# macOS, Linux, WSL, or Git Bash
curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
```

```powershell
# Windows PowerShell
irm https://raw.githubusercontent.com/withkeshav/humanise/main/install.ps1 | iex
```

**Claude Code**

```bash
/plugin marketplace add withkeshav/humanise
/plugin install humanise --marketplace withkeshav/humanise
```

**Apps and web**

| App or surface | How to install |
|---|---|
| Claude Desktop, claude.ai, Cowork, Claude Duet | **Plugins > Add > Add marketplace** with `withkeshav/humanise`, install **Humanise**, then turn on **Sync automatically** or use **Check for updates**. Manual upload: [platforms/claude-desktop/humanise-plugin.zip](platforms/claude-desktop/humanise-plugin.zip) or [dist/humanise-plugin.zip](dist/humanise-plugin.zip). |
| Gemini web app | Upload [platforms/gemini-web-app/SKILL.md](platforms/gemini-web-app/SKILL.md) under **Customise > Skills > Create > Upload**, or upload the smaller [dist/core/SKILL.md](dist/core/SKILL.md) for a faster single file. |
| Grok web app | Upload [platforms/grok-web-app/SKILL.md](platforms/grok-web-app/SKILL.md) or [dist/core/SKILL.md](dist/core/SKILL.md) under **Skills**. |
| Focused domain packs | Upload or paste [dist/packs/academic-research.md](dist/packs/academic-research.md), [dist/packs/legal-finance.md](dist/packs/legal-finance.md), or [dist/packs/comms-content.md](dist/packs/comms-content.md) for a smaller specialist pack. |
| ChatGPT on the web where Skills is enabled | Upload [dist/humanise.zip](dist/humanise.zip) or the Gemini single file above under **Plugins > Skills > Add > Upload from your computer**. |
| Portable Agent Plugins 1.1.0 clients | Load the repository root as a plugin (`plugin.json` and `skills/humanise/`), or distribute [dist/humanise-plugin.zip](dist/humanise-plugin.zip). |
| Any chat without skill support | Paste [dist/humanise-prompt.md](dist/humanise-prompt.md) into custom instructions, or attach it and ask the model to follow it. |

**Other agent CLIs**

```bash
npx skills add withkeshav/humanise
gh skill install withkeshav/humanise humanise --agent codex --scope user
```

Every app and exact folder is in [platforms/README.md](platforms/README.md). Full flags, backups, uninstall, and verification limits are in [INSTALL.md](INSTALL.md).

> [!NOTE]
> **Updating replaces installed copies.** Add `--backup` or `-Backup` before customising, or keep custom changes in a fork.

**For AI agents installing from this repo:** follow [AGENT-INSTALL.md](AGENT-INSTALL.md). Confirm the install scope with the user before writing outside the current project: `--project` stays inside the repository; user-wide installs, the one-line scripts, and `--target DIR` need explicit consent, and you should name the target folders first. Do not ask the user for secrets. Then read the installed `SKILL.md` before doing the task. The Python installer links other local roots to `.agents/skills/humanise` where supported and falls back to copies; add `--copy` for real copies in every target.

---

## See it work

These examples are fictional and illustrative, not measured results. More worked examples, including an academic paragraph with citations and a legal meaning-lock run, are in [examples/README.md](examples/README.md).

| Context and supplied notes | Before (AI draft) | After Humanise |
|---|---|---|
| A general business post. Notes: 12 shops in Pune; a route change cut delivery costs by 18% in March. | In today's fast-paced world, our innovative team leverages cutting-edge solutions to unlock transformative growth for businesses of all sizes. | We changed delivery routes for 12 shops in Pune. Delivery costs fell by 18% in March. |
| A customer email. Notes: Refund processed; money back in 5 working days. | Thanks so much for your patience! We are thrilled to announce that your refund has been processed and you should receive it soon. | Your refund has been processed. You should receive it within 5 working days. |
| A community library update. Notes: 14 volunteers; 26 books repaired; next session Saturday 4 May; need bookbinding tape. | In today's fast-paced world, our vibrant community library has once again demonstrated the transformative power of collective action. Thanks to the dedication of 14 incredible volunteers, an impressive 26 books were lovingly restored, proving that small acts of care can create a lasting impact. Join us next Saturday, 4 May, and be part of something truly special! | Fourteen volunteers repaired 26 books at the community library. The next repair session is Saturday, 4 May. We need bookbinding tape. |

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

**Optional linter and unified CLI:** [skills/humanise/scripts/humanise.py](skills/humanise/scripts/humanise.py) wraps [lint.py](skills/humanise/scripts/lint.py) and the other deterministic tools. `lint.py` counts em dashes, stock words, connectors, rhythm runs, placeholders, and changed locked tokens. It is a review aid, not a scoring tool and not a meaning proof.

```bash
python skills/humanise/scripts/humanise.py doctor
python skills/humanise/scripts/humanise.py lint draft.md
python skills/humanise/scripts/humanise.py lint AFTER.md --before BEFORE.md
python skills/humanise/scripts/humanise.py lint AFTER.md --locked-diff BEFORE.md
python skills/humanise/scripts/humanise.py lint draft.md --format sarif
```

The same command also exposes `diff`, `audit`, `disclose`, `redline`, and `mcp`; every standalone script keeps its original flags. `doctor --json` reports Python, script, MCP server, installed-copy, and workspace checks with one-line fixes.

---

## Proof, privacy, and limits

> [!NOTE]
> **Status: protocol-ready, not yet human-rated.** There is no human-rated quality result yet, and no pilot or development-set number is presented as proof. The evaluation method, dataset design, blind rating protocol, human study plan, analysis script, and results template are in [benchmark/README.md](benchmark/README.md).

- **Confidentiality and privacy:** Humanise has no telemetry, accounts, or analytics, and its Python scripts make no network calls. Local tools still send context to their model provider; web apps receive your draft. Do not paste confidential material into a web tool unless your terms and institutional policy allow it. `VOICE.md` is private style data and is gitignored here.
- **Limits:** Humanise checks claims, quotes, and citations against the sources you provide and marks what it cannot verify. It cannot confirm a source it never saw, is not a plagiarism checker, and does not replace your institution's or publisher's processes. The linter is heuristic. You remain responsible for every claim, citation, and quotation.
- **Authorship and disclosure:** AI help and human revision are different things. A prompt plus a light edit is not human-authored drafting. Follow the rule of your journal, university, funder, or client and keep the AI-use log honest.

---

## Project docs

- [AGENT-INSTALL.md](AGENT-INSTALL.md): step-by-step install decision guide for AI agents.
- [INSTALL.md](INSTALL.md): full install matrix, trust, checksums, backups, uninstall, platform claims register.
- [platforms/README.md](platforms/README.md): app picker and exact platform folders.
- [examples/README.md](examples/README.md): fictional worked examples with inputs, outputs, audits, and logs.
- [benchmark/README.md](benchmark/README.md): evaluation method, human study plan, rater pack, and results template.
- [skills/humanise/SKILL.md](skills/humanise/SKILL.md): the skill itself.
- [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md), [SECURITY.md](SECURITY.md), [CITATION.cff](CITATION.cff).
- [Wiki](https://github.com/withkeshav/humanise/wiki): installation, commands, web apps, maintenance, and FAQ.

All before and after examples here are original fiction. Platform claims were checked on 21 December 2026 and are recorded in the platform claims register in [INSTALL.md](INSTALL.md); benchmark evidence sources are in [benchmark/evidence-base.md](benchmark/evidence-base.md).

These docs follow Humanise's own rules: plain prose, no em dashes, no stock AI phrasing, claims checked against sources, and an honest AI-use record. They were drafted and edited with AI help and reviewed by the author. They are not proof of authorship or writing quality.
