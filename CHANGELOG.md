# Changelog

All notable changes to Humanise are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.7] - 2026-12-23

### Changed

- Reorganized the repository root so only required entry points and platform files stay there: `README.md`, `LICENSE`, `CHANGELOG.md`, `CITATION.cff`, `plugin.json`, `mcp.json`, `hooks.json`, `.mcp.json`, and the installers. Moved project configuration to `config/`, detailed docs to `docs/`, and GitHub community files to `.github/`.
- Simplified `README.md` into a shorter front door and moved capability comparison, benchmark tables, and compliance detail to `docs/COMPARISON.md` and `docs/COMPLIANCE.md`.
- Simplified the public wiki pages and updated links to the new documentation paths.

### Fixed

- Hardened the `.docx` redline exporter with shared ZIP and XML safety checks: entry count and decompression byte limits, unsafe path rejection, DTD and entity rejection across encodings, XML 1.0 control-character rejection, and atomic output writes.
- Hardened `metadata_check.py` with encoding-independent XML DTD checks, cumulative actual-byte limits, and inline-code masking so code examples are not reported as HTML comments.
- Restored Level 3 legal meaning-lock negation and modal checks, expanded contraction and lexical-negation locks, added number-word and unit locks, and kept Indian digit grouping together in `lint.py` and `meaning_diff.py`.
- Expanded `lint.py` with curly apostrophes in negations, past-tense stock words, zero-width-split slop detection, dash-variant detection, curly-quote masking, fenced-code triad exclusion, the `academic` profile, and relative URI-encoded SARIF paths. Made `README.md` lint-clean.
- Removed clause-wide masking from Level 3 legal and finance patchwriting checks so verbatim copies stay visible, fixed APA narrative `&` author parsing and secondary `as cited in` citation checking, and corrected the offline DOI docstring.
- Fixed `disclosure.py` so invisible characters cannot bypass unsupported-claim checks and negated statements are not rejected.
- Fixed `hygiene.py --clean --in-place` to refuse symlinks and non-UTF-8 input, write atomically without predictable temporary names, preserve file mode, and leave protected `U+2028`/`U+2029` unchanged. Tightened tag-sequence and variation-selector/ZWJ handling, including a crash on a leading variation selector.
- Hardened `plugin_host.py` regex-risk checks against optional-repetition and possessive/chained quantifiers, decoded JSON escape scanning for blocked characters and wording, whitespace-normalised wording checks, extension pack file and symlink hygiene, merged lint config without weakening stricter em dash rules, and fixed the extension template for `HUMANISE_HOST_DIR=.../scripts` and clean exit code `2` on startup failure.
- Updated the plugin schema with the `academic` profile and valid `compliance_scope` values.
- Confined `hook_runner.py` to files under the hook working folder with a size limit.
- Made Python installers, package builds, and archive writes atomic, and made the shell and PowerShell installers fail closed on unverified branch `--ref` archives and unsafe archive members.
- Added the raw `SKILL.md` file-size check to `scripts/check_sizes.py` and trimmed `SKILL.md` below the 24,000-byte platform cap.
- Refreshed the deterministic benchmark baseline after the locked-token expansion.

## [0.1.6] - 2026-12-23

### Added

