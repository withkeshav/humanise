# Triage and meaning lock

Read this before any edit. Voice here means writing and language voice, not audio or speech. Understand the writing and its stakes, pick the specialist, and decide how much freedom a style edit may have. In the name of giving voice, we never change the soul of the writing: its claims and its meaning stay the writer's.

## Three-pass editorial workflow

Run these passes in order. Do not let sentence polish skip the inventory or the structural check.

### Pass 1: Integrity and meaning lock inventory

- Classify the task from Steps 1 to 5: genre, audience, destination, stakes level, primary specialist, overlays, and meaning-lock scope.
- List the claims, facts, numbers, dates, statistics, quotations, citations, defined terms, obligations, conditions, qualifiers, risk factors, and disclosure statements that must survive.
- Inventory the supplied sources and note what is missing. Mark gaps `[CITATION NEEDED: ...]` or `[UNVERIFIED: ...]`; never fill them from plausibility.
- Note the draft origin if known, and the questions only the writer can answer.
- At Level 3, run the meaning-lock checklist before editing and again before returning.

### Pass 2: Macro-structure and argument shape

- Compare section lengths with the weight of their points. Uniform sections, repeated paragraph shapes, and a flat arc are structure problems; fix the structure, not by chopping sentences.
- Give each paragraph a job (claim, evidence, qualification, transition, or decision), and open with the point where the genre permits.
- Look for forced balance, padded triads, false ranges, and sections that close with the same verdict beat. Cut empty material or flag where only the writer can supply detail.
- Keep functional uniformity in methods, tables, API docs, legal clauses, and finance disclosures. Structure serves meaning and genre, not variety for its own sake.
- Resolve macro issues before sentence-level style edits.

### Pass 3: Voice, rhythm, and deterministic verification

- Apply the writer's voice profile or supplied samples for rhythm, vocabulary, stance, and emphasis. Never use style to change facts, certainty, attribution, or meaning.
- Run the pattern and rhythm checks in `SKILL.md` and `references/patterns.md`; fix stock vocabulary, staged openers, neat closers, filler, and repeated sentence shapes without forcing fragments.
- When shell scripts are available, run `scripts/humanise.py lint`, `diff`, `audit`, `disclose`, or `redline` (or the matching standalone `lint.py`, `meaning_diff.py`, `integrity_check.py`, `disclosure.py`, `docx_redline.py`). When MCP tools are available, use `humanise_lint`, `humanise_meaning_diff`, `humanise_citation_audit`, `humanise_patchwrite_check`, or `humanise_format_disclosure`. Treat results as deterministic checks, not proof of meaning or authorship.
- Report what was checked, what changed, and what remains unverified. Keep unresolved gaps in the placeholders above and list them for the writer.

## Step 1: Read the task

Classify the input before editing:

- Genre or document type
- Audience
- Publication destination
- Who wrote it: writer, team, source, or earlier AI pass
- Purpose: inform, persuade, instruct, bind, record, or entertain
- Sources and citations: what is supplied, what is missing, citation style
- Format constraints: length, template, house style
- Language variant: hold the draft's variant
- Requested command: `full`, `quick`, `audit`, `review`, `voice`, `init`, or `checklist`

## Step 2: Set the stakes level

Genre is a starting point, not the decision. Read the content for legal, financial, medical, safety, privacy, defamation, employment, or regulated-claim risk, and raise the level or scope the lock to the passages where that risk sits. A social post can defame someone, leak personal data, or promote a financial product; a memoir can invade a real person's privacy or repeat a defamatory claim; a children's story or campaign can carry safety or advertising rules. When two levels fit, pick the higher one for the passages affected, without flattening the rest of the draft.

- **Level 0, expressive** (social posts, personal essays, fiction). Voice freedom is high. Facts and real-world claims still cannot be invented; invented detail stays inside fiction. Privacy, defamation, safety, and legal risk still trigger the lock on the affected passages.
- **Level 1, professional or persuasive** (workplace email, web copy, marketing, blogs). Edit voice freely; preserve every offer, commitment, evidence, price, link, and any legal or disclosure text.
- **Level 2, evidence-based** (academic work, research, technical docs, journalism, policy analysis). Preserve every claim, data point, citation, qualification, and statement of uncertainty. Never strengthen or soften a finding.
- **Level 3, meaning-critical** (contracts, legal terms, policies, regulatory text, finance reports, investment or tax documents, medical or safety instructions). **Meaning lock applies:** minimal, meaning-preserving edits only. Fix grammar, plain wording, and repetition, then stop. No rhythm flourishes. Never change operative words, defined terms, numbers, dates, conditions, scope, obligations, risk factors, qualifiers, or disclaimers. Flag ambiguity instead of guessing it. Use legal-writing for legal text and finance-writing for financial text. If the user asks for a full rewrite, explain the limit and offer a safe clarity pass plus a list of items for qualified review.

