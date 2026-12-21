# Benchmark results: status and required report

Copy this file to `benchmark/results/YYYY-MM-DD-short-name.md` and fill every section. Leave a section as "not measured" when it was not measured. A headline number never travels without the fields below.

## Status

- Status: protocol-ready / LLM-only pilot / human-rated pilot / human-rated study.
- Human raters used: yes or no.
- If yes: number, recruitment, training, pay, blinding, and platform.
- If no: state plainly that these are pilot signals, not proof, and keep them out of README proof claims.

## Provenance and pre-registration

- Skill commit: exact commit hash and working-tree state.
- Dataset file SHA-256 and held-out salted commitment (the unsalted manifest hash is published only after ratings close).
- Analysis script version and SHA-256 (`benchmark/scripts/analyse.py`).
- Pre-registration URL or file path, date written, and any deviations.
- Date range: start and end dates for runs and ratings.
- Editor model and version: name, provider, temperature, prompts, seeds.
- Baseline and control models: name, version, provider, identical inputs.
- Judge models, if any: name, version, family, order randomisation, tie handling, and validation against human ratings.
- Randomisation seed and option presentation order.
- Language variants and genres covered.

## Sample and exclusions

- Items attempted, completed, dropped, and why.
- Ratings attempted, completed, invalid rows, missing, and exclusions.
- Deviations from the pre-specified protocol.
- Adjudications performed and who resolved them.

## Outcomes

Report numerator, denominator, rate or mean, Wilson 95% confidence interval, item-clustered bootstrap 95% confidence interval, tie or abstention rate, and missing count for every outcome. Report catch rate and false-flag rate separately. Report severe errors separately from minor and major errors. Include raw draft and generic-edit control rows for every comparison, not only the best contrast.

| Outcome | System or condition | Numerator | Denominator | Estimate | Wilson 95% CI | Item-clustered bootstrap 95% CI | Ties, abstentions, or missing | Notes |
|---|---|---|---|---|---|---|---|---|
| Blind pairwise preference | Humanise vs raw AI draft | | | | | | | |
| Blind pairwise preference | Humanise vs generic edit control | | | | | | | |
| Source-error catch rate | Humanise | | | | | | | |
| Clean-control false-flag rate | Humanise | | | | | | | |
| Total meaning errors per 1,000 words | Humanise | | | | | | | |
| Non-severe meaning errors per 1,000 words | Humanise | | | | | | | |
| Item severe-error rate | Humanise | | | | | | | |
| Voice-match accuracy (abstain wrong) | Humanise | | | | | | | Chance level: state 1/N per voice design. |
| Voice-match accuracy (abstain excluded) | Humanise | | | | | | | |
| Rubric mean per dimension | Humanise | | | | | | | List each dimension separately. |

### Position-order and blinding checks

- First-position win counts for each contrast and the tested or observed difference.
- Whether raters guessed the system better than chance.
- Any imbalance and how it was handled.

## Agreement and reliability

- Rater count per item for each task.
- Raw agreement, Fleiss kappa where balanced, and Krippendorff alpha with 95% interval for pairwise choice, audit flags, voice choice, and each rubric dimension.
- Any dimension or item below the pre-declared threshold and how it was handled. Do not pool low-agreement items silently.
- Judge-human agreement if an LLM judge was used as a secondary signal.

## Failures and costs

- Model failures, timeouts, truncations, refusals, and retried runs.
- User interventions per item, counted and described.
- Wall-clock time and token or API cost where known.
- Rater hours and pay.

## Limitations

- What the sample cannot support.
- Differences between the pilot and the planned full dataset.
- Known leakage or contamination risks.
- Any change to the skill, prompt, or rubric made after seeing results.

## Files

- Inputs, outputs, rater bundle, key, rating sheets, analysis JSON, and analysis Markdown.
- Link each claim in this report to a file and line.