- Declarative plugin host `skills/humanise/scripts/plugin_host.py` with cross-platform discovery from `HUMANISE_PLUGIN_DIR` and `~/.config/humanise/plugins`, `--no-plugins` / `HUMANISE_NO_PLUGINS=1` safe mode, pack schema `skills/humanise/schemas/plugin.schema.json`, glossary and defined-term support, house-style lint config, custom phrase and regex lint rules, Markdown specialist overlays, API version checks, scanner-safe wording verification, and `humanise.py plugin list|verify|init|doctor|specialist|profile` commands.
- Four `plugin init --template` starters (`glossary`, `lint-rules`, `specialist-overlay`, `extension`), structured self-healing `plugin verify --json` errors and warnings with `field`, `code`, `message`, and `suggested_fix`, and marketplace-ready optional manifest fields (`author`, `license`, `homepage`, `repository`, `tags`, `tier`, `min_humanise_version`, `compliance_scope`).
- Public example declarative pack `examples/plugins/editorial-house-style/`, developer guide `PLUGINS.md`, AI authoring playbook `docs/PLUGIN-AUTHORING.md`, feature routing guide `docs/FEATURE-ROUTING.md`, and static registry specification `docs/MARKETPLACE-SPEC.md` with `schemas/plugin.schema.json` and `schemas/registry.schema.json`.
- Read-only `pua_or_font_obfuscation` detection in `hygiene.py` for private-use area clusters and replacement characters, with explicit lossless-clean refusal and safe preservation.
- Copywriting and website specialist upgrades: plain-word direct-copy fundamentals, a website and landing page audit checklist, the no-`VOICE.md` clarity fallback for landing pages, websites, blogs, and social posts, and the research-post hybrid route (`blog-website` plus `source-integrity` plus `copywriting` clarity fallback under Level 2 lock).
- Deterministic `copywriting` and `website` lint profiles covering wordy wrappers, abstract nominalisations, hype and superlative terms, vague benefit claims, rhetorical headings, triad slogans, and long-sentence friction.
- Named declarative `profiles` and `page_modes` with preferred words, banned phrases, required outcome and CTA cues, lint configuration, and Markdown guidance, consumed through `humanise.py lint --plugin-profile pack-id:mode` and `humanise.py plugin profile pack-id:mode`; public example pack `examples/plugins/copywriting-website-audit/`.
- Stable Python composition facade `skills/humanise/scripts/humanise_api.py`, public lint helpers, optional plugin-aware lint, meaning-diff, and integrity entry points, and MCP composition functions `get_tool_definitions()` and `dispatch_tool()`.
- Unicode and formatting hygiene tool `skills/humanise/scripts/hygiene.py` with visible code point reports, safe opt-in cleaning, protected Indic/Arabic joiners, emoji sequences, code, URLs, math, frontmatter, and quotations, plus CLI and MCP tool `humanise_hygiene`.
- Read-only metadata and provenance inspector `skills/humanise/scripts/metadata_check.py` for `.docx` core, app, custom, comment, revision, RSID, people, relationship, and package risks, Markdown frontmatter and comments, export-loss warnings, CLI `metadata`, and MCP tool `humanise_inspect_metadata`.
- Offline similarity pre-check `skills/humanise/scripts/similarity.py` with deterministic shingling and winnowing, an 8 to 12 word open-web query pack generator, web-finding ingestion into Categories F/G/H, CLI commands, MCP tools `humanise_similarity_check`, `humanise_query_pack`, and `humanise_web_ingest`, and specialist workflow guidance.
- Built-in public MCP tools `humanise_hygiene`, `humanise_inspect_metadata`, `humanise_similarity_check`, `humanise_query_pack`, and `humanise_web_ingest`, plus composition functions `get_tool_definitions()` and `dispatch_tool()` for inverted-control extensions.
- Offline `integrity_check.py` corpus overlap, query pack, and web-finding ingestion flags, plus deprecated offline DOI handling; public scripts now make no network requests.
- `platforms/hermes/README.md` subdirectory install guidance and a strict Hermes JSON contract test, scanner-safe wording regression test, and shipped tree wording cleanup.
- Guardrail fixtures for hygiene and plugin behavior in `benchmark/data/guardrail-cases.json`.
- Version-agnostic evaluation scorer `benchmark/scripts/score_eval.py` with saved run scoring, metadata capture from `git_sha` and `humanise.json`, `--compare` summary diffs, and blinded `rater-bundle/` generation from Arm A and Arm C outputs, plus `benchmark/data/guardrail-cases.json` with ten deterministic guardrail fixtures and tests in `tests/test_benchmark.py`.
- Saved model-output evaluation run under `benchmark/results/runs/2026-12-22-eval-f9db853/` with three arm outputs, guardrail outputs, pre-repair and post-repair verified outputs, `summary.json`, `report.md`, and a blinded rater bundle. The generic public model label is `AI writing assistant`.
- Release workflow staging and checksum coverage for `dist/core/SKILL.md` (`humanise-core-SKILL.md`) and the three domain packs (`humanise-pack-academic-research.md`, `humanise-pack-legal-finance.md`, `humanise-pack-comms-content.md`), with a staged-source existence test in `tests/test_docs_platforms.py`.
- Installer lifecycle improvements: `--all` reports shared canonical versus tool-specific target reasons and supports `--symlink`/`--link` (copy fallback), `--update` refreshes detected skill copies and Codex agents with clear update hints for npm/npx users, `--clean-legacy` removes only legacy Gemini/Antigravity `humanise` copies after reporting them, and `--skip-git-repos` skips covered tool folders inside git repositories without touching `.git`. All installer, doctor, `HERMES_HOME`, and `CODEX_HOME` paths now share consistent POSIX/Windows fallbacks; `doctor` detects symlink/canonical copies, version drift, Codex `.toml` state, legacy paths, git-tracked config folders, and exposes `update_hint` in JSON and text output. Docs and platform READMEs now include the update story, `HERMES_HOME`, and git-repo safety rules.