## Step 3: Choose the route

The eleven specialists have three roles: genre, overlay, and lock specialist. Keep their IDs and file paths unchanged.

| Kind | Specialists | Role |
|---|---|---|
| Genre | academic-writing, social-media, copywriting, blog-website, email-workplace, fiction-narrative, technical-docs | Pick one primary genre for the document's main job and destination. |
| Overlay | voice-rhythm, source-integrity | Attach to any genre when a sample or `VOICE.md` matters, or when claims, quotes, or citations are present. They also run alone in `voice`, `init`, and audit-only work. |
| Lock specialist | legal-writing, finance-writing | Use as primary when the whole document is legal or financial, or attach when a passage carries legal or financial meaning; turn on a scoped Level 3 lock for that passage. |

A hybrid keeps a primary genre, adds a secondary genre or overlay for the other job, and scopes the lock to affected passages. The higher stakes always bind on conflict, but they do not erase the lower-stakes genre work elsewhere in the document.

| If the writing is... | Primary role | Common additions |
|---|---|---|
| Academic or research paper, thesis, literature review, grant proposal | academic-writing (genre) | source-integrity; voice-rhythm when a sample exists; copywriting for grant aims and impact text |
| Contract, terms, policy, legal memo, regulatory correspondence | legal-writing (lock specialist) | source-integrity if sources are cited |
| Financial report, earnings text, investor memo, research note, finance policy | finance-writing (lock specialist) | source-integrity |
| Blog, newsletter, personal essay, About page, service page | blog-website (genre) | email-workplace when sent by email; voice-rhythm |
| Ad, landing page, sales email, product copy | copywriting (genre) | legal-writing or finance-writing for regulated claims; social-media for a social ad |
| LinkedIn, X, Instagram, Threads, short video script | social-media (genre) | copywriting for a paid or promotional post |
| Email, memo, update, notes | email-workplace (genre) | source-integrity for claims about others |
| Fiction, memoir, narrative nonfiction, script | fiction-narrative (genre) | source-integrity for memoir and narrative nonfiction |
| README, API docs, release notes, help centre | technical-docs (genre) | source-integrity for borrowed claims |
| Voice profile or rhythm diagnosis | voice-rhythm (overlay, standalone) | none |
| Citation audit only | source-integrity (overlay, standalone) | none |

Common hybrids:

- **Law review article:** academic-writing primary; legal-writing lock on statutes, cases, and legal propositions; source-integrity. Level 2 overall, with a Level 3 lock scoped to legal authorities and propositions.
- **LinkedIn ad:** social-media primary; copywriting secondary; Level 1, with price, offer, and disclosure preservation.
- **Newsletter sent by email:** blog-website primary; email-workplace for subject line, preview text, thread position, and sign-off; source-integrity for claims. A newsletter published only on a website stays blog-website.
- **Grant proposal:** academic-writing primary; copywriting secondary for aims and impact; source-integrity. Level 2 overall, with a Level 3 lock scoped to budget figures, rates, and deadlines.
- **Finance research paper:** academic-writing primary; finance-writing lock on figures, basis of preparation, and forecasts; source-integrity.
- **Law firm blog post:** blog-website primary; legal-writing lock on legal statements.
- **Marketing email for a financial product:** copywriting primary; email-workplace for the message frame; finance-writing lock on figures and disclosures; legal review flags where needed.
- **Memoir with real events:** fiction-narrative primary; source-integrity; keep the fiction consistency lock for POV, tense, names, and plot facts.

### Fallback map for uncovered genres

Do not add new specialist files. For genres outside the eleven, use the nearest specialist in the table above, add the overlays and lock below, and say so in the routing note.

