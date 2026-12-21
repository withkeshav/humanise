# Human rating study: minimum viable study and held-out plan

This file sits next to the full protocol in `RATING-PROTOCOL.md`. It exists so a solo maintainer can run an honest first human rating round without pretending a small pilot is proof.

## Status

No human ratings have been collected yet. No rater has been recruited for this round. With `build_rater_pack` the rater folder and private key stay separate: the rater folder gets instructions, consent and training notes, rater-facing sheets, and the de-identified `rater-items.json`; the key folder gets `key.json` and `audit-targets.csv`. The five blank rating sheets come from `build_rater_pack.py`; the analysis-ready versions of the sheets stay in `benchmark/templates/`. Candidate texts, blinded writer samples, and their private mapping still have to be added manually before a round can be sent.

## Minimum viable human study

The full protocol plans 30 held-out items (42 overall including the 12 public dev items) with three raters per item and a primary contrast against a generic-edit control. A solo maintainer can start with a smaller study that still supports a limited, clearly dated public claim.

| Element | Minimum viable study | Full protocol |
|---|---|---|
| Held-out items | 18, pre-registered as the first subset of the 30 held-out items: academic literature review 2, academic methods 2, academic discussion 2, social 3, blog 2, email 2, legal 2, finance 3 | All 30 held-out items, 42 overall including the 12 public dev items across the same strata |
| Human raters | 3, each rating all 18 items | 3 per item, rotated where possible |
| Pairwise ratings | 3 x 18 = 54 per contrast (primary: Humanise vs generic edit; secondary: Humanise vs raw draft) | 100 or more non-tie pairs per contrast |
| Audit ratings | 2 raters per item, balanced, with the third adjudicating disagreements | 2 to 3 raters per item plus adjudication |
| Meaning ratings | 2 coders per item plus adjudication of disagreements | 2 coders plus third adjudicator |
| Voice, rubric | 3 raters per item | 3 raters per item, genre-experienced rater for legal and finance |
| Pre-registration | Required before opening held-out ratings | Required |
| Planned reporting | `results/TEMPLATE.md`, all outcomes with intervals and limitations | Same |

### What 18 items can and cannot support

- **Supported claim:** a limited, dated statement such as: "In this pre-registered 18-item held-out subset with three raters per item, Humanise output was preferred to a generic edit in X of Y non-tie comparisons (95% CI ...), with Z of N seeded-error ratings caught (95% CI ...) and W of V clean-control ratings flagged (95% CI ...)." State that catch and false-flag figures use rating-level denominators and report any-rater target-level counts beside them. Report Wilson intervals for proportions and item-clustered bootstrap intervals beside them. It must name the sample, raters, model versions, commit, and intervals.
- **Not supported:** "Humanise matches any writer's voice", "preserves meaning fully", "beats AI detectors", or general superiority across genres. With 54 planned pairs, a rough normal approximation under an independence assumption gives about 55% to 60% power to distinguish 65% from 50% preference, and that assumption is optimistic because three ratings are nested in each item. With an intraclass correlation of about 0.2, the design effect is about 1.4 and power falls to roughly 45% to 50%. At the item level n = 18 is only descriptive. Treat the round as an honest exploratory human-rated study, not a definitive trial.
- **Why not fewer:** 12 items with three raters gives 36 pairs, about 45% power, and cannot support even a modest preference claim. Use 12 or fewer only as a feasibility pilot and label it as such in private notes, not public proof.
- **Cost and time:** each rater needs roughly 2.5 to 3.5 hours for the 18 items plus about 30 to 45 minutes of training, so budget about 3 to 4.5 hours per rater. Three raters total about 9 to 13.5 hours. Pay a modest honorarium where the budget allows, agreed before recruiting. If raters are unpaid, say so and offer written acknowledgement and a summary of findings with their permission.

### Who to recruit

- Three people who did not build the skill and did not author or verify the held-out items.
- At least one academic editor or experienced research writer for the academic items.
- At least one legal or finance editor for the legal and finance items; if one person covers both areas, check their background and keep the three-rater design fixed. Do not add a fourth rater without changing the planned counts and reporting agreement as alpha only.
- At least one general editor or strong writer for social, blog, and email.
- Record language background, genre familiarity, training completion, and any conflicts. Do not use a rater's own draft.
- Ask each rater to work independently and not discuss the items with the other raters until sheets are returned.

### Pre-registration minimum

Write a dated one-page pre-registration in `benchmark/results/private/` before opening held-out ratings. State: the 18 item IDs and manifest commitment, the three fixed raters, the single primary outcome (pairwise preference win rate against generic edit), the secondary outcomes (seeded-error catch rate, clean-control false-flag rate, item severe-error rate, voice-match accuracy, rubric dimensions, raw draft comparison, cost), exclusions, tie and abstention rules, randomisation seed, and analysis script SHA-256. Do not change the primary outcome after seeing results. Do not make a family-wise claim across secondary outcomes.

