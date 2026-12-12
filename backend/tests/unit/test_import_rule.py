import ast
from pathlib import Path

import excelrag

# ADR-0011: the import rule of the backend, checked on the real source files. A shared package
# imports shared packages only. One test per rule; the feature rules join as the features move.
ROOT = Path(excelrag.__file__).parent
SHARED = {"core", "db", "llm", "access", "formats", "embedding"}


def _imports_of(package: str) -> dict[str, set[str]]:
    """For each file of a top-level package: the top-level `excelrag.*` packages it imports."""
    found: dict[str, set[str]] = {}
    for path in sorted((ROOT / package).rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names: set[str] = set()
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ImportFrom)
                and node.module
                and node.module.startswith("excelrag.")
            ):
                names.add(node.module.split(".")[1])
            elif isinstance(node, ast.Import):
                names |= {
                    a.name.split(".")[1] for a in node.names if a.name.startswith("excelrag.")
                }
        found[str(path.relative_to(ROOT))] = names - {package}
    return found


def test_shared_packages_import_shared_packages_only() -> None:
    broken = {
        f"{file} -> {sorted(names - SHARED)}"
        for package in SHARED
        for file, names in _imports_of(package).items()
        if names - SHARED
    }
    assert not broken, "\n".join(sorted(broken))
