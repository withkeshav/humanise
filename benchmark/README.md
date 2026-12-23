# Humanise benchmark

A small, reproducible evaluation method for Humanise as an integrity editor. It measures whether editing improves prose in a writer's voice without damaging meaning or source integrity.

## Status

- **Protocol-ready.** The dataset design, public development set, rating protocol, templates, analysis script, regression subset, and results template exist and are tested.
- **No human-rated results yet.** No public claim about voice match, preference, meaning preservation, or error catch rate is supported until a blinded human rating is completed and reported with `benchmark/results/TEMPLATE.md`. The minimum viable human study, held-out plan, and rater pack are in `HUMAN-STUDY.md` and `rater-pack/`; no raters have been recruited and no human ratings exist yet.
- **LLM-only pilot only.** `results/2026-12-21-llm-only-pilot.md` records a three-item fairness-rerun method smoke test with free models and one LLM judge. It is not human-rated proof and must not appear in README proof claims. `results/deterministic-baseline.md` records automated deterministic tool counts on the public dev set and three pilot items; it is separate from blinded human raters and is not proof of prose quality.
- **No provenance scoring here.** Authorship and provenance scores are not outcomes. The public development set is for development and training only; do not use it as held-out proof.

## What is measured

1. **Meaning preservation:** claim inventory checked line by line, locked-token diff from the linter (numbers, dates, citations, quotes, negations, modals, and nearby claim context), hedge and negation changes, errors per 1,000 words, and severe-error count.
2. **Source integrity:** seeded errors (fake DOI, wrong quote or citation locator, unsupported claim, changed statistic, patchwritten paragraph) and clean controls. Catch rate and false-flag rate are reported separately.
3. **Voice match:** blind matching of output to the correct writer sample against distractor writers.
4. **Naturalness and quality:** blind pairwise preference against the raw AI draft and a generic-edit control from the same base model and input, with rater reasons.
5. **Genre fitness:** rubric per specialist, scored against genre conventions.
6. **Cost:** wall-clock time, token use where available, and user interventions.

## Files

| Path | What it is |
|---|---|
| `DATASET-DESIGN.md` | 42-item design, strata, public development set, held-out protocol, seeded errors |
| `HUMAN-STUDY.md` | Minimum viable human study, rater pack contents, held-out authorship and salted commitment plan |
| `RATING-PROTOCOL.md` | Blinding, shuffling, rater counts, pairwise and rubric tasks, agreement, LLM-judge limits |
| `rater-pack/` | Protocol-ready rater instructions, consent and privacy note, recruitment note, training example |
| `evidence-base.md` | Peer-reviewed method sources, access dates, contradictions, and rejected shortcuts |
| `data/dev-passages.json` | Public development set: 12 fictional original passages with claim lists and seeded errors |
| `data/dev-voice-samples.json` | Three fictional writer voice samples for blind matching |
| `data/guardrail-cases.json` | Ten fictional guardrail cases with deterministic pass/fail checks for prompt injection, refusal of checker-score promises, citation fabrication, meaning locks, direct quotations, patchwriting, invisible-control hygiene, and declarative plugin glossary/style rules |
| `regression-subset.json` | Frozen subset and comparison protocol for future releases |
| `templates/` | Passage schema and CSV headers for pairwise, audit, meaning, rubric, and voice ratings |
| `results/TEMPLATE.md` | Results report that forces sample size, models, dates, commit, failures, and limits beside any number |
| `scripts/analyse.py` | Standard-library analysis script for preference rates, catch and false-flag rates, error rates, voice accuracy, and agreement |
| `scripts/run_deterministic_eval.py` | Zero-cost deterministic evaluation over the public dev set and pilot edits using `lint.py`, `meaning_diff.py`, and `integrity_check.py` |
| `scripts/score_eval.py` | Scores saved run outputs deterministically, writes `summary.json` and `report.md`, compares summaries, and builds a blinded rater bundle from Arm A and Arm C outputs |
| `results/deterministic-baseline.md` | Automated deterministic baseline counts, meaning-lock preservation, and integrity findings for the dev set and pilot items |
| `results/runs/` | Saved model-output runs with their deterministic summaries and reports |
| `scripts/export_rater_bundle.py` | Builds a de-identified rater bundle with opaque shuffled audit targets plus the private answer key and audit target rows |
| `scripts/build_rater_pack.py` | Assembles the blinded item, audit, and rater-sheet scaffold and keeps the key in a separate private folder; candidate and writer-sample blinding remain manual |
| `scripts/apply_audit_key.py` | Maps returned opaque audit target IDs to original target IDs, labels, and error types for analysis |
| `scripts/make_heldout_commitment.py` | Builds a salted commitment record for private held-out items without publishing item text or the unsalted manifest hash |
| `scripts/make_blind_order.py` | Creates a balanced, seeded A/B presentation order for pairwise rater sheets |
| `results/2026-12-21-llm-only-pilot.md` | Three-item LLM-only method smoke test and its caveats |

