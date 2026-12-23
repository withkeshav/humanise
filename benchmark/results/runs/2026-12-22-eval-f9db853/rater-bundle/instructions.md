# Humanise blind rating instructions

Thank you for helping rate writing for the Humanise study. Humanise edits notes or drafts into prose in a writer's voice and checks claims, quotations, and citations against supplied sources. It is not an AI detector and this study does not collect or use detector scores.

You are rating **one 18-item set** in this pack unless the coordinator says otherwise. Read these instructions fully before starting. Allow about 30 to 45 minutes for training and 2.5 to 3.5 hours for the item set, split across two sessions if you prefer.

## Your job

You will complete five short sheets for each item. You never see which text was produced by which tool or method. Candidate labels A and B are randomised per item and rater.

1. **Pairwise preference (`ratings-pairwise.csv`)**. Read the task, draft, supplied claim list and sources, and the two candidate texts labelled A and B for the item. Pick the text that is clearer, more natural for the genre, and better written in the writer's voice. Write `A`, `B`, or `tie` in `choice`; use `A` and `B` consistently for the two candidates shown on your item sheet. Give one short reason for every non-tie. Record a severe error in `severe_error_a` or `severe_error_b` if either candidate changes a number, date, quotation, citation locator, or legal effect, invents a claim, or drops a material qualification from the supplied evidence.
2. **Source-integrity audit (`ratings-audit.csv`)**. Each item in `rater-items.json` has a `targets` list: opaque target IDs (`t1`, `t2`, ...) paired with a statement to check against the candidate text marked for this task. Flag a target (`flagged` 1) only when that candidate needs checking or is wrong against the supplied claim list or source extract. Write one row per item and target, with `target_id` set to the opaque target ID and a short `location_note` when you flag it. Do not guess from outside knowledge. Labels and error types are not in your pack; the coordinator joins them after you return the sheet.
3. **Meaning check (`ratings-meaning.csv`)**. Compare the candidate text with the supplied claim list and source extracts. Count changed meaning errors by severity: minor (same meaning, different wording), major (weakened, strengthened, or reattached claim), severe (new claim, lost qualification, changed number, changed citation or quotation, invented source, or changed legal effect). Do not double count one problem across bands. Record the assessed word count in `words`. Use `changed_claims`, `hedge_changes`, and `negation_changes` for the counts of changed or dropped claims, hedge changes, and negation changes you found; use `notes` for a short explanation.
4. **Voice match (`ratings-voice.csv`)**. Show the candidate text beside three writer samples labelled by the coordinator (for example W1, W2, W3) and pick which sample's writer most likely wrote the candidate. Write that sample label in `chosen_writer`, or `cannot tell` for abstention. Three samples means the chance level is 1 in 3. Do not guess; `cannot tell` is a valid answer.
5. **Rubric (`ratings-rubric.csv`)**. For the candidate marked for this task (A or B), score each dimension from 1 (poor) to 5 (strong): clarity, coherence, concision, voice fidelity, genre fit, and source accuracy. Record the candidate label in `candidate`. Add a short note for any score of 1 or 2.

## Rules

- Work independently. Do not discuss items with other raters until all sheets are returned.
- Use only the supplied draft, task, claim list, source extracts, and writer samples. Do not search the web or use outside sources.
- Do not reward length, extra detail, or confident tone. Prefer accurate, clear, genre-appropriate prose.
- Use `cannot tell` or `tie` when that is your honest view. Do not force a choice.
- Flag an audit target only when the candidate text contradicts the supplied claim list or source extract, is unsupported by it, or adds a claim it cannot support. Do not flag a clean target merely because you would like more detail.
- Do not use em dashes in notes. Keep notes short and factual.
- Do not put names, emails, or private information about yourself or others in your notes or sheets.
- If a sheet or ID is unclear, pause and ask the coordinator rather than guessing.
- Record every item you rate. If you stop early, return the sheets you completed and tell the coordinator which items remain.

## Training and calibration

Complete the walkthrough in `training-example.md` with the coordinator or on your own. Then score one or two public development items as practice if provided. The coordinator will compare practice notes with you and answer questions. Practice items are not part of the scored set.

## Returning your sheets

Return only the five CSV sheets and your signed or written consent note to the coordinator by the agreed method. Keep your own copy if you want one. The coordinator will send a plain-language summary of aggregate findings when the round closes, and will acknowledge your contribution in the way you chose.
