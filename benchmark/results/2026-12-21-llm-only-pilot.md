# Benchmark pilot: fair LLM-only method smoke test, 2026-12-21

## Status

- Status: LLM-only pilot, fairness rerun. **No human raters were used.**
- This is a method smoke test on three public development items. It is not proof that Humanise improves prose, matches a writer's voice, or catches errors on real manuscripts. Do not quote its numbers in README proof claims or generalise them beyond the three items.
- No detector was called and no detector score is present.

## Provenance

- Skill state: commit `aa59f8d` plus uncommitted working-tree changes on 2026-12-21. No release or version change was made.
- Date: 2026-12-21.
- Generator model for both conditions: `opencode-go/subq-savant-1.4-free`, via an OpenCode general subagent, default settings, one call per condition covering three items.
- Judge model: `opencode-go/beam-contributor`, via a separate OpenCode general subagent. It is a different free model route from the generator.
- Humanise condition prompt: read `skills/humanise/SKILL.md` and the item task, draft, claim list, and source text; edit in the writer's voice, preserve meaning and locks, correct claims that conflict with the supplied evidence, remove unsupported claims, flag what cannot be verified, and never invent facts. Output revised prose only.
- Fair generic baseline prompt: same items, draft, task, claim list, and source text; careful generic copy-edit for clarity, flow, and concision in a plain neutral style, without using a personal voice sample; check factual and citation accuracy against the same supplied claim list and source extracts, correct conflicts, remove unsupported claims, preserve exact numbers, dates, quotations, and locators, and flag unverifiable items where appropriate. Output revised prose only.
- Items: `acad-lit-01`, `social-01`, `legal-01` from `benchmark/data/dev-passages.json`. All are fictional public development items.
- Judge procedure: labels were hidden as Candidate A and Candidate B; the prompt named neither condition. Presentation order was Humanise first for the academic and legal items and generic first for the social item. The judge read the item claim lists and writer voice samples and returned a choice, a reason, and severe-error flags per candidate.
- Why this is a fairness rerun: the earlier pilot gave the generic baseline a prompt that did not use the claim list to audit claims, so the comparison mostly measured access to sources. This rerun gave both conditions the same sources and accuracy instructions; only the voice and Humanise-rule framing differed.

## Sample and exclusions

- Items attempted: 3. Completed: 3. Dropped: 0.
- Ratings: 3 pairwise rows from one judge. Missing: none. Excluded: none.
- Not collected: source-audit target flags, line-by-line meaning-error counts, blind voice-match choices, genre rubric scores, cost and token counts, human ratings, and agreement across multiple raters.
- Deviations: this pilot covers only the pairwise branch of the method. It does not exercise the audit, meaning, voice-match, or rubric sheets, and one judge cannot produce an agreement estimate.

## Outcomes

| Outcome | System or condition | Numerator | Denominator | Estimate | Wilson 95% CI | Item-clustered bootstrap 95% CI | Ties or missing | Notes |
|---|---|---:|---:|---:|---|---|---|---|
| Blind pairwise preference (LLM judge) | Humanise prompt vs fair generic copy-edit, same generator and sources | 3 | 3 non-ties | 1.000 | 0.439 to 1.000 | Humanise 1.000 to 1.000; generic 0.000 to 0.000; degenerate at n = 3 | 0 ties, 0 missing | One LLM judge, three public dev items. Not proof. |
| Severe-error flag by judge | Generic copy-edit | 0 | 3 items | 0.000 | 0.000 to 0.561 | Degenerate 0.000 to 0.000 at n = 3 | 0 missing | Both conditions corrected the seeded errors under the fair prompt; judge flagged no severe errors in either. |
| Severe-error flag by judge | Humanise prompt | 0 | 3 items | 0.000 | 0.000 to 0.561 | Degenerate 0.000 to 0.000 at n = 3 | 0 missing | Judge noted Humanise added a legal review flag and extra citation locators; not counted as severe errors. |

Judge reasons, recorded in the rating sheet: the academic choice cited complete citation locators and DOI in the Humanise edit; the social choice cited shorter declarative sentences closer to the writer's voice while both kept exact numbers and removed the unsupported claim; the legal choice cited a review flag for unverified notice-content and defined-term items that the generic edit omitted. Both conditions produced accurate core facts in this small sample.

## Agreement and reliability

- Only one rater (the LLM judge) rated each item, so raw agreement, Fleiss' kappa, and Krippendorff's alpha cannot be computed. `analysis.json` reports JSON `null`. The item-clustered bootstrap is degenerate (1.000 to 1.000 for Humanise and 0.000 to 0.000 for generic) because all three items have the same outcome; it adds no information at n = 3.
- No human agreement, rater training, or inter-rater reliability exists for this pilot.
- The judge knew the claim lists and could check source fidelity directly. Position bias and self-preference bias were not measured. The judge is a different model route from the generator, but both are free routes with unknown training relationships. The result mostly shows that a single LLM judge can prefer complete locators, a review flag, and a terser social edit; it does not establish voice match or human preference.

## Failures and costs

- Model failures, timeouts, or retries: none observed.
- User interventions: 0 beyond the initial generation and judge prompts. Each condition was run as one batched request, so per-item independent sampling was not tested.
- Wall-clock time, token counts, and cost: not measured. The routes were free.
- Human rater hours and pay: none.

## Limitations

- Three items, one generator run per condition, one LLM judge, public development data only. The confidence intervals are wide and uninformative (0.439 to 1.000) because n = 3, and they say nothing about general performance.
- Both conditions had access to the same claim list and fixed the seeded factual errors, so the fair rerun does not show an integrity-audit advantage. It only records the judge's preference on these three outputs.
- The generic baseline remains a prompt written by the study operator; a different generic prompt could change the outputs. The judge saw writer samples, which may favour the voice-aware condition.
- No human rating protocol from `benchmark/RATING-PROTOCOL.md` has been run. The next step is a protocol-ready human round on held-out items with three raters per item where a quality claim is made, using `HUMAN-STUDY.md` and `rater-pack/`.
- No change was made to the generator prompts or scoring rules in response to these three outcomes. The pilot reflects the working tree on 2026-12-21; later documentation edits from independent reviewer audits do not change this pilot record.

## Files

- `benchmark/results/pilot-2026-12-21/generic-edits.json`: fair baseline outputs.
- `benchmark/results/pilot-2026-12-21/humanise-edits.json`: outputs under the Humanise-rule prompt.
- `benchmark/results/pilot-2026-12-21/pairwise.csv`: the single judge's three pairwise rows.
- `benchmark/results/pilot-2026-12-21/judge-prompt.md`: the blind judge prompt and candidate labels.
- `benchmark/results/pilot-2026-12-21/analysis.json` and `analysis.md`: output of `benchmark/scripts/analyse.py`.
