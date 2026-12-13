import argparse
import sys

from excelrag.core.logging import configure_logging
from excelrag.features.evaluate.demo.files import DEMO_DIR, write_json
from excelrag.features.evaluate.demo.static_data import build_eval_files, build_static


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(prog="python -m excelrag.features.evaluate.demo")
    parser.add_argument(
        "--retrieval",
        action="store_true",
        help="also record search stages (needs Postgres + bge-m3)",
    )
    args = parser.parse_args(argv)
    configure_logging("INFO")
    summary = build_static()
    write_json(DEMO_DIR / "static.json", summary)
    build_eval_files(DEMO_DIR)
    if args.retrieval:
        import asyncio

        from excelrag.features.evaluate.demo.retrieval_data import build_retrieval

        loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
        asyncio.run(build_retrieval(), loop_factory=loop_factory)


if __name__ == "__main__":
    main(sys.argv[1:])
