# Changelog

All notable changes to Humanise are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.1] - 2026-12-20

### Added

- Explicit routing model with genre specialists, overlays (`voice-rhythm`, `source-integrity`), and lock specialists (`legal-writing`, `finance-writing`), a four-line routing note, and hybrid examples for law review articles, LinkedIn ads, newsletters, and grant proposals.
- Academic specialist section conventions, discipline notes, academic exemptions, claim-strength calibration, citation function, statistics lock, search-basis rule for gap claims, and disclosure-rule prompting; legal defined-term inventory and fiction continuity extraction.
- Social media per-platform notes, regulated and comparative claim escalation for copywriting, email thread and subject preservation, and `VOICE.md` privacy warnings.
- Linter `--locked-diff BEFORE` to compare locked tokens (numbers, dates, units, citations, quotes, URLs, code) and `--allow-term WORD` for literal terms.
- Installer version pinning (`--ref`/`-Ref`, `HUMANISE_REF`), optional SHA-256 verification (`--sha256`/`-Sha256`, `HUMANISE_SHA256`), opt-in backups (`--backup`/`-Backup`, `HUMANISE_BACKUP_DIR`), and uninstall flags (`--uninstall`/`-Uninstall`).
- `INSTALL.md` with installer details, agent install steps, and update, backup, and uninstall behaviour; README worked example and AI-agent install steps.
- CI-enforced portable body budget of 23,500 bytes, leaving a 500-byte margin below Antigravity's 24 KB preload limit.

### Changed

- Renamed the protocol PDF to `human-writing-and-integrity-protocol.pdf` and stated that `skills/humanise/` is the live source of truth.
- Documented that the single-file web edition intentionally inlines the full skill rather than shipping a lite variant that would drop content Gemini and Grok cannot load separately.
- Added `VOICE.md` to the repository `.gitignore` and documented privacy handling for personal writing samples.

## [0.1.0] - 2026-12-20

### Added

- Portable `humanise` Agent Skill, by Keshav Maheshwari, a writing and language voice skill (not audio or speech) with seven commands: `full`, `quick`, `audit`, `review`, `voice`, `init`, and `checklist`. Brand spelling is Humanise throughout, with skill ID `humanise`.
- Writing and language voice positioning across the skill, README, manifests, specialist guides, and research notes: Humanise gives a draft the writer's own voice; it does not humanise AI-written text, disguise AI use, or act as an audio, speech, or voice-cloning tool.
- Triage protocol with four stakes levels and a meaning lock for legal, finance, academic, medical, safety, and regulatory writing.
- Eleven specialist playbooks and subagents: academic writing, social media, copywriting, blog and website, email and workplace, fiction and narrative, technical documentation, voice and rhythm, source integrity, legal writing, and finance writing.
- Voice matching, a 36-pattern catalogue, the A to H integrity audit, placeholder conventions, a submission checklist, and a reusable voice profile saved as `VOICE.md`. Voice setup is optional: writers can try the skill on a draft first and run `init` whenever they want.
- Optional standard-library prose linter at `skills/humanise/scripts/lint.py`.
- Detection and provenance notes covering Turnitin, provider text watermarks (SynthID-Text, Claude, textGrain, Grok), C2PA Content Credentials, and the rule against stripping provenance signals.
- Single-file web edition for Gemini Apps and Grok, a ZIP fallback, and a paste-ready prompt for chats without skill support.
- Full multi-file packages for claude.ai, Claude Desktop, and ChatGPT, plus ChatGPT and Codex UI metadata, Claude Code plugin manifests, eleven Claude Code plugin specialist agents, and eleven Codex specialist agents.
- One-line installers for macOS and Linux (`install.sh`) and Windows (`install.ps1`) that install for the current user across universal and detected native agent folders, with no Python, Node, git, or admin rights required.
- Python installer with automatic user-wide folder detection and `--all`, `--project`, `--target`, `--gemini`/`--web`, and `--zip`.
- Unit tests, GitHub Actions CI, MIT licence, README, contributing guide, security policy, citation file, issue and pull request templates, and GitHub wiki.

[Unreleased]: https://github.com/withkeshav/humanise/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/withkeshav/humanise/releases/tag/v0.1.1
[0.1.0]: https://github.com/withkeshav/humanise/releases/tag/v0.1.0