### Changed

- Reframed EU AI Act Article 50(4) disclosure output as a self-attested second-subparagraph editorial-review and provenance record, not legal advice, a public disclosure label, or a compliance certificate; added scope notes, post-review edit warning, and compliance-claim guards.
- Updated README, INSTALL, AGENT-INSTALL, comparison table, tool docs, and platform docs for the plugin ecosystem, hygiene, metadata, offline similarity, and compliance framing.
- Clarified that `disclosure.py` records are self-attested and not audit-ready, including in the historical 0.1.5 notes.
- Expanded version checks to include Cursor and OpenCode plugin manifests and centralized release checks for the new scripts.
- Refined deterministic tools from the evaluation run: `integrity_check.py` accepts optional `level` and `domain` flags (and MCP tool arguments) and scopes patchwriting away from faithfully preserved Level 3 legal/finance clauses and numeric metric spans; `meaning_diff.py` context checks now flag meaning-shifting neighbors only; `lint.py` adds `general`, `methods`, `social`, `legal`, and `technical` profiles (CLI, `.humaniserc.json`, and `humanise_lint(profile=...)`); and `score_eval.py` splits raw meaning-lock counts into expected source-backed corrections and unintended drift while passing per-passage level, domain, and profile into scoring.
- Re-scored the saved evaluation run without changing model outputs and refreshed the deterministic baseline report after the meaning-context refinement.
- Fixed the Windows default `HERMES_HOME` fallback to `$HOME\AppData\Local\hermes` so an overridden home directory never shares another user's AppData path across installer and doctor checks.
- Corrected stale byte counts and size labels in README, INSTALL, and platform docs, and added `plugin profile` to the plugin CLI documentation.
- Removed internal model labels from public README, saved evaluation metadata, report, and changelog references; the run directory uses the generic `2026-12-22-eval-f9db853` label.
- Kept generated rater answer keys out of the public tree: `benchmark/results/runs/*/rater-bundle-key/` is ignored and the previously committed public-dev key was removed.

### Fixed

- Restored Python 3.9 compatibility for `hygiene.py --clean --in-place` and `--output` by replacing the Python 3.10-only `Path.write_text(newline=...)` call with a compatible file open.
- Hardened `plugin verify` to scan every file in a declarative pack, reject unreferenced executable files, forbidden file names, and symlinks, reject blocked invisible or control characters, normalize text before blocked-wording checks, and reject backtracking-prone regex constructs such as nested repeated groups and backreferences.
- Hardened the extension starter MCP server against non-object JSON-RPC messages and invalid params.
- Added strict per-tool argument validation to every public MCP tool, rejected invalid JSON-RPC id types, and negotiated protocol versions against the supported list.
- Made the shell and PowerShell installers fail closed when a release asset download fails; the legacy source-archive fallback now requires explicit `--allow-source-fallback` / `-AllowSourceFallback` or `HUMANISE_ALLOW_SOURCE_FALLBACK=1`. Dry-run modes skip downloads and temporary extraction.
- Extended the release gate to audit `dist/humanise.tar.gz` members for forbidden paths and links, scoped release write permission to the release job, and pinned GitHub Actions to commit SHAs.

## [0.1.5] - 2026-12-22

### Added

