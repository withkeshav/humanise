# Integrity audit

Use this reference when drafting from sources, checking a draft, or producing the full protocol output.

Two different problems, checked separately:

- A sentence can be fully human-written and still be plagiarised.
- A sentence can be fully original and still read as machine-made.

Style edits live in `patterns.md`. This file covers the first problem: attribution, quotes, and real sources.

---

## 1. The placeholder conventions

Never fill a gap with a guess. Use these two marker families, adapting the detail text after the colon when needed:

| Marker | When to use | Example |
|---|---|---|
| `[CITATION NEEDED: what is missing]` | A fact, number, definition, or claim needs a source, and the source is not in the inputs | `[CITATION NEEDED: share of MSMEs using generative AI in India]` |
| `[UNVERIFIED: check DOI or URL]` | A reference appears in the inputs but you could not confirm it exists or match its details | `[UNVERIFIED: check DOI or URL]` |

Notes:

- Keep the marker in the revised text so the writer cannot miss it. Then list every marker under Questions or Needs your input.
- Do not delete a claim just because it lacks a source, unless it is filler. Keep the claim and flag it, or ask the writer whether to cut it.
- Never put a citation, author, year, journal, DOI, or URL in the text or manifest that is not in the user's inputs or a source you actually opened and verified.
- If a reference is real but its metadata is incomplete, mark the missing part: `[UNVERIFIED: check page numbers]`.

---

## 2. Categories A to H

Classify each sentence or idea in the audit table.

| Category | Name | Definition | What to do |
|---|---|---|---|
| A | Own analysis or data | The writer's own argument, interpretation, findings, or data | No citation. Mark the shift from a source to the writer's own view when it is not obvious ("My reading of this is..."). If the idea actually came from a source, it is not A. |
| B | Common knowledge | Facts widely known in the field and not tied to one study | No citation. If unsure whether a reader would accept it without a source, cite. |
| C | Paraphrase | Someone else's idea expressed in the writer's own words | Change both sentence structure and vocabulary, not just synonyms. Cite even though the words are the writer's. |
| D | Summary | Someone else's argument condensed | Cite. Keep every qualification that changes the meaning ("only in large firms", "in the short term", "among first-year students"). |
| E | Synthesis | Two or more sources combined to make the writer's point | Cite every source used. Make clear which source supports which part. |
| F | Direct quote | Exact wording from a source | Double quotation marks, citation, and page number (Author, Year, p. X). Quotes of 40+ words become an indented block quote. Frame with the writer's words before and analysis after. |
| G | Close paraphrase (patchwriting) | Wording or structure too close to the source | Quote it properly, or rewrite from understanding and cite. See the test below. |
| H | Unsupported claim | A fact, number, or claim with no source in the inputs | Do not guess a source. Write `[CITATION NEEDED: what is missing]`, or ask. |

### Marking the switch from source to writer

When a paragraph moves from what a source says to what the writer thinks, make the ownership clear. Examples: "My reading of this is...", "The data in Section 4 point the other way.", "I expected cost to be the barrier." Do not let a source's idea sit in a sentence of pure writerly confidence with no citation.

---

## 3. The close-paraphrase test (category G)

**Test:** Wording is too close if any of these is true:

1. A distinctive phrase of **3 or more words** is copied from the source.
2. A run of **6 or more ordinary words** in the same order is copied.
3. The sentence keeps the source's **skeleton** and only swaps words for synonyms.

Either quote the copied part properly (double quotation marks, citation, page) or rewrite the idea from understanding and cite the source.

**Example (source: "Shifting the start of the school day to 8:30 a.m. modestly improved attendance among secondary students in the district, an effect that was concentrated in the winter months.")**

- Patchwriting (not acceptable, even with a citation): "Delaying the school start time to 8:30 a.m. slightly raised attendance among district secondary students, with the effect concentrated in winter."
- Proper paraphrase: "One study found that shifting the start of the school day to 8:30 a.m. had a small effect on attendance, mostly during winter." (Then cite it. If a distinctive phrase of 3+ words or 6+ ordinary words in order comes from the source, quote it or recast.)
- Direct quote: "Shifting the start of the school day to 8:30 a.m. modestly improved attendance among secondary students in the district" (Author, Year, p. X).

**Procedure when rewriting:**

1. Read and understand the source passage.
2. Look away from the source. Write the point in the writer's own words from their notes.
3. Compare the new sentence with the source word by word.
4. If categories 1 to 3 still apply, quote the copied phrase or rewrite again. Then cite.

---

## 4. Citation and reference checks

Run every applicable check on every passage:

