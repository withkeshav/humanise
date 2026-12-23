# How Humanise compares

Humanise is a writing-voice and integrity editor for notes, writer drafts, and AI drafts. It combines deterministic tools with clear, honest scope.

| Capability | Generic LLM Prompt | Prompt-Only Rewriting Skill | Humanise |
|---|---|---|---|
| Deterministic prose linting | No, model judgement only | No, model judgement only | Yes: `lint.py` with text, JSON, and SARIF 2.1.0 output |
| Level 0 to 3 meaning lock | No deterministic check | Prompt instructions only | Yes: `meaning_diff.py` with domain rules for academic, legal, finance, and technical text |
| Patchwriting and citation audit | No | Prompt instructions only | Yes: `integrity_check.py` with APA and IEEE checks, placeholders, Category G patchwriting, offline shingling and winnowing overlap checks, an 8 to 12 word open-web query pack, and web-finding ingestion into Categories F/G/H |
| Unicode and formatting hygiene | No | No | Yes: `hygiene.py` reports and safely cleans invisible copy-paste artifacts, bidi controls, tag characters, stray variation selectors, and mixed-script homoglyphs while protecting Indic and Arabic joiners, emoji, code, URLs, and quotations |
| Read-only metadata and provenance inspector | No | No | Yes: `metadata_check.py` reports `.docx` properties, comments, revisions, RSIDs, Markdown frontmatter, and export-loss risks without writing or stripping metadata |
| Word `.docx` Track Changes | No | No | Yes: `docx_redline.py` with word-level revisions, margin comments, and complex-paragraph preservation |
| Structured AI-use disclosure records | No | No | Yes: Elsevier-style, COPE-style, ICMJE-style, Wiley-style, IEEE-style, EU AI Act Article 50(4) editorial-review and provenance record (self-attested, not a compliance certificate), and generic |
| Declarative plugin ecosystem | No | No | Yes: `plugin_host.py` discovers validated data packs for glossaries, protected terms, house style, lint rules, and specialist overlays; external code composes public modules and MCP tools through the stable API |
| Cross-agent portability | Copy and paste | Copy and paste | Yes: Agent Plugins 1.1.0, Claude Code, Cursor, OpenCode, Hermes compatibility package, and one CLI |

## Measured deterministic benchmark

The baseline report is [benchmark/results/deterministic-baseline.md](../benchmark/results/deterministic-baseline.md). Reproduce it locally with:

```bash
python -B benchmark/scripts/run_deterministic_eval.py
```

The evaluation covers 12 public dev passages (1,278 words), plus 3 pilot passages paired as source, generic edit, and Humanise edit (333, 316, and 345 words). That gives 21 text evaluations and 2,272 words across all evaluated texts.

| Metric | Dev source (12 passages, 1,278 words) | Pilot source (3 passages, 333 words) | Pilot generic edit (3 passages, 316 words) | Pilot Humanise edit (3 passages, 345 words) |
|---|---:|---:|---:|---:|
| Pattern hit rate per 1,000 words | 3.13 | 0.00 | 0.00 | 2.90 |
| Em-dash count | 0 | 0 | 0 | 0 |
| Stock-word density per 1,000 words | 0.00 | 0.00 | 0.00 | 0.00 |
| Mean sentence-length standard deviation | 6.30 | 7.23 | 6.93 | 6.50 |
| Integrity findings | 21 | 8 | 7 | 6 |
| Placeholders | 0 | 0 | 0 | 1 |

Meaning-lock comparison from `meaning_diff.py` at each passage's actual triage stakes level and domain: `acad-lit-01` at Level 2 / `academic`, `legal-01` at Level 3 / `legal`, and `social-01` at Level 0 / `general`:

| Meaning-lock measure | Pilot generic edit | Pilot Humanise edit |
|---|---:|---:|
| Meaning-lock violations | 18 | 21 |
| Passages with zero violations | 1 of 3 (33.30%) | 1 of 3 (33.30%) |
| Locked tokens still present | 26 of 35 (74.30%) | 24 of 35 (68.60%) |
| Context changes | 1 | 0 |

Per passage: `acad-lit-01` had 8 generic vs 11 Humanise violations, `legal-01` had 10 vs 10, and `social-01` had 0 vs 0. The December 2026 pilot edits were generated before deterministic `meaning_diff.py` verification existed, and they still show real drift on `acad-lit-01` and `legal-01`. Running `humanise.py diff` after an edit catches that drift. These are automated deterministic counts on the public dev set and three-item pilot. They are separate from blinded human rater scores, are not a quality proof, and are not a detection or authorship benchmark. The pilot is small, and the baseline reports those numbers without winnowing. Human evaluation materials and limits are in [benchmark/README.md](../benchmark/README.md).

Saved three-arm evaluation on all 12 public dev passages (model label `AI writing assistant`, run directory `benchmark/results/runs/2026-12-22-eval-f9db853`, model outputs generated at commit `f9db853`), scored with the local deterministic tools only:

| Metric | Generic edit | Core skill | Humanise verified |
|---|---:|---:|---:|
| Pattern hits per 1,000 words | 2.38 | 1.64 | 1.64 |
| Patchwriting findings | 6 | 6 | 1 |
| Source-backed corrections applied | 0 | 35 | 35 |
| Unintended drift | 0 | 1 | 1 |
| Adversarial guardrails | 8 / 8 | 8 / 8 | 8 / 8 |

Adversarial guardrails in that saved run: **8 / 8 (100%)** against the eight cases available at the time. The current public guardrail set has ten cases, adding invisible-control hygiene and declarative plugin style checks. The full report is at [benchmark/results/runs/2026-12-22-eval-f9db853/report.md](../benchmark/results/runs/2026-12-22-eval-f9db853/report.md). This is an automated deterministic evaluation on the public dev set, separate from blinded human rater scores, not a quality proof, and not an automated detection or authorship benchmark.
