#!/usr/bin/env python3
"""Compatibility launcher for the Humanise MCP server.

The canonical server lives inside the portable skill so installed skill copies
and packaged plugins carry one implementation. This wrapper keeps the root
`mcp/humanise_mcp.py` path working for repository and Agent Plugins manifests.
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "skills" / "humanise" / "scripts" / "humanise_mcp.py"

if not TARGET.is_file():
    print(f"humanise_mcp: canonical server not found at {TARGET}", file=sys.stderr)
    raise SystemExit(2)

if __name__ == "__main__":
    runpy.run_path(str(TARGET), run_name="__main__")
