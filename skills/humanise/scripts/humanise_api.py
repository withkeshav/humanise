#!/usr/bin/env python3
"""Stable Python composition facade for Humanise.

External extensions can add ``skills/humanise/scripts`` to ``sys.path`` and
import this module, or import the individual modules directly. All functions
are pure standard-library Python and perform no network requests.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
sys.dont_write_bytecode = True

import disclosure  # noqa: E402
import docx_redline  # noqa: E402
import hygiene  # noqa: E402
import integrity_check  # noqa: E402
import lint  # noqa: E402
import meaning_diff  # noqa: E402
import metadata_check  # noqa: E402
import plugin_host  # noqa: E402
import similarity  # noqa: E402

API_VERSION = "1"

__all__ = [
    "API_VERSION",
    "lint",
    "meaning_diff",
    "integrity_check",
    "disclosure",
    "docx_redline",
    "hygiene",
    "metadata_check",
    "similarity",
    "plugin_host",
]


def load_plugin_host(no_plugins: bool = False):
    """Load the declarative plugin host using the current environment."""
    return plugin_host.load_host(no_plugins=no_plugins)


def mcp_server():
    """Import and return the public MCP server module."""
    import humanise_mcp  # noqa: PLC0415
    return humanise_mcp


def get_tool_definitions(host=None):
    """Return the public MCP tool definitions."""
    return mcp_server().get_tool_definitions(host=host)


def dispatch_tool(name: str, arguments: dict, host=None):
    """Dispatch a public MCP tool call."""
    return mcp_server().dispatch_tool(name, arguments, host=host)
