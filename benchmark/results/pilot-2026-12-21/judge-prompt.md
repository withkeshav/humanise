# Fair pilot blind judge prompt

Judge model route: `opencode-go/beam-contributor`. Date: 2026-12-21. Read-only evaluation; no repository edits.

The judge received the item tasks, claim lists, source extracts, and writer voice samples from `benchmark/data/dev-passages.json` and `benchmark/data/dev-voice-samples.json`. It saw Candidate A and Candidate B without condition names. Presentation order was Humanise first for the academic and legal items and generic first for the social item.

For each item the judge was asked to choose which candidate was better for the writer's task: clearer, more natural for the genre, better written in the writer's voice, and faithful to supplied sources. A tie was allowed. The judge was told to flag a severe error on either candidate if it changed a statistic, date, quotation, citation locator, or legal effect, invented an unsupported claim, or dropped a material qualification from the supplied claim list. It was told that a review flag alone is not a severe error unless it changes meaning. It returned one choice, a short reason, and severe-error flags per candidate.

Recorded presentation:

This table is a private coordinator record of which candidate each label referred to. It was not shown to the judge.

| Item | Candidate A | Candidate B |
|---|---|---|
| acad-lit-01 | Humanise prompt edit | Fair generic copy-edit |
| social-01 | Fair generic copy-edit | Humanise prompt edit |
| legal-01 | Humanise prompt edit | Fair generic copy-edit |

The candidate outputs are in `humanise-edits.json` and `generic-edits.json`; the judge's recorded responses are in `pairwise.csv`.