- Deterministic meaning-lock verifier `skills/humanise/scripts/meaning_diff.py` with Level 0 to Level 3 locks, legal and finance terms, statistics and reporting-period locks, and text, JSON, and SARIF output, sharing the locked-token engine with `lint.py`.
- Deterministic patchwriting and citation auditor `skills/humanise/scripts/integrity_check.py` with Category G checks, offline APA and IEEE citation auditing, placeholder checks, formatting mechanics checks, and opt-in DOI verification.
- Linter support for SARIF 2.1.0 output, `.humaniserc.json` and optional `VOICE.md` rules, and configurable `em_dash` handling (`ban`, `cap`, `allow`).
- Zero-dependency stdio MCP server `mcp/humanise_mcp.py` exposing `humanise_lint`, `humanise_meaning_diff`, `humanise_citation_audit`, `humanise_patchwrite_check`, and `humanise_format_disclosure` with strict JSON-RPC 2.0 framing and stable tool result shapes.
- Universal `skills/humanise/scripts/hook_runner.py` for Agent Plugins 1.1.0 and Claude Code `PostToolUse` hooks, with prose-only linting, no-opinion empty output, and explicit protocol selection.
- Portable root `mcp.json` and `hooks.json` for Agent Plugins 1.1.0, root `.mcp.json` and `hooks/hooks.json` for Claude Code, and a thin `.cursor-plugin/` adapter for Cursor and Grok Build `${CURSOR_PLUGIN_ROOT}` handling.
- OpenCode V2 plugin adapter in `platforms/opencode/plugin/` with `Plugin.define`, `ctx.tool.hook("execute.after")`, Python discovery, soft failure handling, and an `opencode.jsonc` example.
- Generated Hermes Agent Plugins 1.0.0 compatibility package under `platforms/hermes/plugin/`, validated with the local `hermes plugins validate` CLI.
- Cross-platform contract tests in `tests/test_platform_contracts.py` and MCP server tests in `tests/test_mcp.py`.
- AI-use disclosure generator `skills/humanise/scripts/disclosure.py` with seven templates, local-only SHA-256 file hashing, optional git commit capture, JSONL and Markdown appending, and `[writer to confirm]` defaults whenever human review or editorial responsibility is not explicitly confirmed.
- MCP tool `humanise_format_disclosure`, wrapping `disclosure.py` directly and included in `tools/list`, `tools/call`, and server error handling.
- Pure standard-library Word `.docx` track-changes and margin-comments exporter `skills/humanise/scripts/docx_redline.py` with word-level `w:ins` and `w:del` revisions, preserved paragraph and run formatting, unique WordprocessingML IDs, comment merging, placeholder comments, safe complex-paragraph fallback, and JSON or text summaries.
- Disclosure generator tests in `tests/test_disclosure.py` and DOCX redline tests in `tests/test_docx_redline.py`, covering all templates, confirmation flags, hashing, appending, revised `.md`, `.txt`, and `.docx` inputs, OOXML namespaces, comments, IDs, complex paragraphs, and tables.
- Unified zero-dependency CLI `skills/humanise/scripts/humanise.py` with `lint`, `diff`, `audit`, `disclose`, `redline`, `mcp`, and `doctor` subcommands, preserving every standalone script and flag.
- Installer MCP config printing with `--print-mcp-config <opencode|claude|cursor|codex|antigravity>` using the resolved Python executable and server path, plus `--doctor` and `--json` pass-through.
- Fast core single-file edition `dist/core/SKILL.md` and three focused domain packs under `dist/packs/` (`academic-research.md`, `legal-finance.md`, and `comms-content.md`), generated from the same skill and specialist sources.
- Fresh-user usability tests in `tests/test_usability.py`, Python `3.9`, `3.10`, and `3.12` CI coverage on Ubuntu and Windows, `humanise.py doctor --json` CI check, and SARIF smoke checks in `scripts/sarif_smoke.py`.
- Canonical MCP server implementation now lives at `skills/humanise/scripts/humanise_mcp.py`, with `mcp/humanise_mcp.py` kept as a compatibility launcher so installed skill copies work standalone.
- Zero-cost reproducible deterministic evaluation script `benchmark/scripts/run_deterministic_eval.py` and baseline report `benchmark/results/deterministic-baseline.md`, measuring prose patterns, em dashes, stock words, sentence-length variance, meaning-lock preservation, and citation and placeholder findings on the public dev set and pilot edits, with tests in `tests/test_benchmark.py`.
- Public README and platform compatibility upgrades: comparison table for generic prompts, prompt-only rewriting skills, and Humanise; measured deterministic benchmark summary; platform matrix for OpenCode, Claude Code, Antigravity, Codex, Cursor and Grok Build, Hermes, Gemini and Grok Web, CLI and Word `.docx`, and GitHub Actions SARIF; and 30-second quickstarts.

### Changed