- **Bidirectional match:** every in-text citation has a reference entry; every reference entry is cited at least once in the text.
- **Citation function:** check that each cited source supports, contrasts with, or only mentions the claim. A citation that does not support the sentence needs a flag or a better source.
- **Claim strength:** keep hedging and certainty exactly. Do not upgrade or downgrade verbs such as suggests, indicates, shows, or demonstrates for style.
- **Statistics:** keep sample sizes, p values, confidence intervals, effect sizes, units, and rounding exactly as supplied; flag unclear figures instead of rescaling or re-rounding.
- **Existence:** every reference really exists. Confirm it from the user's inputs or a source you actually opened. Otherwise mark `[UNVERIFIED: check DOI or URL]`. Never fabricate authors, years, titles, journals, volume or issue numbers, pages, or DOIs.
- **Style consistency:** follow the requested style (default APA 7th). Apply it consistently in text and in the reference list.
- **DOIs:** include DOIs where the source provides them.
- **Secondary citations:** a source quoted in another source is marked as such ("as cited in Author, Year"). Do not present it as if the writer read the original.
- **Double quotation marks:** direct quotes use double quotation marks, not single, inside the writer's text. Keep the quoted words and punctuation exactly as they appear in the source.
- **Block quotes:** 40+ word quotes are indented block quotes. In the revised text, mark them as block quotes (for example a Markdown blockquote) and note that they must be indented in the final .docx.
- **Sandwich:** one line of the writer's framing before a quote, analysis after. Do not leave a quote to speak for itself.
- **Self-plagiarism:** the writer's own previously published or submitted work is cited like anyone else's.
- **Tables and figures:** tables, figures, and adapted models carry a "Source:" or "Adapted from" note.
- **Contested claims:** a claim resting on one study or a contested finding is hedged ("one study suggests", "the evidence is mixed").
- **Reference heading:** use "References" as the heading for the list if the writer controls it, spelled in full, so Turnitin's bibliography filter can find it.

### Quote and citation mechanics in Turnitin-style similarity checks

Settings are controlled by the instructor or institution and vary by product. The points below are the defaults described in Turnitin's own guidance, and they explain why the formatting rules matter. Do not present them to the user as a way to beat the system; they are reasons to format quotations and references properly.

- Quoted text is excluded by the similarity filter only when it is marked with supported quotation marks. Straight double quotation marks are the safe default. Some Turnitin guides list straight single quotation marks as unsupported; newer filter guides list them as supported. Use double quotation marks and avoid the ambiguity.
- Indented block quotes are excluded when the original file is .doc or .docx.
- Everything after a heading such as References, Bibliography, or Works Cited is excluded **if** the instructor turns the bibliography filter on. Headings should be literal and unambiguous.
- Matches shorter than the small-match setting (default 8 words, 8 is the minimum) can be hidden.
- In-line citations are recognised by "exclude cited text" filters, but a cited sentence can still match if its wording was copied. **A citation does not protect copied wording. Quotation marks do.**
- An idea needs a citation even when fully reworded. A citation is not a substitute for rewriting.

---

## 5. What to record in the audit

### Integrity audit table

One row per sentence or idea that needs attention. For a long document, group sentences that share the same category and problem. Use the first eight words to identify the sentence.

| # | Sentence (first 8 words) | Category (A to H) | Problem | Fix applied or needed |
|---|---|---|---|---|
| 1 | "Most shop owners I spoke to..." | A | None | Kept. Writer's own interview observation. |
| 2 | "Adoption rose 34% in 2025..." | H | No source in inputs | `[CITATION NEEDED: source and year for the 34% figure]` |
| 3 | "Delaying the school start time..." | G | Wording too close to source | Rewritten from notes; citation kept. |
| 4 | "The authors conclude that the..." | D | Qualification dropped ("in winter") | Qualification restored. |

### Source manifest

| Reference (full, in the citation style) | Use: quoted / paraphrased / summarised / synthesis | Relation: supports / contrasts / mentions only | Where used | Verified? |
|---|---|---|---|---|
| Author, A. (Year). *Title*. Journal, Vol(Issue), pages. https://doi.org/... | Paraphrased | Supports | Section 2, para. 3 | Yes, from supplied PDF |
| Author, B. (Year). *Title*. Publisher. | Summarised | Mentions only | Section 3, para. 1 | `[UNVERIFIED: check DOI or URL]` |

### Questions for the user

List anything you could not decide:

- Missing sources or details only the writer has.
- Claims that are ambiguous, stronger than their evidence, or possibly not the writer's view.
- Any choice between two readings that changes the meaning.
- Placeholders left in the text, and what is needed to resolve each.

### AI use log entry

Keep one entry per session so disclosure writes itself. Record:

- Date; tool and model if known (otherwise "AI writing assistant").
- Draft origin: writer's notes, writer's draft, or AI-generated draft, and who supplied the sources.
- Sources used: which supplied files, data, or references were checked or left unverified.
- What changed and where: editing, restructuring, translation, citation audit, or drafting help.
- Extent of human revision: what the writer checked, rewrote, or verified against sources.
- A disclosure sentence the writer can adapt to journal, university, funder, or client rules.

Example, fictional:

> 2026-12-21, AI writing assistant, draft origin: author's notes plus an AI-generated first draft; sources: supplied protocol and dataset notes; edited Methods and Discussion for voice and rhythm and checked figures and citations against supplied records; writer to confirm: every check and rewrite listed, and acceptance of responsibility for the final text. Disclosure: "During the preparation of this work the author used an AI writing assistant to edit the language and structure of Sections 3 and 4 and to check citations against supplied sources. The author reviewed and edited the output [writer to confirm] and takes full responsibility for the content [writer to confirm]."

Never claim the writer did work they did not do. Write "writer to confirm" for any review or acceptance step not yet stated; do not assert human review on the writer's behalf. Follow the governing rule's location and wording.

---

## 6. Audit-only mode

When the user asks only for a check, do not rewrite unless they ask. Return:

1. Integrity audit table.
2. Source manifest.
3. Questions for the user.

If the user also wants style feedback, point to passages and name the pattern from `patterns.md`, with one line on why it reads machine-made. Leave the text unchanged.
