# Plugin authoring with an AI agent

You can build a declarative Humanise plugin by describing your house style or domain to an AI coding agent. No hand-written schema is required: scaffold a template, edit the data, verify, and repeat until verification passes.

## Four-step authoring loop

1. **Scaffold** one of the four templates:

   ```bash
   python -B skills/humanise/scripts/humanise.py plugin init my-house-style --template glossary --dir ~/.config/humanise/plugins/my-house-style
   ```

   Templates: `glossary`, `lint-rules`, `specialist-overlay`, and `extension` (standalone inverted-control Python CLI plus working stdio MCP starter, kept outside the public repository).

2. **Customize** `plugin.json` and any Markdown overlay files. Keep `humanise_api` at `"1"`. Fill marketplace metadata such as `author`, `license`, `tags`, `tier`, and `compliance_scope`. Packs can add named `profiles` or `page_modes` (`landing-hero`, `about-page`, `founder-post`, `product-page`) with preferred words, banned phrases, optional outcome and CTA cues, and Markdown guidance. Run them with `humanise.py lint draft.md --plugin-profile pack-id:mode`.

3. **Verify and self-repair** with machine-readable diagnostics:

   ```bash
   python -B skills/humanise/scripts/humanise.py plugin verify ~/.config/humanise/plugins/my-house-style --json
   ```

   Every entry in `errors` and `warnings` has `field`, `code`, `message`, and `suggested_fix`. An agent can apply fixes and rerun `verify --json` in a loop until `ok` is true.

4. **Activate** by placing the pack in `~/.config/humanise/plugins/` or setting `HUMANISE_PLUGIN_DIR` to the pack folder or its parent folder. Check with `plugin list --json` and `plugin doctor --json`. Use `--no-plugins` for clean deterministic runs.

## Copy-paste prompts for an AI agent

Replace the bracketed text with your domain details.

1. **House glossary and protected terms**

   > Create a Humanise declarative plugin called `[acme-legal]` using `plugin init --template glossary`. Add preferred terms for `[list]`, avoided variants, and protected defined terms `[list]`. Set tags and `compliance_scope` to `domain-glossary`. Run `plugin verify --json` and repair until it passes.

2. **House style lint rules**

   > Build a Humanise declarative lint-rules plugin for `[team or publication]`. Add phrase rules for `[phrases]` and regular-expression rules for `[patterns]`. Keep warnings actionable and avoid false positives in code or quotes. Run `plugin verify --json` until it passes, then test it with `plugin list --json` and `lint` on a sample draft.

3. **Domain specialist overlay**

   > Create a Humanise `specialist-overlay` plugin for `[domain]` extending the `[source-integrity or another core specialist]` playbook. Write an overlay covering terminology, evidence, review flags, and disclosure expectations. Run `plugin verify --json` and repair until it passes.

4. **Unicode and compliance pre-check pack**

   > Scaffold a Humanise plugin for our `[publishing workflow]` with a glossary, protected defined terms, and lint rules for house punctuation and terminology. Add marketplace fields and a `compliance_scope` of `editorial-integrity` and `formatting-hygiene`. Verify and test on `[sample file]`.

5. **Page-specific voice modes**

   > Add a declarative Humanise pack for my website with `profiles` for `landing-hero`, `about-page`, and `product-page`. Each profile should extend `website` or `copywriting`, list preferred plain words, banned hype phrases, required outcome and CTA cues, and a Markdown guidance file. Verify with `plugin verify --json` until it passes, then test `lint --plugin-profile pack-id:mode` on a sample page.

6. **Tier 2 extension scaffold**

   > Create a Humanise extension project with `plugin init --template extension` in `[external directory]`. Keep it outside the public skill folder. Wire `humanise_ext.py` and `mcp_server.py` to import `humanise_api` and `humanise_mcp` from `HUMANISE_HOST_DIR`. Add a sample unified MCP tool that calls `humanise_api.meaning_diff.compare_meaning` and returns structured output. Verify the metadata with `plugin verify --json`.

## What verify catches

- Missing or unknown manifest fields, wrong `schema_version`, wrong `humanise_api`, invalid IDs, and bad semantic versions.
- Malformed JSON, duplicate keys, non-UTF-8 files, oversized manifests or overlays.
- Bad or backtracking-prone regular expressions, rule IDs without a message, both `pattern` and `phrase`, and unsupported lint config keys.
- Missing overlay files, path escapes, symlinks, executable files or forbidden file names anywhere in a declarative pack, blocked invisible or control characters, unsafe regex repetition, and scanner-unsafe wording.
- Extension-tier metadata problems such as missing `cli` or `mcp` starter files.

## Keep the public package clean

Put personal or private plugin folders in `~/.config/humanise/plugins/` or a sibling repository, never inside `skills/humanise/`. Public packaging walks only the public repository, and `--no-plugins` keeps local packs out of deterministic test runs.
