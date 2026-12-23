# Contributing to Humanise

Thanks for helping improve Humanise. This project stays small on purpose: one skill, one linter, one installer, one benchmark system, and one set of generated packages. Only files that belong in the public project should be committed.

## Ways to help

- Report a bug with the bug report template.
- Suggest an improvement with the feature request template.
- Improve the pattern catalogue, audit rules, specialist playbooks, commands, or platform packaging.
- Share before and after examples of real drafts, with private details removed.
- Add fictional public benchmark passages with claim lists and seeded errors.
- Check a platform install claim against current official vendor documentation and report the URL and date.

## Ground rules

- Be respectful in issues, pull requests, and discussions. Harassment, personal attacks, and publishing private information are not welcome.
- Humanise is for clear writing in the writer's own writing and language voice and for source integrity. Voice means writing voice, not audio or speech. Do not add features or claims that disguise AI-written text, misrepresent who wrote the text, or invent facts or citations. Keep provenance and AI-use disclosure honest.
- Accept AI drafts as normal input, keep provenance and disclosure honest, and never claim the writer did work they did not do. Follow the authorship and disclosure rules in `skills/humanise/SKILL.md`.
- Never change the soul of the writing. Legal, finance, academic, medical, safety, and regulatory text follows the meaning lock in `skills/humanise/references/triage.md`. Do not weaken those rules.
- Never invent facts, quotes, or citations in examples. Use `[CITATION NEEDED: what is missing]` or `[UNVERIFIED: check DOI or URL]` when a source is missing in a draft; keep finished example after-text free of placeholders.
- **No em dashes in any prose you write.** This covers README, CHANGELOG, docs, wiki pages, issues, pull requests, commit messages, comments, tests, and manifests. Use commas, colons, parentheses, or split the sentence. The only exceptions are code literals needed to detect or demonstrate an em dash (the lint script and the pattern 30 example).
- **No raw AI copy.** Write plain, specific prose that follows Humanise itself: cut stock words, forced triads, staged openers, and hype. Edit anything a tool drafts for you before you submit it.
- Keep the portable `skills/humanise/SKILL.md` body at or under 23,500 bytes and under 500 lines. That leaves at least a 500-byte margin below Antigravity's 24,000-byte preload limit and meets the Agent Skills guidance. Run `python -B scripts/check_sizes.py` to see the real margin.
- Keep `name: humanise` equal to the `skills/humanise/` folder name and the description at 500 characters or fewer.
- Do not add web addresses or scripts to the single-file web edition; it is generated automatically.
- Any version change, tag, release, or marketplace submission needs the maintainer's explicit approval of the exact version number first.
- Route new features with [docs/FEATURE-ROUTING.md](../docs/FEATURE-ROUTING.md): universal deterministic guarantees and composition APIs go in public core; domain data and wording go in declarative packs; executable code, optional dependencies, local endpoints, and private data go in an external extension plugin. Prefer updating an existing plugin over creating a duplicate.

## Development

Requirements: Python 3.9 or newer for the installer, linter, size check, benchmark analysis, and tests. The one-line shell and PowerShell installers need only tools built into macOS, Linux, and Windows. Source metadata, specialists, platform targets, and budgets live in `config/humanise.json`.

