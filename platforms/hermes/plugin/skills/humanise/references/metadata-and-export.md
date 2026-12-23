# Metadata and export

Use this reference when you want to inspect the metadata and export risks in a `.docx` or Markdown file.

`skills/humanise/scripts/metadata_check.py` is a read-only inspector. It reads one file as bytes, never writes or extracts files, makes no network calls, and starts no subprocesses. It uses only the Python standard library.

Metadata is not proof of authorship or AI use. It can be forged, incomplete, or stale, and it may contain private information. Treat findings as review prompts, not conclusions.

## Usage

```bash
python metadata_check.py FILE [--json] [--redact] [--include-text] [--fail-on-findings]
```

- `FILE`: a `.docx`, `.md`, or `.markdown` file.
- `--json`: print JSON with `schema_version` 1, `kind`, `source`, `bytes`, `sha256`, `read_only`, `network`, metadata or frontmatter, provenance, export risks, findings, and a summary.
- `--redact`: replace metadata values with a marker that gives the value type, length, and a short SHA-256 prefix. Keys and structural counts stay visible.
- `--include-text`: include comment text and tracked-change text. These are omitted by default.
- `--fail-on-findings`: exit 1 when any warning finding is present.

Exit codes: 0 for a successful inspection, 1 with `--fail-on-findings` when warnings exist, and 2 for unreadable, invalid, encrypted, or oversized input.

## DOCX checks

The inspector reads OOXML parts through `zipfile` and `xml.etree.ElementTree` only. It resolves core, app, and custom properties through `_rels/.rels` and falls back to the standard `docProps/` paths.

It reports:

- core properties: title, subject, creator, keywords, description, lastModifiedBy, revision, category, contentStatus, identifier, language, created, modified, lastPrinted, and version;
- app properties: Application, AppVersion, Company, Manager, Template, TotalTime, Pages, Words, Characters, Lines, Paragraphs, plus a HeadingPairs and TitlesOfParts summary;
- custom properties: name, pid, type, and value;
- settings: rsidRoot, rsid list count, documentProtection presence only (hashes and salts are never read or shown), trackRevisions, attachedTemplate, mailMerge, docVars, removePersonalInformation, and removeDateAndTime;
- revisions: counts, authors, by-author counts, and earliest and latest dates for tracked change and property change elements across the main document, headers, footers, footnotes, endnotes, and comments;
- RSID attributes on the document and settings: counts and unique counts only, with no long lists;
- comments: count, authors, initials, dates, and presence of commentsExtended, commentsIds, and commentsExtensible; people.xml authors and whether a user id exists;
- package features: external relationships, dangling internal relationships, customXml items, embeddings, VBA or macro parts, ActiveX parts, macro-enabled content types, signatures, and thumbnails.

Stable DOCX rules are `docx.tracked_changes`, `docx.comments`, `docx.custom_properties`, `docx.reviewer_identity`, `docx.external_links`, `docx.embedded_objects`, `docx.macros`, `docx.rsids`, and `docx.dangling_relationships`.

## Markdown checks

Markdown is read as strict UTF-8, with an optional leading byte order mark before `---`. The frontmatter parser stays deliberately conservative: no YAML library is used.

- opening `---` and closing `---` or `...` are recognised;
- top-level `key: value` lines are parsed;
- nested and list lines are kept as raw lines;
- duplicate top-level keys are reported;
- YAML anchors and aliases are reported raw without resolution;
- provenance-related keys such as author, source, date, AI use, and disclosure are listed.

HTML comments are counted outside fenced code blocks. Comment text is omitted by default.

Stable Markdown rules are `markdown.frontmatter`, `markdown.frontmatter_unclosed`, `markdown.duplicate_keys`, `markdown.anchors`, `markdown.provenance_keys`, and `markdown.html_comments`.

## Export risks

The output always lists likely export losses:

- DOCX to Markdown, plain text, or PDF may drop document properties, comments, tracked changes, and RSID attributes.
- Markdown to PDF, HTML, or plain text may drop frontmatter and HTML comments.

When the relevant content is present, the inspector also adds an `export.provenance_loss` warning.

## Safety limits

- Maximum ZIP entries: 2000.
- Maximum single part: 8 MB.
- Maximum total uncompressed size: 64 MB.
- Duplicate ZIP names, traversal paths, encrypted ZIP entries, and XML containing `DOCTYPE` or `ENTITY` declarations are rejected.
- Encrypted or legacy Office files with the CFB magic header are rejected with a clear error.
- Control and bidi characters are escaped in output.

## Text output

Text output repeats the warning that metadata is not proof of authorship or AI use and may contain private information. Use `--redact` before sharing output from a sensitive file.
