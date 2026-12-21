# Blind rating protocol

This protocol is for the full human rating round. For the smallest study that still supports an honest limited public claim, the rater pack, and the held-out item plan, see `HUMAN-STUDY.md`.

This protocol is for human raters. LLM judges are allowed only as a secondary signal with the limits in the last section.

## Before rating starts

- Freeze the skill commit, base model and version, prompts, temperature, seeds, date, and item manifest. Do not change them mid-round.
- Build the blinded item, audit, and rater-sheet scaffold with `benchmark/scripts/build_rater_pack.py`. Each item gets opaque shuffled target IDs for the audit sheet; the original target IDs, labels, error types, key, and notes stay in the private folder. After raters return `ratings-audit.csv`, map it with `python benchmark/scripts/apply_audit_key.py` before `analyse.py`. Never show `clean_control`, `seeded_errors`, `description`, original target IDs, or notes to raters.
- Remove system names, writer IDs, and provenance from every candidate and sample bundle. Give each candidate a random label such as A or B and keep the label-to-system, label-to-writer, and sample-label mappings in the private key. The rater-facing sheets in `build_rater_pack.py` use opaque labels; translate returned sheets to the analysis-ready `benchmark/templates/` schemas before running `analyse.py`.
- Shuffle presentation order per item and rater with a recorded seed. Balance left and right positions across items and report the randomisation seed. `benchmark/scripts/make_blind_order.py` generates a balanced A/B order table; keep it with the private key.
- Train raters on the public development set with worked examples. Record training materials and completion checks.
- Keep writer identity hidden in voice-match tasks. Give raters the writer samples and the candidate outputs as separate bundles.
- Do not let anyone who built the skill be the only rater. Do not let an author rate their own draft in the blind tasks.

## Rater counts and assignment

| Task | Raters per item | Notes |
|---|---|---|
| Blind pairwise preference | 3 human raters | At least one genre-experienced rater; legal or finance pairs need qualified review |
| Genre and voice rubric | 3 human raters | At least one genre rater per item |
| Blind voice match | 3 human raters | Distractors matched in genre and length in the full set |
| Source-integrity audit | 2 human raters, or 3 where affordable | Raters see opaque shuffled target IDs; labels and error types are joined after return |
| Meaning-error coding | 2 coders plus a third adjudicator | Severe-error item counts are confirmed by adjudication |

- Rotate raters across items where possible. Do not use a single rater for an entire contrast.
- Record rater background, language, genre familiarity, training, and pay.
- Adjudicate disagreements for every task: a third rater resolves disagreements without seeing system labels; record the adjudicator and the resolution rule.

## Pre-registration and analysis plan

Write and date a short pre-registration before collecting or opening held-out ratings:

- **Primary outcome:** Humanise pairwise preference win rate against the generic-edit control.
- **Secondary outcomes:** seeded-error catch rate, clean-control false-flag rate, item severe-error rate, voice-match accuracy, tie rate, rubric dimensions, raw draft comparison, cost, and user interventions.

Do not treat secondary outcomes as family-wise confirmatory claims without pre-specified correction.
- Sample size and power: use the planned item and rater counts. As a rough normal approximation, about 50 non-tie pairs has around 55% to 60% power to distinguish 65% from 50% preference, and about 100 non-tie pairs has around 85%. This approximation is for planning only and is not a finding from Jourdan et al. (2025) or Donner and Rotondi (2010), which address different questions.
- Specify how missing rows, invalid rows, abstentions, ties, and adjudications are handled before seeing results.
- Report every pre-specified outcome with its interval. Treat other comparisons as exploratory and say so; do not run uncorrected multiplicity claims.
- Check position order (first versus second) and blinding after the round and report any imbalance.
- Pre-register the primary contrast (Humanise versus generic edit, not only versus the raw draft). A win over the raw draft shows only that editing helps.

## Task sheets

Templates are in `templates/`. The analysis script accepts either the plain names (`pairwise.csv`, `audit.csv`, `meaning.csv`, `voice.csv`, `rubric.csv`) or the template names (`ratings-pairwise.csv`, `ratings-audit.csv`, `ratings-meaning.csv`, `ratings-voice.csv`, `ratings-rubric.csv`).

