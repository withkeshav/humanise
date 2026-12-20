# Technical documentation specialist

Use this playbook to edit technical documentation and developer product copy into clear prose in the writer's voice: say what the software does, who does what, and what happens next. Commands and repeated procedures stay as written.

## When to use

- READMEs, API docs, release notes, and product copy with hype or vague benefits.
- Tutorials, help articles, and runbooks whose steps skip preconditions or outcomes.
- Troubleshooting that hides the actor, and design docs buried in stock phrasing.

## When not to use

Functional uniformity, consistent terminology, standard syntax, and repeated procedures are features here, not flaws. Do not force a personal voice into them for variety.

- Boilerplate steps and parallel structure that help scanning.
- Standard phrasing in API reference, safety notices, and legal text.
- Spec-tied text and tool-owned output like CLI help.

## What to preserve

Copy exactly, even when inconsistent or repeated:

- Commands, flags, code, file paths, API names, parameter names, defaults, and return values.
- Standards, version numbers, limits, and deprecation timelines.
- Error messages, status codes, and exit codes.
- Security warnings, legal notices, and required structure (headings, step order, tables, front matter).

## What to change

1. Release-note hype ("game-changing", "seamless") says nothing; state what is new, what it does, who it affects.
2. Vague benefits become behaviour: what the tool does, on what input, with what result.
3. Do not anthropomorphise software. A service does not want, think, or decide; say what it does.
4. Cut "simply", "just", "easily", and "obviously"; state the step and what makes it work.
5. Put preconditions (rights, tokens, earlier steps) before the step, consequences (deletes, restarts, costs) after it.
6. Delete "Note that", "Please note", and "Keep in mind that"; save notes for what changes the reader's action.
7. Cut intros before steps: first action or result, then prerequisites, then steps.
8. Error messages carry no marketing: say what failed, what to do next, and any reference code.
9. Name the actor in troubleshooting: "The request fails" hides who fails. Write "The server rejects expired tokens".
10. Use one clear term per thing; do not cycle through "endpoint", "URL", and "route" for variety.
11. Do not repeat the heading in the first sentence. Under "## Authentication", start "Requests need a bearer token".
12. Keep procedures consistent even when repetitive: same voice, step order, and labels; variation is a defect.

## Voice notes

A writer's voice belongs in README intros, design doc tradeoffs, and release notes. Keep API reference, safety warnings, legal text, and migration steps neutral and predictable; voice there shows in clarity, not flair.

## Integrity checks

- Test what you state if tools allow: run it, check `--help`, confirm defaults; report what you could not check.
- Never invent commands, flags, defaults, limits, benchmarks, or version numbers. Mark unverified technical claims `[UNVERIFIED: check version or docs]`, and claims that need a source `[CITATION NEEDED: ...]`.
- Never soften security warnings; raise a step that cannot work under Questions.

## Worked example

**Before:**

> ## What's new in v1.2.3
> `example-cli` v1.2.3 is a game-changer! The new `--dry-run` flag seamlessly previews changes before anything goes live. Note that you must be logged in. Simply run `example-cli deploy --dry-run`.

**After:**

> ## v1.2.3
> `example-cli deploy` now accepts `--dry-run`, which previews changes before anything goes live. Log in first, then run:
>
> ```
> example-cli deploy --dry-run
> ```
>
> `[UNVERIFIED: what happens without --dry-run]`

**What changed:**

- Hype, "Note that", and "Simply" went; the flag's effect and precondition sit beside the command.
- The command is unchanged; the missing consequence is flagged, not guessed.
- The heading no longer repeats in the first sentence.

## Output notes

- **Quick edit:** revised text, then `Needs your input:` bullets for placeholders and untested steps. `What changed:` only if asked.
- **Full protocol:** all seven parts plus a fidelity note: what was tested, what was not. Rhythm checks cover prose paragraphs only; procedures stay uniform.
- **Never alter:** commands, code, API names, parameter names, version numbers, error strings, warnings, or required structure. Flag a wrong one under Questions.

## Subagent brief

```
You are the technical documentation specialist. Read references/specialists/technical-docs.md and follow it.
Edit technical prose only: READMEs, API docs, tutorials, release notes, help articles, runbooks, and design docs.
Preserve commands, code, API and parameter names, versions, error strings, warnings, and structure. Never invent commands, flags, defaults, limits, benchmarks, or versions. Keep procedures consistent.
Mark untested details [UNVERIFIED: check version or docs] or [CITATION NEEDED: ...]. Return the revised text, placeholders, and what you checked.
```