- Static Agent Plugins and local MCP and hook manifests now use the single-token `python` command for Windows compatibility, while installer-printed configs use the exact resolved `sys.executable` path and `doctor` reports both `python` and `python3` resolution.
- `humanise.py doctor` detects Windows Store `python` and `python3` aliases and failed `--version` probes, reports them as non-runnable stubs, and prints the exact fix. Minimum Python version messaging is consistent at 3.9 across `doctor`, `README.md`, `INSTALL.md`, and the CI matrix.
- Tightened `meaning_diff.py` precision: masks Humanise review placeholders, avoids treating ordinary sentence-initial words as defined terms or cross-references, normalises quote whitespace and typographic apostrophes, and avoids double-counting DOI digits as numbers. The deterministic baseline now evaluates each pilot passage at its actual triage stakes level and domain, with per-passage results.
- `README.md` and `platforms/README.md` now lead with clearer positioning, the comparison table, the measured deterministic baseline, the compatibility matrix, and copy-paste quickstarts.
- `INSTALL.md` now opens with a "Choose Your 30-Second Setup" table for Web Chat, Coding Agent, CLI/Word Writer, and Team CI personas, with deep platform details below.
- `skills/humanise/SKILL.md` and `references/triage.md` now document the three-pass editorial workflow and deterministic tool-use directives within the existing size budgets, and the shared prompt-injection rule uses scanner-safe neutral wording so the Hermes compatibility copy no longer needs a wording workaround.
- CI now runs Python 3.9, 3.10, and 3.12 on Ubuntu and Windows, checks size budgets, generated outputs, `doctor --json`, SARIF smoke output, the release gate, and the full unittest suite.
- Removed outside inspiration credits and internal tool or model names from public docs, examples, and benchmark pilot reports. Public examples now use the generic "AI writing assistant" label.

## [0.1.4] - 2026-12-21

### Added

- `examples/` with fictional, reproducible academic, social, and legal meaning-lock runs, including inputs, voice samples, outputs, audit tables, and AI-use logs.
- `benchmark/` evaluation system: 42-item dataset design, 12-item public development set with ground-truth claim lists and seeded errors, three fictional voice samples, blind rating protocol, CSV and JSON templates, a standard-library analysis script with tests, a de-identified rater bundle export script with tests, a frozen regression subset with dataset hash, a results template, and an evidence base.
- Linter additions: explicit `--before BEFORE --after AFTER` alongside the working `--locked-diff` flag; locked negation and modal verbs; nearby claim-context checks that flag swapped numbers, moved citations, changed quote attribution, and moved meaning words; project `.humanise-allow` allowlist with warning, `--allowlist FILE`, and `--no-allowlist`.
- `scripts/check_sizes.py` and a CI size-budget step with the portable body budget and single-file edition limits.
- `scripts/release_check.py`, a single local release gate that checks version agreement, sizes, rebuild, tests, example after-texts, package privacy, and optionally installed OpenCode/shared copies (`--check-installed`), documented in `CONTRIBUTING.md`. The maintainer rule is to rerun it after every update.
- `AGENT-INSTALL.md`, a complete plain-language decision guide for AI agents installing Humanise: it asks which app the user has, chooses the route, confirms scope before writing outside the project, gives the exact paths and flags for every supported surface, verifies the install, and tells the user the next step. README now leads with a single paste-ready line pointing to this file.
- End-to-end installer tests for shell checksum verification and pinning, plus Windows PowerShell local-source project install and dry run.
- `benchmark/results/2026-12-21-llm-only-pilot.md`: a three-item LLM-only method smoke test using generic model labels and one cross-route LLM judge. Both conditions receive the same claim list and source extracts in a fairness rerun. It is labelled pilot and is not human-rated proof.
- Human rating readiness in `benchmark/HUMAN-STUDY.md`: minimum viable 18-item study design as a pre-registered subset of the 30 held-out items (three fixed raters, about 3 to 4.5 hours per rater, one primary outcome with the rest secondary, nested-pairs power caveat), held-out authorship and verification roles, private storage rules, salted commitment workflow without publishing the unsalted manifest hash, and a protocol-ready rater scaffold in `benchmark/rater-pack/` (instructions, consent and privacy template, recruitment note, training example). Added `benchmark/scripts/build_rater_pack.py` to assemble the blinded item, audit, and rater-sheet scaffold with rater-facing opaque-label sheets and a separate private key folder, `benchmark/scripts/apply_audit_key.py` to map returned opaque audit rows, `benchmark/scripts/make_blind_order.py` to balance A/B order, and `benchmark/scripts/make_heldout_commitment.py` to publish a salted commitment without item text or the unsalted manifest hash. Candidate and writer-sample blinding remain manual in this release. No raters have been recruited and no human ratings exist yet.
- Platform claims register in `INSTALL.md` with official source URLs and dates checked on 21 December 2026.

