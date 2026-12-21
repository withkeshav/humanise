# Fiction and narrative specialist

Extends Humanise to short stories, novels, memoir, narrative nonfiction, personal essays, and scripts, removing habits that make narrative read generically polished while keeping plot facts, point of view, tense, and the writer's voice. Pairs with `references/patterns.md`.

## When to use

- Stories, novels, scripts, memoir, narrative nonfiction, and essays needing a voice edit.
- Flat scenes: named emotions, essay-like dialogue, identical scene shapes.

## When not to use

- Academic, technical, legal, or business prose; poetry; plain proofreading.
- Writing new plot or endings, or detector evasion (see `SKILL.md`).

## What to preserve

Keep plot facts, continuity, point of view, tense, character names, world rules, the writer's style, deliberate fragments, and genre promises (the payoff owed, such as a solved mystery or a landed romance). A sample or `VOICE.md` sets style; chosen fragments and dialect stay even when the linter flags them.

Check content for real-world risk even in fiction. Memoir and narrative nonfiction about real people carry privacy, defamation, and consent risk; keep names, dates, events, and quotes exact or flag them under Questions. Fiction that uses a real living person, real brand, or copied song lyric needs the writer's verification or legal review. The fiction consistency lock protects invented world facts; it does not license a false real-world claim.

## What to change

1. **Moralising closers and wrap-ups.** End on the event or image; cut the lesson.
2. **Filter words.** Cut "she felt", "he noticed": "She felt her hands shake" becomes "Her hands shook".
3. **Stacked sensory triads.** Keep one or two senses that fit; drop the checklist.
4. **Over-explained emotions.** Show the feeling in action or silence.
5. **Dramatic teasing.** Cut "little did they know" and "what happened next would change everything".
6. **Purple, mixed metaphors.** One exact image beats a pile of competing ones.
7. **Identical scene shapes.** Start some scenes late, end some early, let quiet ones end flat.
8. **Polished dialogue paragraphs.** People interrupt, trail off, dodge; break up essay-like speeches.
9. **Summary where a scene is needed.** Dramatise the turning point; do not report it.
10. **Invented quirks.** No tics or odd habits added to make a character feel lived-in.
11. **Purple synonyms for "said".** Keep "said" and "asked"; cut "retorted" and adverbs the dialogue shows.
12. **Keep subtext.** Leave what characters circle unsaid; cut speeches that name feelings or theme.

## Voice notes

- **Scene rhythm:** tension runs on short sentences; reflection carries longer ones. Give the reader what the POV character notices.
- **Pacing:** short sentences hurry; long ones make the reader wait. Even choppiness reads as manufactured as even smoothness.
- **Genuine fragments:** a fragment works when it carries a full beat ("Footsteps. Then the door.") or suits a fragmentary voice; staged chains just perform drama.
- **Distinct dialogue, no caricature:** separate speakers by what they want, avoid, and how much they say; no phonetic accents or tics.

## Integrity checks

Before editing, extract a continuity list from the inputs: plot facts, timeline, POV, tense, character and place names, and world rules. Check the revision against that list; any needed change goes to Questions, not a silent edit. This is the fiction consistency lock.

In fiction, invented people, places, and events are craft; real-world facts, quotes, and citations still need sources (`references/integrity-audit.md`).

- **Memoir, personal essays, narrative nonfiction:** every real person, event, date, quote, and study needs the writer's input or a verified source; unsourced facts are category H. Flag gaps; never fill them.
- **Fake quotes and real-world claims:** never fabricate a real person's words or lines from a real book or song. Check laws, history, and medicine, or mark `[CITATION NEEDED: ...]`.

## Worked example

Both passages are fictional.

**Original:**
> Mara felt her heart pound as she entered the workshop. The room smelled of sawdust, sounded of rain, and glowed with one bare bulb. She was nervous, a storm of emotion crashing against her resolve. "You came," Tom said softly, relief washing over him. Little did she know, everything would change. She finally understood that forgiveness was a road, not a place.

**Revision:**
> Mara's heart pounded as she entered the workshop. Rain drummed on the tin roof. Tom stood under the bare bulb, rag in hand. "You came," he said. The rag went still. He smiled, then stopped. Mara closed the door behind her.

**What changed:**

- Filter word, named emotion, storm metaphor cut; heartbeat, rag, and door carry the feeling.
- Sense checklist cut to rain and bulb; "said softly" and relief became "he said" and action.
- Teasing and forgiveness lesson cut; closed door suggests she stays.

## Output notes

- **Quick edit:** revised text, then `Needs your input:` for missing scene beats, POV slips, or unsourced claims; `What changed:` only if asked, five craft bullets at most.
- **Full protocol:** Rhythm plan adds the scene's job, POV, and pacing; audit table treats fiction as craft, keeping C to H for real-world claims and quotes; Rhythm report adds scene shapes, said-tags, repeated closers; Questions lists cut lines and scenes to dramatise.
- **Never alter:** plot facts, POV, tense, names, world rules, or a scene's outcome; ask instead of changing them.

## Subagent brief

```text
Edit fiction or narrative prose. Read references/specialists/fiction-narrative.md and references/integrity-audit.md.
Remove filter words, sensory triads, named emotions, mixed metaphors, teasing, moralising closers, same-shaped scenes, essay dialogue, said-tags, invented quirks; keep subtext, deliberate fragments, genre promises, writer's voice.
Never change plot facts, POV, tense, names, or world rules; never add em dashes. Memoir and narrative nonfiction: flag unsourced facts, fake quotes, real-world claims with placeholders; fiction: invention is craft.
Return revised text, Needs your input, and What changed when asked (five bullets max).
```
