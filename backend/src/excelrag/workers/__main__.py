import asyncio
import functools
import signal
import sys

from excelrag.core.config import Settings
from excelrag.core.logging import configure_logging
from excelrag.db.session import create_engine, create_session_factory
from excelrag.embedding.embedder import SentenceTransformerEmbedder
from excelrag.features.ingest.chunking.tokens import HfTokenCounter
from excelrag.workers.ingest_worker import process_next
from excelrag.workers.runner import run_worker


async def _main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    sessions = create_session_factory(create_engine(settings.database_url))
    embedder = SentenceTransformerEmbedder(
        settings.embedding_model, settings.embedding_dimensions, settings.model_cache_dir
    )
    step = functools.partial(
        process_next,
        sessions,
        embedder,
        HfTokenCounter(settings.embedding_model),
        budget=settings.chunk_token_budget,
        overlap=settings.chunk_overlap_rows,
        tables_dir=settings.tables_dir,
    )
    task = asyncio.create_task(run_worker(step))
    if sys.platform != "win32":
        # Docker stops a container with SIGTERM; cancel turns it into a clean stop.
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, task.cancel)
    await task


if __name__ == "__main__":
    # psycopg async cannot run on the Windows default (Proactor) loop.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(_main(), loop_factory=loop_factory)
