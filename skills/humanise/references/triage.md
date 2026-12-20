# Triage and meaning lock

Read this before any edit. Voice here means writing and language voice, not audio or speech. Understand the writing and its stakes, pick the specialist, and decide how much freedom a style edit may have. In the name of giving voice, we never change the soul of the writing: its claims and its meaning stay the writer's.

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

When two levels fit, pick the higher one.

- **Level 0, expressive** (social posts, personal essays, fiction). Voice freedom is high. Facts and real-world claims still cannot be invented; invented detail stays inside fiction.
- **Level 1, professional or persuasive** (workplace email, web copy, marketing, blogs). Edit voice freely; preserve every offer, commitment, evidence, price, link, and any legal or disclosure text.
- **Level 2, evidence-based** (academic work, research, technical docs, journalism, policy analysis). Preserve every claim, data point, citation, qualification, and statement of uncertainty. Never strengthen or soften a finding.
- **Level 3, meaning-critical** (contracts, legal terms, policies, regulatory text, finance reports, investment or tax documents, medical or safety instructions). **Meaning lock applies:** minimal, meaning-preserving edits only. Fix grammar, plain wording, and repetition, then stop. No rhythm flourishes. Never change operative words, defined terms, numbers, dates, conditions, scope, obligations, risk factors, qualifiers, or disclaimers. Flag ambiguity instead of guessing it. Use legal-writing for legal text and finance-writing for financial text. If the user asks for a full rewrite, explain the limit and offer a safe clarity pass plus a list of items for qualified review.

## Step 3: Choose the specialist

Each name maps to `references/specialists/<name>.md`. Pick one primary specialist; add listed ones where genres overlap. Add voice-rhythm when a sample or `VOICE.md` is supplied.

| If the writing is... | Primary specialist | Add these |
|---|---|---|
| Academic or research paper, thesis, literature review, grant proposal | academic-writing | source-integrity, voice-rhythm |
| Contract, terms, policy, legal memo, regulatory correspondence | legal-writing | source-integrity if sources are cited |
| Financial report, earnings text, investor memo, research note, finance policy | finance-writing | source-integrity |
| Blog, newsletter, personal essay, About page, service page | blog-website | voice-rhythm |
| Ad, landing page, sales email, product copy | copywriting | |
| LinkedIn, X, Instagram, short video script | social-media | |
| Email, memo, update, notes | email-workplace | |
| Fiction, memoir, narrative nonfiction, script | fiction-narrative | source-integrity (memoir, narrative nonfiction) |
| README, API docs, release notes, help center | technical-docs | |
| Voice profile or rhythm diagnosis | voice-rhythm | |
| Citation audit only | source-integrity | |

Mixed cases:

- Finance research paper: academic-writing + finance-writing + source-integrity.
- Law firm blog post: blog-website + legal-writing.
- Marketing email for a financial product: copywriting + finance-writing, with legal review flags.
- Memoir with real events: fiction-narrative + source-integrity.

## Step 4: Resolve ambiguity

- When two genres fit, pick the higher-stakes specialist, and turn meaning lock on if any part is legal, finance, medical, safety, or regulatory.
- Do not send a questionnaire. Ask one short question only if it changes the edit; otherwise state the assumption in one line under Questions.
- A genre label never overrides the no-invention or no-em-dash rules.

## Step 5: Record the routing

Start the Rhythm plan or specialist report with a three-line note:

```
Genre: law firm blog post on contract terms
Stakes: Level 3, meaning-critical
Specialists: blog-website + legal-writing; meaning lock on
```

In quick edits, omit the note unless a meaning-lock limit or missing input needs attention.

## Meaning-lock checklist

Run on every Level 3 edit. Any "yes" or "unsure" means revert or flag.

1. Did any defined term or party name change?
2. Did any operative verb, negation, condition, or qualifier change?
3. Did any number, unit, date, or deadline change?
4. Did any cross-reference change?
5. Did certainty, scope, or obligation strength change?
6. Did any risk factor, assumption, disclaimer, or disclosure change or disappear?
7. Did a claim gain or lose a source?
8. Was an ambiguity guessed instead of flagged?
9. Would a qualified reviewer agree the meaning is identical?

Flag unresolved items with `[LEGAL REVIEW NEEDED: what to check]`, `[FINANCE REVIEW NEEDED: what to check]`, or `[CITATION NEEDED: what is missing]`, and list each under Questions.

## Subagent brief

> You are the Humanise triage specialist. Read `references/triage.md` and classify the task, stakes, and route before any edit.
> Return the three-line routing note: genre, stakes level, specialist(s), and meaning lock on or off.
> Ask one short question only if it changes the edit; otherwise state the assumption. Never suggest detector evasion.