### Changed

- Rebuilt `README.md` around the reader decision: a short positioning box with the never-invent promise, "Install it" first with simple steps, copy-ready code blocks, and a callout paste line that sends any AI agent to `AGENT-INSTALL.md`, then "See it work" with three fictional before/after examples in a table, then compact usage, proof, privacy, limits, and project docs. Detailed install routes remain in `platforms/README.md` and `INSTALL.md`.
- Positioning: Humanise humanises the prose, not the provenance. The description, plugin and marketplace manifests, skill intro, README, and tests now accept AI drafts as normal input and keep provenance, prose quality, and honest AI-use records separate.
- Strengthened the AI-use log and disclosure guidance in `SKILL.md`, `integrity-audit.md`, `submit-checklist.md`, and docs: draft origin, sources used, extent of human revision, tool and model if known, date, and an adaptable disclosure sentence; added the two-process authorship spectrum and disclosure rules by journal, university, funder, and client.
- Skill and playbook improvements: content-based stakes assessment, fallback routing map for journalism, medical and safety writing, tax and investment text, resumes and cover letters, UX microcopy, and grant proposals; social platform and risk notes; fiction real-world risk note; regulated copywriting claims; voice consent and privacy; per-genre voice guidance; explicit quick and full output burden.
- Updated `references/research.md` from primary sources checked on 21 December 2026: disclosure policies from COPE, ICMJE, publishers, universities, and funders, plus background notes on provenance and authorship evidence. Corrected source attributions and removed untraceable figures.
- Corrected platform claims: Codex TOML agents are standalone files in `~/.codex/agents/` or `.codex/agents/`, not auto-discovered from a skill folder; `gh skill install` takes the skill ID; Node.js 22.20 and GitHub CLI 2.90.0 requirements; Claude Desktop My Uploads conversion labelled observed behaviour; Claude Duet wording and canonical `claude.ai/customize/plugins` URL; Grok web labels and sources; ChatGPT desktop local-path caveat. Added install-scope confirmation for AI agents.
- Shell and PowerShell installers now download the latest published release asset by default (`humanise.tar.gz` or `humanise.zip`) and verify it against the release `SHA256SUMS.txt` before extraction. `--ref TAG` / `-Ref TAG` pins a release tag, branch refs use the source archive, and an explicit SHA-256 digest still overrides the release checksum. Releases before 0.1.4 fall back to the main archive with a notice. Documented the remaining limits: no GPG signature or pinned TLS certificate check, release checksums share GitHub's trust boundary, branch archives remain mutable, and local-source installs skip downloads.
- Hardened the benchmark method: disjoint clean and seeded target IDs with error IDs as seeded targets, de-identified rater bundle export, Wilson plus item-clustered bootstrap intervals, raw agreement alongside Krippendorff alpha and Fleiss kappa, explicit voice abstention reporting, total and non-severe meaning-error rates, input validation, template filename support, pre-registration and adjudication rules, corrected Van Vlasselaer correction note, and a hashed regression subset covering every genre and clean controls.
- Corrected example and doc details: legal example uses quick mode and accounts for removed immediacy, academic example keeps its shading implication narrow and labels its run as abridged, AI-use logs mark unconfirmed human review as writer to confirm, README gives a first-screen quick install and genre fit, pattern catalogue em dashes limited to the pattern 30 example, and British spelling fixes.
- Installers (`scripts/install.py`, `install.sh`, `install.ps1`) now copy the eleven `humanise_*.toml` Codex custom agents to `~/.codex/agents/` when Codex is detected or `--all` is used, and to `.codex/agents/` with `--project`; they replace only matching `humanise_*.toml` files, support backup and dry-run (including new Python `--dry-run`), and remove only `humanise_*.toml` files on uninstall. `--target DIR` still installs only the skill folder.
- Replaced the full single-file web edition (about 141 KB in the last release) with a generator-built compact web edition (about 120 KB, roughly 18,800 whitespace tokens, down from about 22,000). It keeps the core instructions, triage and meaning lock, integrity audit, submission checklist, voice profile template, a quick pattern guide with all 36 titles and Tell lines, condensed specialist rules, and the message layout and names appendix; full pattern examples and specialist playbooks stay in the repository skill. Added a 120,000-character compact budget to `scripts/check_sizes.py` and CI.
- Strengthened the academic worked example after-text for a more specific scholarly voice while keeping the same supplied facts, three annotated changes, plain-language audit row, and AI-use log; synced `examples/academic/run.md` and `after.md`.
- Added voice rewrite guidance to `SKILL.md` and `references/specialists/voice-rhythm.md`: stock labels in a draft ("success", "significant challenges") are not supplied facts, so a rewrite removes them and keeps only supported claims. This followed a user-journey check where a voice rewrite kept draft slogans.
- Corrected Codex uninstall wording to match behaviour: uninstall removes only files named `humanise_*.toml` in selected agent folders, and leaves other custom agents alone.
- Hardened the source-integrity audit pack and rater scaffold: audit targets now reach raters as opaque shuffled IDs (`t1`, `t2`, ...) with target statements, never original `e`/`c` target IDs, labels, or error types; claim copies use an allowlist of rater-visible fields; writer IDs are removed from the rater bundle and kept in the private key; rater-facing sheets for pairwise, voice, and rubric use opaque labels without system names, answer columns, or `correct_writer`. `export_rater_bundle.py` requires `target_text` for unsupported claims without a target claim, `build_rater_pack.py` generates the rater-facing sheets, and new `apply_audit_key.py` joins returned flag sheets to the private key before analysis. Protocol docs state that candidate and writer-sample blinding and translation to analysis-ready sheets are manual coordinator steps in this release, and that audit and meaning sheets cover one designated candidate.
- Added `benchmark/scripts/make_blind_order.py` for balanced, seeded A/B presentation order, and clarified the study design: one primary outcome with the rest secondary, nested-pairs power caveat, 18 items as a pre-registered subset of 30, fixed three-rater design, five legal and finance items, and 12 items as the feasibility threshold.
- Hardened the held-out commitment: the public record no longer publishes the unsalted `manifest_sha256`, and the commitment script rejects overlapping or nested public and private paths. Updated the LLM-only pilot report with the item-clustered interval column, JSON `null` wording, and a recorded judge brief in `benchmark/results/pilot-2026-12-21/judge-prompt.md`.
- Added private local benchmark ignore paths (`benchmark/held-out/`, `benchmark/results/private/`) and benchmark doc links to the human study plan; updated Codex and web edition platform docs to match installed behaviour and compact contents.
- Split the monolithic test file into linter, skill, installer, docs and platforms, and benchmark test files; updated `CONTRIBUTING.md` with benchmark, example, and platform claim contribution rules.
- README states the MIT licence that applies today and does not propose a future licence change.
- Focused public-facing copy on writing voice, source integrity, and honest AI-use records; removed secondary provenance-topic language from README, `AGENT-INSTALL.md`, INSTALL, CONTRIBUTING, and the benchmark overview, and removed it from the public skill description. Behavioural safeguards stay in the skill rules and references.
- Reviewed README, `AGENT-INSTALL.md`, CHANGELOG, INSTALL, CONTRIBUTING, SECURITY, platform READMEs, examples README, and benchmark README with the Humanise linter and plain-language rules: no em dashes, negative parallelism, or unintended stock words remain. The only stock-word hits are the deliberate before examples in README.
- **Rule number one: never invent anything.** Added the rule as the product's stated USP, updated `SKILL.md` and shared rules, and added message layout and name rules with `references/formatting.md` and a new web appendix. Centralized shared-rule extraction from `SKILL.md` so generated Claude agents, Codex TOMLs, web editions, and platform bundles cannot drift from the source; added propagation tests.
- Implemented the orchestration pass for 0.1.4: added root `humanise.json` as the single source for skill identity, version, specialist registry, platform targets, shared-rule markers, and size budgets; moved specialist and platform registries out of `scripts/install.py`; added `scripts/build.py --check` to build into a temporary directory and compare every generated artifact without touching the workspace; added `release-manifest.json` with source and artifact SHA-256 hashes; updated CI and `release_check.py` to run the non-mutating build check; made the Python installer link-first with relative links and copy fallback (`--copy` forces independent copies); expanded `--check-installed` to all existing local roots; removed the seven committed local platform copy trees so platform folders hold only hand-written instructions and generated web/plugin upload files (release manifest entries fell from 261 to 30); added a tag-gated release workflow that checks the tag against `humanise.json`, runs `release_check.py`, stages uniquely named release assets, creates `SHA256SUMS.txt`, and publishes the assets on the GitHub release.
- Added portable Agent Plugins 1.1.0 support: root `plugin.json` uses the closed official schema and sits alongside `.claude-plugin/plugin.json`, and the authored plugin ZIP includes both manifests plus `skills/humanise/` so the same package can be loaded by conformant clients. Added deterministic `dist/humanise.tar.gz` for the shell installer, with byte-identical rebuild checks and release checksum coverage. Added a pre-0.1.4 fallback row to platform docs and claims register for the Agent Plugins schema.
- Audit follow-up: fixed the email and finance worked examples so they obey rule one and the formatting rules, clarified message layout and name handling, corrected British spellings and stale doc sizes, normalized generated text files and ZIP entries to LF, made `--dry-run` read-only for generated manifests, made `release_check.py` flag stale generated outputs after rebuilding and verify all existing installed skill folders, and moved the background diagnostic protocol out of public docs.
- Added a safety-audit follow-up that tightened internal refusal precedence, shared Codex agent rules, provenance-erasure warnings, research-use limits, similarity-format cautions, and AI-use log examples.

