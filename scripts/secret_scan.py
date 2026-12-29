"""Report hard-coded Dhan settings in Python files without printing their values.

This narrow check covers literal assignments. It does not inspect environment
files, binary assets, generated strings, or Git history.
"""
from __future__ import annotations

import ast
from pathlib import Path

SETTINGS = {"DHAN_ACCESS_TOKEN", "DHAN_API_KEY", "DHAN_API_SECRET"}
EXCLUDED = {".git", ".venv", "venv", "node_modules", "__pycache__"}


def scan(root: Path) -> list[tuple[str, Path, int]]:
    findings = []
    for path in sorted(root.rglob("*.py")):
        if path.is_symlink() or EXCLUDED.intersection(path.relative_to(root).parts):
            continue
        tree = ast.parse(path.read_bytes(), filename=str(path))
        for statement in ast.walk(tree):
            if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
                continue
            value = statement.value
            if not isinstance(value, ast.Constant) or not isinstance(value.value, str) or not value.value:
                continue
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            if any(isinstance(target, ast.Name) and target.id in SETTINGS for target in targets):
                findings.append(("secret_env_assignment", path, statement.lineno))
    return findings


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    issues = scan(root)
    for label, path, line in issues:
        print(f"{path.relative_to(root)}:{line} {label}")
    raise SystemExit(int(bool(issues)))
