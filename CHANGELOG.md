# Changelog

All notable changes to Humanise are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.3] - 2026-12-20

### Added

- `platforms/` folders with the exact copyable skill folder or upload file and short install and update READMEs for Claude Desktop, claude.ai, and Cowork; Claude Duet; Claude Code; Codex; Cursor and Grok Build Agents Window; Grok CLI; OpenCode; Hermes Agent; Gemini web app; Grok web app; and Antigravity.
- `scripts/install.py --platforms` to sync generated platform skill copies, single-file web upload files, and the manual Claude plugin ZIP. `--gemini --zip` now syncs them too.
- CI tests on Windows, macOS, and Linux for the test suite and generated-file checks.

### Changed

- Reorganized README and INSTALL around an app picker, Windows, macOS, and Linux commands, and per-app official paths verified on 2026-12-20. Added `gh skill install` and `npx skills add` routes.
- `install.py --project`, `install.sh --project`, and `install.ps1 -Project` also write `.grok/skills/humanise` for the Grok CLI alongside `.agents/skills` and `.claude/skills`. Installer messages point to the platform folders.
- Corrected Antigravity paths after a critical audit: `.agents/skills` is the default project folder and `.agent/skills` remains legacy. Fixed stale installer help text, added repository-root notes and Windows copy commands to the platform READMEs, and clarified Grok web update wording.
- Added tests for platform bundles, platform READMEs, removed unsupported platform folders, and project installs covering Grok CLI.

### Removed

- Removed the Gemini CLI and GitHub Copilot platform folders, docs, and installer target detection to keep the supported app set focused. Antigravity remains supported.

## [0.1.2] - 2026-12-20

### Added

- Authored Claude plugin ZIP at `dist/humanise-plugin.zip`, built by `scripts/install.py --plugin-zip` (and alongside the default `--zip` build), with `.claude-plugin/plugin.json`, `.claude-plugin/icon.png`, `skills/humanise/`, the eleven root Claude subagents, `README.md`, and `LICENSE`.
- Square 1024 px PNG plugin icon at `.claude-plugin/icon.png`, clearing the optional Claude plugin validator icon warning.
- Claude Desktop, claude.ai, and Claude Duet marketplace install instructions using Add > Add marketplace with `withkeshav/humanise`, Sync automatically or Check for updates, and the Claude Code one-line install `/plugin install humanise --marketplace withkeshav/humanise`.

### Changed

- Shortened the `SKILL.md` description to 499 characters so Claude Desktop's converted skill wrapper does not truncate it, and aligned the plugin and marketplace descriptions with the no-detector-evasion positioning and author credit.
- Corrected the public install docs: removed the claim that a repository URL cannot be used in Claude Desktop, documented the unified Plugins page and the limits of My Uploads converted skill plugins, and explained that marketplace plugins update from the repository while uploaded copies need manual replacement.
- Updated tests, CI package rebuilding, README, and INSTALL for the authored plugin package and update paths.
- Clarified rhythm guidance and linter wording so similar-length runs are a cue to inspect, not a quota to break by chopping prose or forcing fragments. Clear parallel, methods, and procedural runs can stay.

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

[Unreleased]: https://github.com/withkeshav/humanise/compare/v0.1.3...HEAD
[0.1.3]: https://github.com/withkeshav/humanise/releases/tag/v0.1.3
[0.1.2]: https://github.com/withkeshav/humanise/releases/tag/v0.1.2
[0.1.1]: https://github.com/withkeshav/humanise/releases/tag/v0.1.1
[0.1.0]: https://github.com/withkeshav/humanise/releases/tag/v0.1.0
