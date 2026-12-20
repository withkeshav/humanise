# Contributing to Humanise

Thanks for helping improve Humanise. This project stays small on purpose: one skill, one linter, one installer, and one set of generated packages. Only files that belong in the public project should be committed.

## Ways to help

- Report a bug with the bug report template.
- Suggest an improvement with the feature request template.
- Improve the pattern catalogue, audit rules, specialist playbooks, commands, or platform packaging.
- Share before and after examples of real drafts, with private details removed.

## Ground rules

- Be respectful in issues, pull requests, and discussions. Harassment, personal attacks, and publishing private information are not welcome.
- Humanise is for clear writing in the writer's own writing and language voice and for source integrity. Voice means writing voice, not audio or speech. Do not add detector evasion, detector-score promises, claims that text is "undetectable", or features that disguise AI-written text.
- Never change the soul of the writing. Legal, finance, academic, medical, safety, and regulatory text follows the meaning lock in `skills/humanise/references/triage.md`. Do not weaken those rules.
- Never invent facts, quotes, or citations in examples. Use `[CITATION NEEDED: what is missing]` or `[UNVERIFIED: check DOI or URL]` when a source is missing.
- **No em dashes in any prose you write.** This covers README, CHANGELOG, docs, wiki pages, issues, pull requests, commit messages, comments, tests, and manifests. Use commas, colons, parentheses, or split the sentence. The only exceptions are code literals needed to detect or demonstrate an em dash (the lint script and the pattern 30 example).
- **No raw AI copy.** Write plain, specific prose that follows Humanise itself: cut stock words, forced triads, staged openers, and hype. Edit anything a tool drafts for you before you submit it.
- Keep the portable `skills/humanise/SKILL.md` body at or under 23,500 bytes and under 500 lines. That leaves a 500-byte margin below Antigravity's 24,000-byte preload limit and meets the Agent Skills guidance.
- Keep `name: humanise` equal to the `skills/humanise/` folder name.
- Do not add web addresses or scripts to the single-file web edition; it is generated automatically.

## Development

Requirements: Python 3.9 or newer for the Python installer, linter, and tests. The one-line shell and PowerShell installers need only tools built into macOS, Linux, and Windows.

```bash
python -B -m unittest discover -s tests -v
python -B scripts/install.py --gemini --zip
python skills/humanise/scripts/lint.py README.md INSTALL.md CHANGELOG.md CONTRIBUTING.md SECURITY.md platforms/README.md platforms/*/README.md
```

Generated files must not be edited by hand:

- `agents/humanise-*.md` (Claude Code plugin specialist agents)
- `skills/humanise/agents/humanise_*.toml` (Codex specialist agents)
- `dist/gemini/humanise/SKILL.md`, `dist/gemini/humanise.zip`, `dist/humanise-prompt.md`
- `dist/humanise.zip`, `dist/humanise-plugin.zip`
- Skill copies under `platforms/<app>/<native-dir>/humanise/`
- `platforms/gemini-web-app/SKILL.md`, `platforms/grok-web-app/SKILL.md`, `platforms/claude-desktop/humanise-plugin.zip`

The `platforms/README.md` and `platforms/<app>/README.md` instructions are hand-written and should be updated with the relevant app, paths, and official docs link when packaging changes. Edit the source in `skills/humanise/`, `scripts/install.py`, `install.sh`, `install.ps1`, or `LICENSE`, then rebuild.

## Pull requests

1. Keep the change focused on one problem.
2. Run the tests and rebuild the packages.
3. Update `tests/test_lint.py` when you add or change a command, specialist, manifest, appendix, or generated file.
4. Add a line under `[Unreleased]` in `CHANGELOG.md`.
5. Check that no em dash slipped into prose, including commit messages and PR descriptions.
6. Confirm that no local-only files or secrets are staged: `git status` should show only intended files.

By contributing, you agree that your contribution is licensed under the MIT Licence in this repository.
