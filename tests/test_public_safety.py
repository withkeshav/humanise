import ast
import unittest
from pathlib import Path

from support import SKILL_DIR

SCRIPTS_DIR = SKILL_DIR / "scripts"
NETWORK_MODULES = {"urllib", "http", "socket", "requests", "ssl", "ftplib", "smtplib", "telnetlib", "xmlrpc"}
DYNAMIC_MODULES = {"importlib", "runpy", "subprocess"}


class PublicScriptSafetyTests(unittest.TestCase):
    def test_public_scripts_have_zero_network_imports(self):
        for path in sorted(SCRIPTS_DIR.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module.split(".")[0]]
                else:
                    continue
                for name in names:
                    self.assertNotIn(name, NETWORK_MODULES, f"{path.name}: network import {name}")

    def test_plugin_host_is_declarative_and_does_not_load_or_spawn_code(self):
        path = SCRIPTS_DIR / "plugin_host.py"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, {"eval", "exec", "compile"}, f"plugin_host.py calls {node.func.id}")
                elif isinstance(node.func, ast.Attribute):
                    self.assertNotIn(node.func.attr, {"system", "popen"}, f"plugin_host.py calls {node.func.attr}")
        self.assertFalse(imported & DYNAMIC_MODULES, f"plugin_host.py imports {sorted(imported & DYNAMIC_MODULES)}")
        self.assertTrue(imported <= {"__future__", "argparse", "json", "os", "re", "sys", "pathlib", "unicodedata", "lint"}, sorted(imported))


if __name__ == "__main__":
    unittest.main()
