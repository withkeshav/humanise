# Editorial house style example pack

This is a fictional, illustrative declarative plugin pack for Humanise. It contains no executable code.

Validate it with:

```bash
python -B skills/humanise/scripts/humanise.py plugin verify examples/plugins/editorial-house-style
```

Try it with lint and meaning diff:

```bash
HUMANISE_PLUGIN_DIR=examples/plugins python -B skills/humanise/scripts/humanise.py lint draft.md
HUMANISE_PLUGIN_DIR=examples/plugins python -B skills/humanise/scripts/humanise.py plugin list
```
