# Humanise rater pack guide

This folder is a protocol-ready scaffold for a blind human rating round, not a send-ready pack until the coordinator adds blinded candidate texts, blinded writer samples, and their private mapping. It contains no held-out items and no human ratings. Build the item and audit part of a round with `benchmark/scripts/build_rater_pack.py`.

## What to send

Send raters only the generated blinded folder from `build_rater_pack.py`. It contains:

1. `instructions.md` from this folder.
2. `consent-and-privacy.md` from this folder, adapted with the coordinator name and contact before sending.
3. `training-example.md` from this folder, plus optional blinded public dev items for calibration.
4. `rater-items.json`: the stripped rater bundle with drafts, tasks, claim lists, sources, and opaque shuffled `targets` for the audit sheet, and no labels, seed notes, clean-control flags, writer IDs, or original target IDs.
5. Five blank rater-facing CSV sheets: `ratings-pairwise.csv`, `ratings-audit.csv`, `ratings-meaning.csv`, `ratings-voice.csv`, `ratings-rubric.csv`. `benchmark/templates/` keeps the analysis-ready versions.

Do not send `key.json`, `audit-targets.csv`, this README, the held-out manifest, or the raw passages file. Keep those in the coordinator's private folder. Candidate texts, blinded writer samples, and the A/B and sample-label mappings are not produced by `build_rater_pack.py`; add them manually and keep the mapping private until raters return their sheets.

## Time estimate per rater

- Training and calibration: 30 to 45 minutes.
- 18-item minimum viable study: about 2.5 to 3.5 hours across two sessions, plus short breaks.
- Each item takes roughly 8 to 12 minutes when all five sheets are completed, with legal and finance items usually taking longer.
- Twelve or fewer items are for feasibility practice only and should not be sent as a public-claim study.

## What raters get

- A 30 to 45 minute training walkthrough and a written instruction pack.
- A modest honorarium if the study budget allows, agreed in writing before work starts.
- Written acknowledgement in the results report and public summary with their permission, including the name or pseudonym they choose.
- A short plain-language summary of aggregate findings after the round closes, if they want it.
- Their own completed sheets or a copy of their data on request.

If no budget exists, say upfront that the work is unpaid, offer acknowledgement and findings only, and never imply payment that is not available.

## Coordinator checklist before sending

- [ ] Confirm the study is pre-registered and the held-out commitment is published or ready to publish.
- [ ] Confirm all items were written and verified by people other than the skill builder.
- [ ] Fill coordinator name, contact, pay or no-pay statement, deadline, and return method in the consent note.
- [ ] Generate the rater folder with `build_rater_pack.py` and confirm it holds no `key.json` or `audit-targets.csv`.
- [ ] Add blinded candidate texts and blinded writer samples with a private mapping; shuffle and label candidates as A and B using `benchmark/scripts/make_blind_order.py --items ... --raters ... --seed ... --out order.csv`, and record the mapping and seed privately.
- [ ] Search `rater-items.json` for `clean_control`, `seeded_errors`, `description`, `rater_target_id`, `writer_id`, and `private_note`; they must not appear. The `notes` column on rating sheets is expected.
- [ ] Send training material separately from the scored pack so raters can practise on the public dev set.
- [ ] Collect sheets, check for blank or invalid rows, and run `analyse.py` on a private working copy.
