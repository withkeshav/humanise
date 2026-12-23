# Similarity and originality pre-check

The pre-check has two layers. The first runs offline against files you supply. The second runs queries in an open web search that you or your agent carry out, and then records what was actually seen. The scripts are offline: they make no network calls, open no links, and run no searches. A clean result means only that the supplied sources did not contain the checked wording. It is not proof of originality, and it is never a plagiarism-free verdict.

Use this workflow before submission when the writer has sources to compare or wants a search trail for a manuscript, report, or assignment. Keep authorship, similarity, and citation review separate from detector scores.

## Layer 1: offline comparison against supplied sources

Run the matcher on the draft and the local source files:

```bash
python skills/humanise/scripts/similarity.py match \
  --draft draft.md \
  --source source-a.txt source-b.md \
  --format json
```

The matcher tokenises words, numbers, decimals, years, percentages, hyphenated words, and apostrophe words. Matching keys are NFKC-normalised per token, casefolded, with curly apostrophes and dashes normalised and thousands separators removed. Findings report the draft's original text, 0-based character offsets, and line numbers, plus each source entry's label, offsets, line numbers, and snippet.

The matcher uses deterministic winnowing over k-token shingles (k = `shingle_size`, default 5) with a window of w shingles (default 4). It guarantees that any copied run of at least k + w - 1 tokens is selected, verifies equal normalised tokens to guard against hash collisions, and extends matches to the maximal run. It keeps a match only when it has at least 3 non-stopwords, at least 2 distinct non-stopwords, and is not numeric or table-header boilerplate.

If one draft span matches several sources, the finding lists all matching source entries, sorted by label and offset. Overlapping or contained spans merge. Partial overlaps that neither contains stay as separate findings.

What the offline matcher excludes from the draft:

- fenced, indented, and inline code;
- Markdown blockquote lines;
- paired straight or curly quotes within a paragraph (an unclosed quote does not mask the rest of the paragraph);
- everything from a References, Bibliography, Works Cited, or Literature Cited heading onward;
- APA parenthetical and narrative citations, IEEE bracket citations, bracketed year citations, DOIs, URLs, and Humanise placeholders.

Excluded spans are barriers, not spaces, so tokens on either side are never joined into a false match. For sources, code, references, citations, URLs, and placeholders are excluded, but quoted spans are not masked: a source quotation copied without quotation marks in the draft should be reported.

The result includes `tool`, `schema_version`, `draft`, `sources`, `params`, `summary`, `matches`, `excluded`, `warnings`, `count`, and `passed`. Repeated runs produce the same result. Text format is readable; JSON format is for records or later tools.

Limits and errors:

- each input file: 2,000,000 bytes;
- total source bytes: 20,000,000;
- sources: 200;
- total tokens across draft and sources: 1,000,000;
- candidate comparisons: 1,000,000;
- findings: 200 (extra matches are omitted with a warning).

File and parameter errors exit with code 2 and a clear message. A PDF header (`%PDF-`) is rejected with a request to convert the file to text or Markdown first; the offline script does not extract PDF text.

Exit code 0 means the run completed. With `--fail-on-matches`, a run with one or more matches exits 1.

## Layer 2: query pack for open web checks

The offline query pack turns body prose into short quoted phrases for a search tool or browser that you or your agent drive:

```bash
python skills/humanise/scripts/similarity.py query-pack --draft draft.md --format json
```

Body prose only. It excludes quotations, blockquotes, references, headings, table syntax, code, citations, URLs, DOIs, and placeholders. It takes contiguous windows of 8 to 12 words (configurable with `--min-words` and `--max-words`) within a single sentence and paragraph. Original casing and punctuation stay intact, apart from line-wrap whitespace being collapsed. Windows with inner quote marks are rejected.

Windows are ranked with a deterministic heuristic (`heuristic_v1`) that favours distinctive non-stopword, non-generic words; rare words (capitalised names, acronyms, numbers, hyphens, long words); length within the allowed bounds; claim cue verbs; windows near the start of a paragraph; and a lower generic-word ratio. Duplicates are removed when token tuples are identical, when two windows share an 8-token run, when token-set Jaccard similarity is at least 0.80, or when overlap is over 50%. Each query carries `rank`, `query`, `quoted_query`, `words`, `line`, `end_line`, `char_start`, `char_end`, `context`, `priority_score`, and `signals` (`distinctive_words`, `rare_words`, `claim_cue`, `paragraph_lead`).

The query pack warns that it is offline, that coverage is incomplete, and that a hit may be a common phrase, a quotation, a paraphrase, or the writer's own earlier work. `--fail-on-empty` exits 1 when no query can be built.

## Agent-orchestrated open web layer

The scripts do not search the web. An agent or the writer runs the queries with the search tool or browser they already use. The agent records only what it actually observes: no invented results, titles, snippets, dates, or links. Open each promising page and compare the wording in context.

Record each finding as a JSON object:

```json
{
  "query": "exact phrase searched",
  "url": "the address of the page that was opened",
  "title": "page or document title, if shown",
  "accessed": "YYYY-MM-DD",
  "snippet": "short wording seen on the page or in the draft",
  "classification": "verbatim_match",
  "line": 12,
  "note": "what was checked"
}
```

Allowed classifications:

- `verbatim_match`: the wording appears word for word at the source. Use category F when the snippet is marked as quoted and category G when it is not.
- `paraphrase_suspicion`: the wording or structure looks close to the source and needs a rewrite or proper quotation.
- `common_phrase`: the overlap is generic wording that needs no citation action.
- `no_hit`: the query returned no relevant hit. This is information only and never proves originality.

Report no hit as no hit. Do not fill gaps with plausible links, titles, or wording. If a page is paywalled or cannot be opened, say so in `note` and leave the finding out or mark it for the writer to check.

URLs, when present, must use the http or https scheme. The ingest step validates the scheme string only; it does not open the address.

## Ingesting open web findings

Pass the recorded findings to the offline ingest step:

```bash
python skills/humanise/scripts/similarity.py ingest --findings findings.json --draft-name draft.md --format json
```

`ingest_web_findings(findings, draft_name="draft")` accepts a list of objects (or a JSON file containing a list or an object with a `findings` list). It maps `verbatim_match` with a quoted snippet to category F, `verbatim_match` without a quoted snippet to category G, and `paraphrase_suspicion` to category G. `common_phrase` and `no_hit` are info entries with no category, and no citation action for `no_hit`. Suggested actions are `quote+cite`, `rewrite+cite`, `review`, or none for `no_hit`.

Each output finding carries `category`, `kind`, `classification`, `query`, `url`, `title`, `accessed`, `snippet`, `line`, `message`, `suggested_action`, and `note`. The result warns that web findings are user or agent supplied and unverified, and that the draft must not be called plagiarism-free on their strength.

`render_ingest_text(result)` prints a review list. `comments_for_docx(result)` returns comment records with `marker`, `kind`, `text`, and `paragraph` (plus line, category, classification, and suggested action) for category F and G findings, ready for Word comment integration.

Follow the site's own search terms and privacy rules. Do not use search tools to hide sources or to game a similarity score.

## Limits and review

This pre-check cannot see sources that were not supplied or searched. Paraphrases that change every wording choice, translated text, paywalled papers, personal communications, and unindexed student work can all be missed. Common phrases and properly quoted or cited material can still produce hits. Review every finding against the draft and the source before changing anything.

Fix real problems by quoting and citing exact wording with a locator, or by rewriting from understanding and citing the source. Do not rely on a percentage, and do not describe an unfinished check as a pass. For source-level checks after a similarity report, use the source integrity specialist and `references/integrity-audit.md`.
