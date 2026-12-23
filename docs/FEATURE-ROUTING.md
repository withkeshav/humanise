# Where a new feature belongs

Use this routing guide whenever a new feature idea arrives. The default is not always the public core, and it is not always a plugin. Decide by users, guarantees, data, and runtime needs.

## Decision tree

1. **Is it a core integrity guarantee, universal deterministic check, or public compatibility surface?**
   - Put it in **public core Humanise** (`skills/humanise/scripts/`, references, tests, docs, generated packages).
   - Examples: meaning lock, source integrity categories, formatting hygiene, metadata inspection, offline similarity pre-check, public plugin host, stable `humanise_api` and MCP composition functions, platform installers.
   - Requirements: zero dependencies beyond the Python standard library, zero network calls in public scripts, scanner-safe wording, Hermes `safe`, size budgets, tests, changelog, release manifest.
   - Never gate a core safety guarantee on an optional plugin.

2. **Is it data, configuration, or domain wording only?**
   - Put it in a **declarative plugin pack** (Tier 1): existing pack or a new pack under your own folder or `~/.config/humanise/plugins/`.
   - Examples: company glossary, protected defined terms, house style em dash settings, custom phrase or regex lint rules, named page modes and profile voices, domain specialist Markdown overlays.
   - Requirements: `plugin.json` with `schema_version: 1`, `humanise_api: "1"`, valid `skills/humanise/schemas/plugin.schema.json`, `plugin verify --json` passing, scanner-safe wording, no executable files.
   - Start with `plugin init <name> --template glossary|lint-rules|specialist-overlay`.

3. **Does it need Python code, optional packages, local LLM calls, private data, network access, or files outside the skill?**
   - Put it in an **inverted-control extension** (Tier 2): existing private plugin or a new plugin repository outside the public skill tree.
   - Examples: `.docx` XML scrubbing lab, local corpus SQLite index, private `VOICE.md` profiles, watermark/meaning-lock research pipeline, custom MCP server tools.
   - Requirements: import `humanise_api` or `humanise_mcp` from the public host path, keep no core code copies, pin `humanise_api` compatibility, keep public repo untouched, use its own CLI/MCP entry point and private data home.
   - Start with `plugin init <name> --template extension --dir <external path>` for metadata and starter files.

4. **Does an existing plugin already own this area?**
   - Update the existing plugin or pack instead of creating a near-duplicate.
   - Keep the public core generic: add a declarative extension point only if several unrelated plugins need it.
   - Create a new plugin only when the domain, maintainer, permissions, or data lifecycle is genuinely separate.

## Quick routing matrix

| Signal | Public core | Declarative pack (Tier 1) | Extension plugin (Tier 2) |
|---|---|---|---|
| Needed by every user by default | Yes | No | No |
| Must work offline with stdlib only | Yes | Yes | Only if the extension chooses |
| Enforces integrity, meaning lock, or safety rule | Yes | Can add rules, never weaken core | Can add checks, never weaken core |
| Domain vocabulary, house style, lint phrases | Generic mechanisms only | Yes | Yes, if it needs code |
| Executable Python, third-party packages, local LLM | No | No | Yes |
| Network calls | No | No | Private extension only, local loopback preferred |
| Private data, experiments, profiles, corpora | No | No | Yes, in its own private data folder |
| Files under `skills/humanise/` | Yes | No | Never |

## Agent-ready update workflow

When the maintainer requests a feature, an AI agent should first classify it, then act:

1. **Classify** with the decision tree and state the chosen target: public core, existing declarative pack, new declarative pack, existing extension, or new extension.
2. **Check for reuse** with `plugin list --json` (public packs) and the extension's module/tool list. Prefer updating an existing owner.
3. **Public core path:** edit source, add tests and docs, update changelog, rebuild with `scripts/install.py --gemini --zip`, refresh manifest, and run `scripts/release_check.py`. Keep Hermes `safe` and budgets green.
4. **Declarative pack path:** scaffold or edit the pack, run `plugin verify <path> --json`, apply every `suggested_fix`, then `plugin doctor --json` and a sample lint/meaning-diff run. No public repo change is needed.
5. **Extension path:** scaffold with `--template extension` outside the public repo, import `humanise_api`/`humanise_mcp` by host path, add tests against the pinned public host, and verify public `git status` stays clean.
6. **Report** target, files changed, verification commands, and any caveat.

## Copy-paste prompt for future feature requests

Use this when you want an AI agent to route and implement a feature without guessing:

> Classify this feature using `docs/FEATURE-ROUTING.md`: public core, existing declarative pack, new declarative pack, existing extension, or new extension. Explain the choice in one line, then implement it in the chosen target only. For public core, keep zero network code, stdlib only, Hermes scanner safe, and `check_sizes.py` green. For a declarative pack, use `plugin init` and `plugin verify --json` until `ok` is true. For an extension, keep it outside the public repo, import `humanise_api` or `humanise_mcp`, and do not copy core code. Run the relevant verification gates and report results. Feature: [describe the feature].

## Default answer

- **When unsure and the feature benefits all users deterministically:** default public open-source core.
- **When the feature is domain data or wording:** existing declarative pack if one fits, otherwise a new declarative pack.
- **When the feature needs code or private resources:** existing extension if one fits, otherwise a new extension plugin repository. Never put it inside the public skill tree.
