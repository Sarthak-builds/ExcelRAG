import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from excelrag.core.errors import FileRejectedError
from excelrag.features.ingest.ingestion.inspection import render_inspection
from excelrag.features.ingest.ingestion.pipeline import parse_workbook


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


def _purge_threads() -> int:
    """Delete conversations idle longer than THREAD_TTL_DAYS. Meant for a daily job."""
    import asyncio
    from datetime import timedelta

    from excelrag.core.config import Settings
    from excelrag.features.query.orchestration.thread import postgres_thread_memory

    settings = Settings()

    async def run() -> int:
        async with postgres_thread_memory(settings.database_url.get_secret_value()) as memory:
            return await memory.purge(timedelta(days=settings.thread_ttl_days))

    # psycopg async cannot run on the Windows default (Proactor) loop.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    deleted = asyncio.run(run(), loop_factory=loop_factory)
    sys.stdout.write(f"Deleted {deleted} idle conversation(s).\n")
    return 0


def _purge_guests() -> int:
    """Delete expired guests now (rows, files, memory). The worker does it hourly in demo mode."""
    import asyncio

    from excelrag.core.config import Settings
    from excelrag.db.session import create_engine, create_session_factory
    from excelrag.workers.guest_cleanup import cleanup_guests

    settings = Settings()

    async def run() -> int:
        return await cleanup_guests(
            settings, create_session_factory(create_engine(settings.database_url))
        )

    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    deleted = asyncio.run(run(), loop_factory=loop_factory)
    sys.stdout.write(f"Deleted {deleted} expired guest(s).\n")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="excelrag")
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="print the schema cards of a workbook")
    inspect.add_argument("path", type=Path)
    commands.add_parser("purge-threads", help="delete conversations idle longer than the limit")
    commands.add_parser("purge-guests", help="delete guests older than GUEST_TTL_HOURS")
    args = parser.parse_args(argv)
    if args.command == "purge-threads":
        return _purge_threads()
    if args.command == "purge-guests":
        return _purge_guests()
    return _inspect(args.path)


if __name__ == "__main__":
    sys.exit(main())
