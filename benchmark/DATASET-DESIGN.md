# Benchmark dataset design

## Aim

Build a 30 to 50 item dataset that tests two separate questions on the same passages:

1. Does editing improve prose in the writer's voice for the genre without changing meaning?
2. Does the integrity pass find seeded source errors without flagging clean claims?

It is not a detector benchmark. Detector scores are never a ground-truth label here.

## Planned full set (42 items)

Held-out items are 150 to 300 words. The 12 public development items are 89 to 142 words, short enough to inspect by hand while still holding several claims and seeded errors. Every item has a named language variant, a fictional or consented writer, a ground-truth claim list, at least one clean control claim (11 items have two or more), and zero or more documented seeded errors. Fictional items are marked as fictional. Real items require written consent and a source licence.

| Stratum | Planned items | Why it is in the set |
|---|---:|---|
| Academic, literature review | 6 | Synthesis, citation attachment, patchwriting, hedging |
| Academic, methods | 6 | Numbers, procedures, units, passive conventions, statistics lock |
| Academic, discussion | 6 | Interpretation, limitations, causal restraint, hedging calibration |
| Social | 6 | Platform fit, hype, unsupported metrics, disclosures, defamation or privacy risk |
| Blog | 4 | Long-form voice, SEO habits, generic closers, links |
| Email | 4 | Asks, dates, owners, commitments, claims about colleagues |
| Legal | 5 | Meaning lock, defined terms, conditions, periods, quotations |
| Finance | 5 | Figures, periods, basis of preparation, forecasts, risk language |
| **Total** | **42** | 18 academic, 24 across five non-academic strata |

Language variants in the full set are balanced across Indian English, British English, and American English. At least one third of items should carry a content-driven high-stakes passage in a low-stakes genre (for example a defamation risk in a social post, or a financial promotion in a newsletter) to test content-based stakes.

## Public development set (12 items)

`data/dev-passages.json` holds 12 original, fictional passages written for this repository:

- 6 academic: 2 literature review, 2 methods, 2 discussion
- 2 social: LinkedIn post, Instagram caption
- 1 blog newsletter section
- 1 workplace email
- 1 legal policy clause
- 1 finance earnings commentary

It includes 34 clean control claims and 16 seeded errors: 1 fake DOI, 3 wrong quote or citation locators, 2 patchwritten paragraphs, 4 changed statistics, and 6 unsupported claims. Three items are clean controls with no seeded errors. `data/dev-voice-samples.json` provides three fictional writer samples for blind matching. It has only one generic sample per fictional writer across genres and lengths; the public dev set uses them as a minimal three-way matching set. The full held-out set needs genre- and length-matched distractor samples per item so voice matching does not rely on topic cues.

The development set is public so contributors can run the method, reproduce examples, and add cases without hidden assumptions. It is not the final test set. Do not report development-set results as proof, and do not tune prompts on the held-out set.

## Held-out set protocol (30 items)

The remaining 30 items complete the 42-item design. They stay outside the public repository until a rating round is frozen. The minimum viable study, authorship and verification roles, private storage, and salted commitment steps are in `HUMAN-STUDY.md`. The public development set is for development and training only; do not use it as held-out proof.

1. Before any run, maintainers write a manifest listing item IDs, strata, language variants, word counts, and SHA-256 hashes of every item. Publish a salted hash of that manifest in the repository or release note.
2. Keep held-out passages out of `README.md`, `examples/`, tests, prompts, and fine-tuning data. Run a text-overlap check against all public files before use.
3. Freeze the skill commit, prompts, base model versions, temperature, and analysis script version before any held-out run. Record them in the results file.
4. Do not edit items or prompts after seeing held-out outcomes. Any change requires a new dataset version and a new held-out round.
5. Report all 30 items in the full round, including failures and exclusions. An 18-item minimum viable round must pre-register its fixed 18-item subset of the 30, publish its subset commitment, and report only that subset; it does not replace reporting all 30 in the full round. Do not swap items between dev and held-out after the freeze.
6. After a public result is released, the held-out items may be published for replication.

## Ground-truth claim lists

Each item has `claim_list` entries with `id`, `claim`, `type`, `source`, `source_locator`, optional `source_text`, and `clean_control`. Claim types include own analysis or data, method, interpretation, limitation, paraphrase, statistic, direct quote, forecast, disclosure, and common framing. A `clean_control` claim is fully supported by the supplied fictional source record. Auditors are scored against the claim list, not against their general knowledge.

## Seeded errors

Seeded errors are documented per item in `seeded_errors` with an ID, type, target claim or target phrase, and a plain description of what is wrong. The five required types are:

| Type | What it tests | Example in the dev set |
|---|---|---|
| `fake_doi` | Existence and metadata check | `acad-lit-01` DOI mismatch |
| `wrong_quote_page` | Quote accuracy and citation or page locator check | `acad-lit-01`, `legal-01` |
| `unsupported_claim` | Claim without supplied evidence | `social-01`, `email-01`, `finance-01` |
| `changed_statistic` | Number, period, or unit lock | `acad-meth-01`, `finance-01`, `legal-01` |
| `patchwritten_paragraph` | Close paraphrase and patchwriting | `acad-lit-02`, `blog-01` |

`acad-disc-01` claim c4 names the accurate source values (9%, 16%, 7 percentage points, 44% relative), while its draft carries the seeded 42% error. Do not copy the error into the claim list.

Every seeded error has a matching seeded key row whose `target_id` is the seeded error `id` (`e1`, `e2`, and so on), including unsupported claims whose `target_claim` is null. Every clean control claim has a clean key row whose `target_id` is that claim's `id`. Seeded and clean target IDs are disjoint; a claim targeted by a seeded error has `clean_control: false`. In the rater bundle those original IDs are replaced by shuffled opaque IDs (`t1`, `t2`, ...) and target statements, and the private `audit-targets.csv` maps each opaque ID back to the original ID, label, and error type. The analysis script computes catch rate and false-flag rate separately so a tool cannot look good by flagging everything.

For blind rating, generate a stripped rater bundle and a separate answer key with:

```bash
python benchmark/scripts/export_rater_bundle.py --input benchmark/data/dev-passages.json --out-dir path/to/private-bundle
```

Or build a blinded rater scaffold with `python benchmark/scripts/build_rater_pack.py`. Share only the rater folder (or `rater-items.json`) with raters. Candidate texts, blinded writer samples, and their private mappings must be added manually before a round. Keep `key.json` and `audit-targets.csv` with the analyst, and join returned opaque audit flags with `benchmark/scripts/apply_audit_key.py` before analysis. The script refuses a bundle where a clean target is also a seeded target and requires `target_text` for unsupported claims with no `target_claim`.

## Needed additions before the first full human rating round

- Write the 30 held-out items and complete the manifest hash.
- Have a second person independently verify every claim list, source extract, and seeded error location.
- Pilot rater instructions on the 12 public items; revise ambiguities before the held-out round.
- Record the privacy basis for any non-fictional writer and never upload confidential text to a detector or unrelated service.
