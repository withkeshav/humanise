# Copywriting and website audit example pack

Fictional declarative pack showing named page modes and the universal direct-copy baseline. It contains no executable code.

```bash
python -B skills/humanise/scripts/humanise.py plugin verify examples/plugins/copywriting-website-audit --json
HUMANISE_PLUGIN_DIR=examples/plugins python -B skills/humanise/scripts/humanise.py lint page.md --plugin-profile copywriting-website-audit:landing-hero
python -B skills/humanise/scripts/humanise.py plugin profile copywriting-website-audit:landing-hero
```
