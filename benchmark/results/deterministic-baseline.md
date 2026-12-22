# Deterministic baseline

Automated deterministic evaluation on the public dev set and the 2026-12-21 three-item pilot edits. This is not a blinded human rater score, not a quality proof, and not an AI-detector benchmark. It reports counts from `lint.py`, `meaning_diff.py`, and `integrity_check.py` only. Every figure comes from `python -B benchmark/scripts/run_deterministic_eval.py` with no model calls or network access.

## Scope and totals

| Item | Value |
|---|---|
| Unique dev passages | 12 |
| Pilot paired passages | 3 |
| Text evaluations (12 dev source + 3 pilot x 3 conditions) | 21 |
| Dev source words | 1,278 |
| Pilot source words | 333 |
| Pilot generic edit words | 316 |
| Pilot Humanise edit words | 345 |
| Total words across all evaluated texts | 2,272 |

## Public dev source baseline (12 passages)

| Metric | Value |
|---|---|
| Passages | 12 |
| Words | 1,278 |
| Pattern hits | 4 |
| Pattern hit rate per 1,000 words | 3.13 |
| Em-dash count | 0 |
| Em dashes per 1,000 words | 0.00 |
| Stock-word hits | 0 |
| Stock-word density per 1,000 words | 0.00 |
| Stock-phrase hits | 0 |
| Mean passage sentence-length standard deviation | 6.30 |
| Integrity findings | 21 |
| Integrity findings per 1,000 words | 16.43 |
| Placeholders | 0 |

## Pilot paired comparison (3 passages: source vs generic edit vs Humanise edit)

| Metric | Source | Generic edit | Humanise edit |
|---|---:|---:|---:|
| Passages | 3 | 3 | 3 |
| Words | 333 | 316 | 345 |
| Pattern hits | 0 | 0 | 1 |
| Pattern hit rate per 1,000 words | 0.00 | 0.00 | 2.90 |
| Em-dash count | 0 | 0 | 0 |
| Stock-word hits | 0 | 0 | 0 |
| Stock-word density per 1,000 words | 0.00 | 0.00 | 0.00 |
| Mean passage sentence-length standard deviation | 7.23 | 6.93 | 6.50 |
| Integrity findings | 8 | 7 | 6 |
| Placeholders | 0 | 0 | 1 |

## Meaning-lock preservation via meaning_diff.py (level 3, domain by genre)

| Metric | Generic edit | Humanise edit |
|---|---:|---:|
| Paired passages | 3 | 3 |
| Meaning-lock violations | 26 | 32 |
| Passages with zero violations | 0 | 0 |
| Passage preservation rate | 0.00% | 0.00% |
| Locked tokens before edits | 51 | 51 |
| Locked tokens still present | 37 | 37 |
| Locked tokens removed | 14 | 14 |
| Locked tokens added | 10 | 17 |
| Locked-token preservation rate | 72.50% | 72.50% |
| Context changes | 2 | 1 |

Per-passage meaning-lock results:

| Item | Genre | Domain | Generic violations | Humanise violations |
|---|---|---|---:|---:|
| acad-lit-01 | academic | academic | 13 | 14 |
| legal-01 | legal | legal | 11 | 15 |
| social-01 | social | general | 2 | 3 |

Drifted locked-token categories (added, removed, and context changes):

| Category | Generic added | Generic removed | Generic context | Humanise added | Humanise removed | Humanise context |
|---|---:|---:|---:|---:|---:|---:|
| citation | 2 | 3 | 0 | 4 | 5 | 0 |
| cross_reference | 2 | 3 | 0 | 3 | 2 | 0 |
| defined_term | 0 | 0 | 0 | 1 | 0 | 0 |
| doi | 1 | 1 | 0 | 1 | 1 | 0 |
| legal_term | 0 | 0 | 0 | 1 | 0 | 0 |
| modal | 0 | 1 | 0 | 0 | 0 | 0 |
| negation | 1 | 0 | 1 | 2 | 0 | 0 |
| number | 4 | 5 | 0 | 5 | 5 | 0 |
| quote | 0 | 0 | 1 | 0 | 0 | 1 |
| unit | 0 | 1 | 0 | 0 | 1 | 0 |

## Integrity findings by tool type

| Dataset or condition | Total findings | Finding types |
|---|---:|---|
| Dev source | 21 | citation_missing_reference=9, formatting=12 |
| Pilot source | 8 | citation_missing_reference=5, formatting=3 |
| Pilot generic edit | 7 | citation_missing_reference=4, formatting=3 |
| Pilot Humanise edit | 6 | citation_missing_reference=2, formatting=3, placeholder=1 |

## Method and limits

- **Automated evaluation only.** These are deterministic tool counts on the public dev set and three pilot items. They are separate from blinded human rater scores and are not a quality proof. This is not an AI-detector benchmark.
- **Pattern hits** count positive linter findings for em dashes, stock words, stock phrases, connectors, negative parallelism, trailing -ing clauses, uniform sentence runs, uniform paragraph runs, repeated openers, and consecutive same-opener runs.
- **Stock-word density** counts single-word stock vocabulary hits per 1,000 words. Stock phrases are counted separately in pattern hits.
- **Meaning lock** runs `meaning_diff.py` at level 3 with domain mapped by genre (`legal`, `finance`, `academic`, otherwise `general`). Passage preservation means zero lock violations. Locked-token preservation is locked tokens still present after edits divided by locked tokens before edits; removed tokens and context changes are listed separately.
- **Integrity findings** come from `integrity_check.audit_integrity(text, {})` with no supplied source files. Placeholders are counted as reported by the tool.
- **Sentence-length standard deviation** is the mean of each passage's population standard deviation reported by `lint.py`, used here as the rhythm-variance measure.
- **Inputs are fixed files.** The script writes this report deterministically and makes no network calls or model calls.

## Reproduce

```bash
python -B benchmark/scripts/run_deterministic_eval.py
python -B benchmark/scripts/run_deterministic_eval.py --json
```