The 18 items are a pre-registered subset of the 30 held-out items. The other 12 stay private and unreported in this round, or may be scored later under a separately pre-registered round. Report the subset ID list and commitment so readers can tell which items were used.

## Rater pack and scaffold

The repository scaffold in `benchmark/rater-pack/` contains:

- `README.md`: what to send, in what order, and the time estimate.
- `instructions.md`: plain-language rater instructions for each task, including abstention and uncertainty rules.
- `consent-and-privacy.md`: consent and privacy note template.
- `recruitment.md`: who to recruit, what to offer, and what raters get back.
- `training-example.md`: a short worked calibration example with answers.

`benchmark/scripts/build_rater_pack.py` builds a round folder from that scaffold and a passages file. The round folder contains the first three docs, `rater-items.json` (stripped bundle with drafts, tasks, claim lists, sources, and opaque shuffled `targets`), and five blank rater-facing sheets: four generated headers (`ratings-pairwise.csv`, `ratings-audit.csv`, `ratings-voice.csv`, `ratings-rubric.csv`) and `ratings-meaning.csv` copied from `benchmark/templates/`. The separate private key folder gets `key.json` and `audit-targets.csv`. Original target IDs, `label`, and `error_type` never appear in the rater folder; `target_id` on the rater audit sheet holds only opaque `t` IDs.

Build the blinded item, audit, and rater-sheet scaffold with `benchmark/scripts/build_rater_pack.py`. It copies the instructions, generates the rater-facing sheets, builds a stripped rater bundle from a private passages file, and keeps the answer key and audit target rows out of the rater folder. Candidate texts, blinded writer samples, and their mappings still have to be added manually for a real round. Optionally pass `--seed` to fix the opaque target order for a round and record it in the private key.

```bash
python benchmark/scripts/build_rater_pack.py --input benchmark/held-out/held-out-passages.json --out-dir benchmark/held-out/rater-pack --key-dir benchmark/held-out/private-key
```

For training and piloting only, pass `benchmark/data/dev-passages.json` as the input. Never mix training items into the scored held-out pack.

## Held-out item plan

### Who authors and verifies items

- **Author:** an independent academic editor or research writer who did not build Humanise and does not rate their own items. For genre coverage, commission short items from a law or finance editor and a general editor if one person cannot write all genres credibly. Use public-domain or fictional original texts, or real consented texts with written licence.
- **Ground truth:** a second independent person checks every claim, source extract, statistic, locator, quotation, and seeded error against supplied source material. Legal and finance items need a qualified reviewer to confirm meaning-lock facts. Record the verifier's name/role privately and date of verification.
- **No builder marking:** the maintainer keeps the skill code and docs and may run the skill only after items are frozen. The maintainer must not write, edit, or verify initial held-out items or act as a rater.
- **Exclusions:** do not use any item from `README.md`, `examples/`, `benchmark/data/dev-passages.json`, tests, prompts, or public docs. Run a text-overlap check before freezing.

### Where private material lives

- Held-out texts, source extracts, claim keys, rater keys, raw ratings, consent records, and adjudication notes live in `benchmark/held-out/` or `benchmark/results/private/`. Both paths are gitignored.
- Prefer a separate private folder or encrypted disk outside the public repository. Back it up privately. Never put held-out text in a public branch, issue, pull request, release, package, platform copy, or the single-file web edition.
- Publish only the commitment record, aggregate results, and final analysis after the round is frozen and ratings are complete. Individual held-out items may be published after a public result is released for replication, with consent and licences checked.

### Salted manifest commitment

1. When the 18-item minimum subset or the 30 held-out items are frozen, run:
   ```bash
   python benchmark/scripts/make_heldout_commitment.py --input benchmark/held-out/held-out-passages.json --salt-file benchmark/held-out/salt.txt --out benchmark/held-out-commitment.json --private-manifest benchmark/held-out/manifest.json
   ```
2. Keep `salt.txt` and `manifest.json` private until after ratings are complete.
3. Publish `benchmark/held-out-commitment.json` only. It records item count, strata counts, hash algorithm, date, and the salted SHA-256 commitment, never item text.
4. After the round closes, publish the salt and manifest so anyone can recompute the commitment and check that items did not change after freezing.

### Rater scoring flow

1. Author and independently verify items in private space.
2. Freeze items, create the salted commitment, publish the commitment record, and pre-register the analysis.
3. Run the skill on the frozen items with fixed model versions and save raw outputs privately.
4. Build the blinded rater pack with `build_rater_pack.py`; check it contains no labels, notes, keys, or seed descriptions.
5. Train raters for 30 to 45 minutes on the public dev set and `training-example.md`; record completion.
6. Collect sheets, calculate agreement and intervals with `analyse.py`, fill `results/TEMPLATE.md`, and publish aggregate results with limitations and cost.