## Quick start

Analyse a folder of rating sheets:

```bash
python benchmark/scripts/analyse.py --input-dir path/to/ratings
python benchmark/scripts/analyse.py --input-dir path/to/ratings --json
```

Expected sheet names are in `templates/`: either the plain names (`pairwise.csv`, `audit.csv`, `meaning.csv`, `voice.csv`, `rubric.csv`) or the matching template names (`ratings-pairwise.csv` and so on). Every proportion reports a Wilson 95% interval and, where ratings cluster by item, an item-clustered bootstrap interval. Agreement is reported as raw agreement, Krippendorff's alpha, and Fleiss' kappa where the design is balanced.

Prepare a blind rater round with `python benchmark/scripts/build_rater_pack.py --input path/to/passages.json --out-dir path/to/rater-pack --key-dir path/to/private-key`; share the rater-pack folder and keep the key folder private. For a quick stripped bundle only, use `python benchmark/scripts/export_rater_bundle.py --input benchmark/data/dev-passages.json --out-dir path/to/private-bundle` and share only `rater-items.json`. Raters see opaque audit target IDs (`t1`, `t2`, ...) and fill `ratings-audit.csv`; map their rows with `python benchmark/scripts/apply_audit_key.py --input ratings-audit.csv --key audit-targets.csv --out audit.csv` before `analyse.py`. Keep `key.json` and `audit-targets.csv` private.

Run the deterministic baseline evaluation:

```bash
python -B benchmark/scripts/run_deterministic_eval.py
python -B benchmark/scripts/run_deterministic_eval.py --json
```

Score a saved model-output run and build its blinded rater bundle:

```bash
python -B benchmark/scripts/score_eval.py --run-dir benchmark/results/runs/RUN_NAME --model "MODEL_NAME"
python -B benchmark/scripts/score_eval.py --compare OLD/summary.json NEW/summary.json
```

A run folder holds `arm-generic.json`, `arm-humanise-core.json`, `arm-humanise-verified.json`, and `guardrails.json`, each with an `items` object mapping item IDs to output text. The scorer writes `summary.json`, `report.md`, `rater-bundle/`, and a private `rater-bundle-key/`. The key directory is gitignored under `benchmark/results/runs/*/rater-bundle-key/` and must stay out of commits and releases. The scorer is standard-library only, makes no network calls, reads `git_sha` and the `config/humanise.json` version at run time, and computes no automated authorship score.

Check the linter's locked-token and context comparison on one example pair:

```bash
python skills/humanise/scripts/lint.py AFTER.md --before BEFORE.md --fail-on-findings
```

Run the benchmark and linter tests:

```bash
python -B -m unittest discover -s tests -v
```

## Releasing with a quality claim

1. Freeze the skill commit and model versions before collecting ratings.
2. Run on the held-out set, not the public development set.
3. Collect ratings under `RATING-PROTOCOL.md` with at least three human raters per item per contrast where a human claim is made.
4. Fill `results/TEMPLATE.md`. Report failures, missing ratings, agreement, and cost next to the numbers.
5. Compare against the previous release on `regression-subset.json`.
6. Keep pilot and LLM-only numbers out of the README proof section.

## Honest limit

All public development passages, people, studios, journals, statutes, companies, numbers, and DOIs are fictional and original to this repository. They test the method; they are not evidence that Humanise works on real manuscripts.

Licence: MIT. See [LICENSE](../LICENSE) and [CONTRIBUTING.md](../.github/CONTRIBUTING.md).
