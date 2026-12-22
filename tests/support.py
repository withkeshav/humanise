import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "humanise"
LINT_PATH = SKILL_DIR / "scripts" / "lint.py"
MEANING_DIFF_PATH = SKILL_DIR / "scripts" / "meaning_diff.py"
INTEGRITY_CHECK_PATH = SKILL_DIR / "scripts" / "integrity_check.py"
HOOK_RUNNER_PATH = SKILL_DIR / "scripts" / "hook_runner.py"
DISCLOSURE_PATH = SKILL_DIR / "scripts" / "disclosure.py"
DOCX_REDLINE_PATH = SKILL_DIR / "scripts" / "docx_redline.py"
HUMANISE_CLI_PATH = SKILL_DIR / "scripts" / "humanise.py"
MCP_SERVER_PATH = SKILL_DIR / "scripts" / "humanise_mcp.py"
MCP_PATH = ROOT / "mcp" / "humanise_mcp.py"
INSTALL_PATH = ROOT / "scripts" / "install.py"
SIZE_SCRIPT = ROOT / "scripts" / "check_sizes.py"
FIXTURES = ROOT / "tests" / "fixtures"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lint = load_module("humanise_lint", LINT_PATH)
meaning_diff = load_module("humanise_meaning_diff", MEANING_DIFF_PATH)
integrity_check = load_module("humanise_integrity_check", INTEGRITY_CHECK_PATH)
installer = load_module("humanise_install", INSTALL_PATH)
sizes = load_module("humanise_check_sizes", SIZE_SCRIPT)