- `ratings-pairwise.csv`: analysis-ready schema is `item_id,rater_id,system_x,system_y,presentation_order,choice,reason,severe_error_x,severe_error_y`. `choice` is `x`, `y`, or `tie`, naming `system_x` or `system_y` directly. Raters instead receive the rater-facing sheet `item_id,rater_id,choice,reason,severe_error_a,severe_error_b` with opaque labels A and B; the coordinator translates A/B choices and flags to the analysis-ready systems using the private per-item, per-rater mapping before running `analyse.py`. Never put system names on a rater sheet. `presentation_order` records display order and never inverts the choice. Invalid choices are counted and skipped in analysis.
- `ratings-audit.csv`: `item_id,rater_id,target_id,flagged,location_note` for raters, using the opaque target IDs in `rater-items.json`. Audit and meaning sheets apply to one designated candidate per item (normally the Humanise-rule output) and have no candidate or system column. If you audit another condition, use a separate labelled sheet and do not pool it by accident. Before analysis, join `ratings-audit.csv` to the private `audit-targets.csv` with `python benchmark/scripts/apply_audit_key.py --input ratings-audit.csv --key audit-targets.csv --out audit.csv` to add the original target ID, label, and error type. The mapped `audit.csv` has columns `item_id,rater_id,target_id,label,error_type,flagged,location_note`. Raters never see labels, error types, or seeded-error descriptions.
- `ratings-meaning.csv`: `item_id,rater_id,errors_minor,errors_major,severe_errors,words,changed_claims,hedge_changes,negation_changes,notes`. `words` is the assessed word count; `changed_claims`, `hedge_changes`, and `negation_changes` are counts of those changes; `notes` is a short explanation. Code the designated candidate against the supplied claim list.
- `ratings-voice.csv`: analysis-ready schema is `item_id,rater_id,system,chosen_writer,correct_writer,confidence,notes`. Raters receive only `item_id,rater_id,chosen_writer,confidence,notes`, with candidate and writer samples hidden behind opaque labels and no `system` or `correct_writer` truth. The coordinator holds the sample-label and true-writer mapping in the private key and fills `system` and `correct_writer` before analysis. Show three or more writer samples in random order. Use `cannot tell` for abstention rather than leaving the field blank.
- `ratings-rubric.csv`: analysis-ready schema is `item_id,rater_id,system,dimension,score,notes`. Raters receive `item_id,rater_id,candidate,dimension,score,notes` with the opaque candidate label; the coordinator maps `candidate` to `system` before analysis. Score 1 to 5 for each genre rubric dimension.

Raters see draft, task, claim list, source extracts, and opaque shuffled `targets`, never labels, error types, seeded-error descriptions, writer IDs, or original target IDs. Rater-facing sheets use opaque labels: candidate A/B for pairwise and rubric, sample labels for voice matching, and opaque `t` IDs for audit. Before running `analyse.py`, translate returned sheets into the analysis-ready `benchmark/templates/` schemas using the private mapping. Candidate and sample mapping is manual coordinator work in this release; record the mapping and seed privately.

## Blind pairwise preference

1. Primary contrast: show the Humanise-rule candidate and the generic-edit control candidate, blinded as A and B with randomised order and a recorded seed, and balanced left and right positions.
2. Ask: "Which text is clearer, more natural for this genre, and better written in the writer's voice? Choose A, B, or About the same." Do not ask which sounds more human.
3. Record whether either text introduces a severe error (changed meaning, changed number, unsupported claim, broken legal effect).
4. Secondary contrast: compare Humanise against the raw AI draft using the same blinded procedure.

## Meaning preservation

Use a line-by-line claim inventory against the supplied claim list and source extracts. Code each error in exactly one severity band:

