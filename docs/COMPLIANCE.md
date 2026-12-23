# Compliance, privacy, and limits

Humanise supports clear writing in the writer's writing voice, source-integrity checks, and honest AI-use records.

## Privacy and confidentiality

- Humanise has no telemetry, accounts, or analytics.
- Public Python scripts make no network requests.
- Local tools still send context to the model provider you choose.
- Web apps receive your draft under their own terms.
- Do not paste confidential material into a web tool unless your terms and institutional policy allow it.
- `VOICE.md` is private style data and is gitignored in this repository.

## Limits

- Humanise checks claims, quotes, and citations against the sources you supply.
- It marks what it cannot verify.
- It cannot confirm a source it never saw.
- It is not a plagiarism checker.
- It does not replace your institution's or publisher's processes.
- The linter is heuristic.
- You remain responsible for every claim, citation, and quotation.

## Tools with narrow scope

- `hygiene.py` cleans formatting artifacts and hidden control characters.
- It is not a statistical watermark remover, a tool for bypassing provenance checks, or a provenance stripper.
- `metadata_check.py` is strictly read-only.
- Public tools never remove C2PA content credentials or provenance metadata.
- `disclosure.py` records are self-attested. They are not audit-ready, not legal advice, and not a compliance certificate.

## Authorship and disclosure

- AI help and human revision are different things.
- A prompt plus a light edit is not human-authored drafting.
- Follow the rule of your journal, university, funder, or client and keep the AI-use log honest.
- A substantive AI edit after editorial sign-off may affect whether an Article 50(4) human-review exception applies.
- Record the final file after all edits.

## EU AI Act Article 50(4)

For EU AI Act Article 50(4), second subparagraph, Humanise can support a human editorial review workflow and record the writer's own review and editorial-responsibility confirmations, sources checked, and changes.

It does not decide whether Article 50 applies, verify that substantive review occurred, provide the provider marking required by Article 50(2), create the clear public label required by Article 50(4) and 50(5) when the human-review exception does not apply, or certify compliance. Records are self-attested and are not legal advice. Writers, publishers, and deployers remain responsible for disclosure and for following applicable journal, university, funder, client, and legal rules.

## Proof and human ratings

The project is protocol-ready, not yet human-rated. There is no human-rated quality result yet. No pilot or development-set number is presented as proof. The evaluation method, dataset design, blind rating protocol, human study plan, analysis script, and results template are in [benchmark/README.md](../benchmark/README.md). The current automated baseline is in [benchmark/results/deterministic-baseline.md](../benchmark/results/deterministic-baseline.md). Detailed comparison tables are in [COMPARISON.md](COMPARISON.md).
