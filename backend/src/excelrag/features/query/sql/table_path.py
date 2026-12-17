from pathlib import Path, PureWindowsPath


def resolve_table_path(stored: str, tables_dir: Path) -> Path:
    """Where a table file is on this machine.

    Rows written on another machine hold that machine's absolute path (`C:\\...` or `/home/...`).
    The file's identity is its last two parts, `<workbook_id>/<file>`, so we keep those and add
    our own `tables_dir`. A relative path of the same shape works the same way.
    """
    # PureWindowsPath splits both `\` and `/`, so one rule reads every stored form.
    parts = PureWindowsPath(stored).parts[-2:]
    return tables_dir.joinpath(*parts)