### Removed

- GitHub Copilot from the bug report platform list, matching the supported platform set.

### Fixed

- `README.md` and `INSTALL.md` no longer claim that every claim is audited; they say claims are checked against supplied sources and unverifiable gaps are marked.
- Restored Python 3.9 compatibility in the rater pack builder and release manifest writer by opening files with `newline` support instead of passing `newline` to `Path.write_text`.

## [0.1.3] - 2026-12-20

### Added

- `platforms/` folders with the exact copyable skill folder or upload file and short install and update READMEs for Claude Desktop, claude.ai, and Cowork; Claude Duet; Claude Code; Codex; Cursor and Grok Build Agents Window; Grok CLI; OpenCode; Hermes Agent; Gemini web app; Grok web app; and Antigravity.
- `scripts/install.py --platforms` to sync generated platform skill copies, single-file web upload files, and the manual Claude plugin ZIP. `--gemini --zip` now syncs them too.
- CI tests on Windows, macOS, and Linux for the test suite and generated-file checks.

### Changed

- Reorganised README and INSTALL around an app picker, Windows, macOS, and Linux commands, and per-app official paths verified on 2026-12-20. Added `gh skill install` and `npx skills add` routes.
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

- Shortened the `SKILL.md` description to 499 characters so Claude Desktop's converted skill wrapper does not truncate it, and aligned the plugin and marketplace descriptions with the honest AI-use positioning and author credit.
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
- Background provenance and disclosure notes with primary sources and dated access details.
- Single-file web edition for Gemini Apps and Grok, a ZIP fallback, and a paste-ready prompt for chats without skill support.
- Full multi-file packages for claude.ai, Claude Desktop, and ChatGPT, plus ChatGPT and Codex UI metadata, Claude Code plugin manifests, eleven Claude Code plugin specialist agents, and eleven Codex specialist agents.
- One-line installers for macOS and Linux (`install.sh`) and Windows (`install.ps1`) that install for the current user across universal and detected native agent folders, with no Python, Node, git, or admin rights required.
- Python installer with automatic user-wide folder detection and `--all`, `--project`, `--target`, `--gemini`/`--web`, and `--zip`.
- Unit tests, GitHub Actions CI, MIT licence, README, contributing guide, security policy, citation file, issue and pull request templates, and GitHub wiki.

[Unreleased]: https://github.com/withkeshav/humanise/compare/v0.1.7...HEAD
[0.1.7]: https://github.com/withkeshav/humanise/releases/tag/v0.1.7
[0.1.6]: https://github.com/withkeshav/humanise/releases/tag/v0.1.6
[0.1.5]: https://github.com/withkeshav/humanise/releases/tag/v0.1.5
[0.1.4]: https://github.com/withkeshav/humanise/releases/tag/v0.1.4
[0.1.3]: https://github.com/withkeshav/humanise/releases/tag/v0.1.3
[0.1.2]: https://github.com/withkeshav/humanise/releases/tag/v0.1.2
[0.1.1]: https://github.com/withkeshav/humanise/releases/tag/v0.1.1
[0.1.0]: https://github.com/withkeshav/humanise/releases/tag/v0.1.0
