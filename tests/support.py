import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "humanise"
LINT_PATH = SKILL_DIR / "scripts" / "lint.py"
INSTALL_PATH = ROOT / "scripts" / "install.py"
SIZE_SCRIPT = ROOT / "scripts" / "check_sizes.py"
FIXTURES = ROOT / "tests" / "fixtures"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lint = load_module("humanise_lint", LINT_PATH)
installer = load_module("humanise_install", INSTALL_PATH)
sizes = load_module("humanise_check_sizes", SIZE_SCRIPT)
