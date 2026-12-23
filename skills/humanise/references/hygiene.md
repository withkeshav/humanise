# Unicode and formatting hygiene

`hygiene.py` finds invisible copy-paste artifacts, bidi controls, tag characters, stray variation selectors, mixed-script homoglyphs, and private-use or font-remapping artifacts. It is a formatting and Trojan-Source security check, not an authorship or statistical watermark test.

## Commands

```bash
python scripts/humanise.py hygiene draft.md --report-only
python scripts/humanise.py hygiene draft.md --json
python scripts/humanise.py hygiene draft.md --sarif
python scripts/humanise.py hygiene draft.md --clean --output clean.md
python scripts/humanise.py hygiene draft.md --clean --in-place
```

The default is read-only. `--clean` prints cleaned text or writes to `--output` or atomically with `--in-place`. Use `--fail-on-findings` for CI, `--normalize-spaces` for `U+202F`, `--keep-bom` or `--keep-bidi` when a document needs them, and `--scan-protected` to list non-security findings inside protected regions.

## What is detected and cleaned

- Zero-width space `U+200B`, word joiner `U+2060`, interior BOM `U+FEFF`, soft hyphen `U+00AD`, stray tag characters outside valid emoji flag sequences, bidi controls and overrides `U+202A` to `U+202E` and `U+2066` to `U+2069`, unexpected C0/C1 controls, and line/paragraph separators.
- `U+202F` narrow no-break space is reported for review. It is replaced with a normal space only with `--normalize-spaces` because it is legitimate in French and SI typography.
- Bidi marks `U+200E`, `U+200F`, and `U+061C` are reported only.
- Mixed-script homoglyphs, variation selector anomalies, unusual combining-mark stacks, noncharacters, and styled or fullwidth letters are reported only and never rewritten.
- Private Use Area clusters (`U+E000` to `U+F8FF`, supplementary planes) and `U+FFFD` replacement characters are reported as `pua_or_font_obfuscation`. These cannot be losslessly auto-stripped; recover the original source or inspect visually or with OCR. `--clean` never deletes them.

## Safety invariants

`--clean` preserves fenced, indented, and inline code, URLs and link destinations, math, HTML code/raw tags, frontmatter, paired quotations, and blockquotes. It preserves Devanagari, other Indic, Perso-Arabic, and emoji ZWJ/ZWNJ joiners, emoji ZWJ sequences, skin tones, keycaps, regional indicators, variation selectors on emoji, and valid emoji subdivision flag tag sequences.

Outputs escape invisible and control characters visibly as `<U+XXXX>` and report 1-based Unicode code point columns. SARIF output uses `columnKind: unicodeCodePoints`.