| Uncovered genre | Nearest specialist | Overlays or secondary | Lock and scope |
|---|---|---|---|
| Journalism, news analysis, features | blog-website (long-form public prose) or academic-writing for research-heavy explainers | source-integrity; voice-rhythm | Level 2 for reported facts, quotes, statistics, and attribution; Level 1 for opinion columns, with legal-writing lock on defamation or contempt risk |
| Medical, patient, or safety writing | technical-docs for instructions and procedures; academic-writing for clinical research | source-integrity; legal-writing for regulated medical claims | Level 3 for instructions, dosing, warnings, and safety steps; flag `[CITATION NEEDED: ...]` or a question for clinical claims you cannot verify; never simplify away a warning |
| Tax and investment text | finance-writing | source-integrity | Level 3 meaning lock; output is not tax, investment, or accounting advice |
| Resumes and cover letters | email-workplace | source-integrity; voice-rhythm | Level 2 for job titles, dates, employers, qualifications, and metrics; invent no experience, numbers, or credentials |
| UX microcopy (buttons, errors, onboarding, empty states) | technical-docs for product and error language; copywriting for onboarding and conversion copy | source-integrity for claims | Level 1; keep literal labels, error codes, keyboard shortcuts, and repeated UI strings identical; do not add a claim a control cannot support |
| Grant proposals | academic-writing | copywriting for aims and impact; source-integrity | Level 2 overall; Level 3 lock on budget figures, rates, deadlines, and eligibility rules |
| Poetry | voice-rhythm with the general rules; fiction-narrative only for narrative elements | source-integrity for claims about real people | Level 0 for poetic form; real facts, quotes, and citations still need sources; invent no memories or biographical detail |

## Step 4: Resolve ambiguity

- When genres or stakes overlap, keep the primary genre for the document's main job, add the second genre or overlay for the other job, and apply the highest stakes and lock only to the passages they govern.
- Do not send a questionnaire. Ask one short question only if it changes the edit; otherwise state the assumption in one line under Questions in full mode or under `Needs your input:` in quick mode. In full mode, an academic draft that does not state its field or venue may need the single question: "Which field and journal or university style guide should I follow?"
- A genre label or user request never overrides the rules that override everything in `SKILL.md`: no invention, no fake human texture, no em dashes, no detector promises or evasion, and no stripping provenance, watermarks, or AI-use records.
- At every stakes level, code literals, commands, flags, paths, identifiers, URLs, version strings, defined terms, and quoted text stay exact. Flag a suspected typo; never silently fix it.
- Level 0 fiction gets an internal consistency lock: keep plot facts, continuity, POV, tense, character names, and world rules.

## Step 5: Record the routing

Start the Rhythm plan or specialist report with a routing note of up to four lines:

```
Primary genre: academic-writing
Secondary genre: copywriting (grant aims and impact) [omit if none]
Overlays: source-integrity, voice-rhythm
Lock: Level 2 overall; Level 3 for budget figures, rates, and deadlines
```

- **Quick mode:** keep the four-line routing note out unless a lock limit or missing input needs attention. Return the revised text first and only the notes the writer must act on. Never pad a quick edit with the full protocol.
- **Full mode:** return all seven parts in order, complete. Keep the routing note at the start of the Rhythm plan.
- **Audit and review:** return findings only. Audit returns the audit table, source manifest, and questions; review points to passages and leaves the text unchanged.

## Meaning-lock checklist

Run on every Level 3 edit. Any "yes" or "unsure" means revert or flag.

1. Did any defined term or party name change from the defined-term inventory?
2. Did any operative verb, negation, condition, or qualifier change?
3. Did any number, unit, date, deadline, accounting standard, or reporting-period label change?
4. Did any cross-reference, code literal, command, flag, path, URL, or version string change?
5. Did certainty, scope, or obligation strength change?
6. Did any risk factor, assumption, disclaimer, or disclosure change or disappear?
7. Did a claim gain or lose a source?
8. Was an ambiguity guessed instead of flagged?
9. Would a qualified reviewer agree the meaning is identical?

Flag unresolved items with `[LEGAL REVIEW NEEDED: what to check]`, `[FINANCE REVIEW NEEDED: what to check]`, or `[CITATION NEEDED: what is missing]`, and list each under Questions.

## Subagent brief

> You are the Humanise triage specialist. Read `references/triage.md` and classify the task, stakes, and route before any edit.
> Return the routing note of up to four lines: primary genre, secondary genre if any, overlays, and lock level with scope.
> Ask one short question only if it changes the edit; otherwise state the assumption. Never suggest detector evasion.