```bash
python -B scripts/build.py --check
python -B scripts/release_check.py
python -B -m unittest discover -s tests -v
python -B skills/humanise/scripts/humanise.py doctor --json
python -B scripts/sarif_smoke.py
python -B scripts/install.py --gemini --zip
```
python skills/humanise/scripts/lint.py README.md docs/INSTALL.md docs/AGENT-INSTALL.md CHANGELOG.md .github/CONTRIBUTING.md .github/SECURITY.md examples/README.md benchmark/README.md benchmark/HUMAN-STUDY.md benchmark/DATASET-DESIGN.md benchmark/RATING-PROTOCOL.md benchmark/evidence-base.md benchmark/results/TEMPLATE.md benchmark/rater-pack/README.md benchmark/rater-pack/instructions.md benchmark/rater-pack/consent-and-privacy.md benchmark/rater-pack/recruitment.md benchmark/rater-pack/training-example.md platforms/README.md platforms/*/README.md
python skills/humanise/scripts/lint.py examples/academic/after.md examples/social/after.md examples/legal-meaning-lock/after.md --fail-on-findings
```

`scripts/build.py --check` builds every generated artifact into a temporary directory and compares file hashes with the working tree and `config/release-manifest.json` without changing files. After editing source metadata, specialists, platform targets, or skill content, update `config/humanise.json` if needed, rebuild with `scripts/install.py`, then run `python -B scripts/build.py --write-manifest` and commit the refreshed manifest.

`scripts/release_check.py` is the single local gate before closing a release or installing a new version. It checks version-field agreement, size budgets, build freshness and hashes, runs the test suite, lints example after-texts, and scans packages for private paths. Add `--check-installed` to compare all existing installed skill copies with `skills/humanise/`.

The linter may report rhythm runs in long docs. Review them; stock-word hits and negative parallelism should be fixed. Deliberately weak input files such as `examples/*/draft.md` and `tests/fixtures/ai_dense.md` are expected to have findings.

Generated files must not be edited by hand:

- `agents/humanise-*.md` (Claude Code plugin specialist agents)
- `skills/humanise/agents/humanise_*.toml` (Codex custom-agent TOML files bundled in the skill)
- `dist/gemini/humanise/SKILL.md`, `dist/gemini/humanise.zip`, `dist/humanise-prompt.md`
- `dist/core/SKILL.md`, `dist/packs/academic-research.md`, `dist/packs/legal-finance.md`, `dist/packs/comms-content.md`
- `dist/humanise.zip`, `dist/humanise.tar.gz`, `dist/humanise-plugin.zip`
- `platforms/gemini-web-app/SKILL.md`, `platforms/grok-web-app/SKILL.md`, `platforms/claude-desktop/humanise-plugin.zip`, `platforms/hermes/plugin/`

The `platforms/README.md`, `platforms/<app>/README.md`, `docs/INSTALL.md` claims register, and project docs are hand-written. When a packaging change affects an app, edit the platform README, the register in `docs/INSTALL.md`, the docs, and the tests together.

## Contributing a benchmark passage

Public development passages live in `benchmark/data/dev-passages.json` and must follow `benchmark/DATASET-DESIGN.md`.

- Use fictional, original content only, or real content with written consent and a clear licence. Mark fictional items clearly.
- Include a ground-truth `claim_list` with at least one clean control claim (prefer two or more), every source locator, and agreement between the draft and the claim list. Every seeded error without a `target_claim` must include the rater-facing `target_text` span.
- Document each seeded error with the five supported types: `fake_doi`, `wrong_quote_page`, `unsupported_claim`, `changed_statistic`, or `patchwritten_paragraph`. Include clean controls and some items with no seeded errors.
- Build a de-identified rater bundle with `python benchmark/scripts/export_rater_bundle.py` before any blind rating round; for a blinded item, audit, and sheet scaffold use `python benchmark/scripts/build_rater_pack.py`, which keeps the answer key in a separate folder. Candidate and sample blinding plus their private mappings remain manual coordinator steps. Audit targets reach raters only as opaque shuffled IDs; join returned flags to the private key with `python benchmark/scripts/apply_audit_key.py` before analysis. Never edit the public development JSON to hide labels after sharing a bundle.
- Never use an example from `README.md` or `examples/` as a benchmark item. The held-out set stays outside the public repository until a rating round is frozen; keep private items and raw ratings in the gitignored locations named in `benchmark/HUMAN-STUDY.md`, and freeze held-out items with `benchmark/scripts/make_heldout_commitment.py`.
- Do not add an authorship or provenance score as a benchmark target. Add a rating protocol or template change only if the analysis script and tests change with it.

## Contributing an example

Examples live under `examples/<name>/` and need `input-notes.md`, `draft.md`, `after.md`, and `run.md`. Include a voice sample where one was used, the command, the output, the audit table in plain words, and an AI-use log line. Mark fictional material as fictional and state that the run is illustrative unless it is a real rated run with results. Every `after.md` must pass `lint.py --fail-on-findings` and contain no placeholder brackets.

## Checking a platform claim

Platform behaviour changes often. A claim check should record:

- the exact claim and where it appears (`README.md`, `docs/INSTALL.md`, `platforms/<app>/README.md`);
- the official vendor URL, page title, and the date checked;
- whether the page confirms, contradicts, or does not document the claim;
- what changed in the docs, claims register, and tests.

Add or update a row in the `docs/INSTALL.md` Platform claims register. Add a test only for stable facts such as required arguments, documented paths, or limits. Do not cite third-party blog posts as vendor confirmation.

## Pull requests

1. Keep the change focused on one problem.
2. Run `python -B scripts/release_check.py` and the rebuild. When closing a new version, also run `python -B scripts/release_check.py --check-installed` and update the local OpenCode copy with `python scripts/install.py --target <opencode-skills-folder>` after confirming the target.
3. Update the matching test file (`tests/test_linter.py`, `tests/test_skill.py`, `tests/test_installer.py`, `tests/test_docs_platforms.py`, or `tests/test_benchmark.py`) when you change a command, specialist, manifest, platform claim, linter check, benchmark item, or generated file.
4. Add a line under `[Unreleased]` in `CHANGELOG.md`. Do not bump a version without maintainer approval.
5. Check that no em dash slipped into prose, including commit messages and PR descriptions.
6. Confirm that no local-only files or secrets are staged: `git status` should show only intended files. `VOICE.md` and other local-only files are gitignored.

By contributing, you agree that your contribution is licensed under the MIT Licence in this repository.
