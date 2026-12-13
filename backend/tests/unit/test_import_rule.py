import ast
from pathlib import Path

import pytest

import excelrag

# ADR-0011: the import rule of the backend, checked on the real source files.
ROOT = Path(excelrag.__file__).parent
SHARED = {"core", "db", "llm", "access", "formats", "embedding"}
ENTRY_POINTS = {"api", "workers", "mcp_server", "cli", "__init__", "__main__"}


def _unit_of(parts: tuple[str, ...]) -> str:
    """The package a path or module belongs to: `features.ingest`, `core`, `cli`, ..."""
    if parts[0] == "features" and len(parts) > 1:
        return f"features.{parts[1]}"
    return Path(parts[0]).stem


def _imports_by_unit() -> dict[str, dict[str, set[str]]]:
    """unit -> file -> the units it imports (never itself)."""
    found: dict[str, dict[str, set[str]]] = {}
    for path in sorted(ROOT.rglob("*.py")):
        rel = path.relative_to(ROOT)
        unit = _unit_of(rel.parts)
        names: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            modules = []
            if isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            elif isinstance(node, ast.Import):
                modules = [a.name for a in node.names]
            for module in modules:
                if module.startswith("excelrag."):
                    names.add(_unit_of(tuple(module.split(".")[1:])))
        found.setdefault(unit, {})[str(rel)] = names - {unit}
    return found


def _breaks(unit: str, allowed: set[str]) -> list[str]:
    files = _imports_by_unit().get(unit, {})
    assert files, f"{unit} has no files: the move has not happened"
    return sorted(f"{file} -> {sorted(n - allowed)}" for file, n in files.items() if n - allowed)


def test_shared_packages_import_shared_packages_only() -> None:
    assert not [b for unit in SHARED for b in _breaks(unit, SHARED)]


@pytest.mark.parametrize("feature", ["ingest", "query"])
def test_a_feature_imports_shared_packages_only(feature: str) -> None:
    assert not _breaks(f"features.{feature}", SHARED)


@pytest.mark.parametrize("feature", ["ingest", "query"])
def test_only_entry_points_and_evaluate_import_a_feature(feature: str) -> None:
    unit = f"features.{feature}"
    allowed = ENTRY_POINTS | {unit, "features.evaluate"}
    users = {
        name
        for name, files in _imports_by_unit().items()
        if any(unit in names for names in files.values())
    }
    assert users <= allowed, sorted(users - allowed)


def test_evaluate_feature_imports_shared_packages_and_the_other_features_only() -> None:
    assert not _breaks("features.evaluate", SHARED | {"features.ingest", "features.query"})


def test_the_top_level_holds_shared_packages_entry_points_and_features_only() -> None:
    top = {p.stem for p in ROOT.iterdir() if p.suffix == ".py" or p.is_dir()} - {"__pycache__"}
    expected = SHARED | (ENTRY_POINTS - {"__main__"}) | {"features"}
    assert top == expected, sorted(top ^ expected)
