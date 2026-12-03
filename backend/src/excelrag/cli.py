import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from excelrag.core.errors import FileRejectedError
from excelrag.ingestion.inspection import render_inspection
from excelrag.ingestion.pipeline import parse_workbook


def _inspect(path: Path) -> int:
    if not path.is_file():
        sys.stderr.write(f"File not found: {path}\n")
        return 2
    try:
        parsed = parse_workbook(path)
    except FileRejectedError as error:
        sys.stderr.write(f"Rejected: {error}\n")
        return 1
    sys.stdout.write(render_inspection(parsed))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="excelrag")
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="print the schema cards of a workbook")
    inspect.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    return _inspect(args.path)


if __name__ == "__main__":
    sys.exit(main())
