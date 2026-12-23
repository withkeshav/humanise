# Examples

These are fictional, original worked examples. They show what Humanise is asked to do and what a careful run returns. They are **illustrative edited examples, not measured benchmark results**. No human rating or model comparison was run on them. Every example follows rule number one: Humanise never invents facts, names, numbers, or citations.

Each example records its inputs, command, output, audit table, and AI-use log. The `after.md` files contain only the edited text and pass the repository linter with no warnings.

| Example | Genre | What it shows | Files |
|---|---|---|---|
| [Academic paragraph](academic/run.md) | Academic literature discussion | Writer's voice, rhythm, corrected statistic and citation locator, unsupported claim removed, honest AI-use log | [Input notes](academic/input-notes.md), [voice sample](academic/voice-sample.md), [AI draft](academic/draft.md), [after](academic/after.md) |
| [Social post](social/run.md) | LinkedIn or community post | Plain voice, concrete numbers, no hype or engagement bait | [Input notes](social/input-notes.md), [voice sample](social/voice-sample.md), [AI draft](social/draft.md), [after](social/after.md) |
| [Legal clause](legal-meaning-lock/run.md) | Legal meaning lock | Minimal clarity edit that restores legal effect, flags changes, and refuses a voice flourish | [Input notes](legal-meaning-lock/input-notes.md), [AI draft](legal-meaning-lock/draft.md), [after](legal-meaning-lock/after.md) |

Reproduce the deterministic part from the repository root:

```bash
python skills/humanise/scripts/lint.py examples/academic/after.md --fail-on-findings
python skills/humanise/scripts/lint.py examples/social/after.md --fail-on-findings
python skills/humanise/scripts/lint.py examples/legal-meaning-lock/after.md --fail-on-findings
python skills/humanise/scripts/lint.py examples/academic/after.md --before examples/academic/draft.md
```

Declarative plugin examples live under [`plugins/`](plugins/): [`editorial-house-style`](plugins/editorial-house-style/) for a glossary and lint rules and [`copywriting-website-audit`](plugins/copywriting-website-audit/) for named page modes. They are data packs with no executable code.

All names, studies, companies, statutes, numbers, and events in these examples are fictional and were written for this repository. They are not evidence about any real person, product, or paper.

Run the commands from the repository root, or use the path to your installed skill folder. On the academic `--before` command, findings and exit code 1 under `--fail-on-findings` are expected because the draft contains planted errors and locked tokens; the clean `after.md` checks are the ones that must pass with no warnings.
