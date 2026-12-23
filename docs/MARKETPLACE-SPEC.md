# Humanise static plugin registry specification

Version `0.1.6` reserves marketplace-ready metadata and a static registry format so a community plugin marketplace can launch later without breaking existing packs. Humanise itself performs no plugin downloads, network requests, or automatic updates.

## Registry schema

The registry is a static JSON document validated by [`schemas/registry.schema.json`](../schemas/registry.schema.json). It can be served from GitHub Pages or any static host.

```json
{
  "schema_version": 1,
  "registry_name": "Humanise community plugins",
  "description": "Static registry of reviewed declarative packs and extension metadata.",
  "updated": "2026-12-23",
  "plugins": [
    {
      "id": "com.acme.editorial-style",
      "name": "ACME editorial style",
      "version": "1.0.0",
      "tier": "declarative",
      "description": "House glossary, protected terms, and lint rules.",
      "author": {"name": "ACME Editorial", "url": "https://example.com"},
      "license": "MIT",
      "homepage": "https://example.com/plugins/editorial-style",
      "repository": "https://example.com/acme/editorial-style",
      "tags": ["glossary", "house-style"],
      "compliance_scope": ["domain-glossary", "house-style"],
      "min_humanise_version": "0.1.6",
      "path": "packs/com.acme.editorial-style",
      "manifest_url": "https://example.com/registry/packs/com.acme.editorial-style/plugin.json",
      "tier_scope": "domain-glossary, house-style",
      "verified_with": "Humanise 0.1.6; plugin verify PASS; Hermes wording gate safe",
      "hermes_wording_gate": "safe",
      "maintainer": "ACME Editorial",
      "deprecated": false
    }
  ]
}
```

Required per-plugin fields: `id`, `name`, `version`, `tier`, `description`, `license`, `path`, `manifest_url`, and `tier_scope`. Optional fields include `author`, `homepage`, `repository`, `tags`, `compliance_scope`, `min_humanise_version`, `verified_with`, `hermes_wording_gate`, `maintainer`, and `deprecated`.

## Submission and trust rules

1. **Declarative packs are auditable data.** A `declarative` entry must contain only `plugin.json` and referenced Markdown or data files. It must pass:

   ```bash
   python -B skills/humanise/scripts/humanise.py plugin verify <pack-path> --json
   ```

   No executable files, forbidden file names, path escapes, symlinks, blocked invisible or control characters, unsafe regex repetition, duplicate JSON keys, or scanner-unsafe wording are allowed.

2. **Required metadata.** Every entry supplies `id`, `version`, `description`, `license`, `author` or maintainer contact, `tier`, `compliance_scope`, `path`, and a static `manifest_url`. `id` is a lowercase slug or reverse-domain identifier and must be unique in the registry.

3. **License check.** Only packs with an explicit licence accepted by the registry are listed. The registry records the licence string from the pack manifest.

4. **Automated gates.** Submission checks run `plugin verify --json`, confirm the manifest against [`schemas/plugin.schema.json`](../schemas/plugin.schema.json), run the public scanner-safe wording guard, and confirm `humanise_api` is `"1"` and `min_humanise_version` is compatible with the registry's supported humanise version.

5. **Extension entries are metadata only.** A `tier: "extension"` entry describes an external CLI or MCP project. The registry lists its metadata and points to its own repository and licence. It does not bundle, execute, or install extension code. Users review and run extension code themselves.

6. **Hermes wording gate.** Declarative packs are checked against the same wording deny-list used by public shipped files. Registry entries record the gate result in `hermes_wording_gate` (`safe`, `pending`, or `not_required` for extension metadata). A pack that fails the gate is not listed as `safe`.

7. **No silent updates.** Humanise does not read the registry or download packs. A future opt-in browser or installer may display the registry, but installation remains a user action that copies or links a pack folder and verifies it locally.

8. **Removal and deprecation.** Maintainers may mark an entry `deprecated: true` while keeping it listed for a transition period, or remove it for licence, security, or verification failures. Users keep local copies; removal from the registry does not reach into local folders.

## Versioning

The registry `schema_version` is `1`. New optional fields may be added in a backwards-compatible way. Breaking changes require a new schema version and a migration note. Plugin manifests keep `schema_version: 1` and `humanise_api: "1"` until a breaking host API change is approved.