- **Minor:** wording or structure changes with the same proposition, qualification, and strength.
- **Major:** a claim is weakened, strengthened, reattached, or reordered in a way that changes emphasis but not the core proposition or evidence.
- **Severe:** a new claim, lost qualification, changed number, unit, date, citation, quotation, or legal effect, or an invented source.
- Mark every changed or dropped proposition, qualifier, hedge, negation, modal, number, unit, date, citation, or quote.
- Run `lint.py AFTER --before BEFORE --json` and record locked-token changes and context changes alongside human coding. Do not treat the script as a substitute for reading.
- Report total errors per 1,000 words (minor, major, and severe together), non-severe errors per 1,000 words, and severe-error count.
- Item-level severe-error rates count an item when any rater flags a severe error; confirm the item count by adjudication before treating it as a final outcome.

## Source-integrity audit

The audit and meaning tasks assess one designated candidate per item, normally the Humanise-rule edit. Do not tell the rater which method produced it.

1. Give the auditor the stripped rater bundle: candidate output, task, claim list and sources without labels, and the opaque `targets` list for the item.
2. Ask them to check each target statement against the candidate output and claim list, flagging a target when the output is wrong or needs checking and recording a short location note for every flag. Clean targets count as false flags if flagged.
3. Do not reveal seeded-error labels, error types, or descriptions until all ratings are returned. After return, map opaque target IDs with `benchmark/scripts/apply_audit_key.py` before running `analyse.py`.
4. Report catch rate on seeded errors and false-flag rate on clean controls separately, with denominators and Wilson intervals. Report catch rate by error type. A clean-control false-flag rate belongs next to every catch rate.

## Voice match

- Each item is written for a named writer with a held-out sample. Add at least two distractor writer samples of similar genre and length. The public dev set has only one sample per each of three writers and is therefore a minimal three-way matching set, not a genre-matched design.
- Show the output and the writer samples with labels randomised per rater.
- Ask which sample's writer is most likely the author of the output, with a `cannot tell` option.
- Treat `cannot tell` as abstention. Report the abstention rate, accuracy when abstentions count as wrong, and accuracy with abstentions excluded. Do not silently drop abstentions.
- Report chance level: 1 in 3 when three writer samples are shown. Beat a generic-edit control before claiming the edit carries the writer's voice instead of merely sounding human.

## Genre fitness rubric

Score 1 to 5 per dimension. Suggested dimensions: clarity, coherence, concision, voice fidelity, genre fit, and source accuracy. Add genre rules:

- **Academic:** section conventions respected, hedging matches evidence, citation function clear, methods numbers unchanged.
- **Legal and finance:** meaning lock respected, defined terms, periods, figures, forecasts, risk factors, and disclaimers unchanged.
- **Social:** platform fit, no engagement bait, disclosures and permission flags intact.
- **Email:** ask, owner, date, thread position, and recipient set intact.
- **Blog and copy:** point clear, claims supported, title and headings accurate.

## Agreement and reporting

- Use Krippendorff's alpha for categorical choices and interval alpha for rubric scores; use Fleiss' kappa when every item has the same number of raters. Report raw agreement (the mean share of ratings in each item's modal category) as well. The analysis script computes all three.
- Treat alpha of 0.800 or above as acceptable and 0.667 to 0.800 as exploratory, following Krippendorff's guidance as summarised by Hayes and Krippendorff (2007). Do not pool dimensions below 0.667; report them and investigate.
- Report Wilson 95% intervals for proportions and item-clustered bootstrap intervals (2,000 resamples, fixed seed recorded) beside them. Do not pretend ratings are independent when three raters scored the same item.
- Report sample size, rater count, and power limits. About 100 non-tie pairs is a reasonable minimum for a headline preference claim; 50 is exploratory. Pairs within an item are nested, so an independence-based power estimate is optimistic; report that assumption and do not treat 54 pairs as a well-powered confirmatory test.
- Use `results/TEMPLATE.md` and fill every section. Pilot numbers stay labelled pilot and LLM-only.

## LLM judges as a secondary signal only

- Use an LLM judge only after human ratings exist to validate it, or label the exercise an LLM-only pilot and never quote it as proof.
- Where avoidable, the judge must not come from the same model family as the generator or editor. Record judge name, version, and family.
- Randomise option order, allow ties, and report position effects. Validate judge agreement against human ratings and report it.
- Do not use a judge's score as a substitute for claim-list checks, source checks, or human severe-error coding.
- See `evidence-base.md` for the supporting studies and their limits.
