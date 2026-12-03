import asyncio
import uuid
from collections.abc import AsyncIterator, Callable, Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from testcontainers.community.postgres import PostgresContainer

from excelrag.core.paths import BACKEND_ROOT
from excelrag.db.models import Tenant, User
from excelrag.db.session import create_session_factory

IMAGE = "paradedb/paradedb:0.27.1-pg16"  # the same image as infra/docker-compose.yml


def _alembic(url: str) -> Config:
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return config


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    with PostgresContainer(
        IMAGE, username="excelrag", password="test", dbname="excelrag", driver="psycopg"
    ) as pg:
        yield pg.get_connection_url()


@pytest.fixture(scope="session")
def migrated_url(database_url: str) -> str:
    command.upgrade(_alembic(database_url), "head")
    return database_url


@pytest.fixture
async def engine(migrated_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(migrated_url)
    yield engine
    await engine.dispose()


@pytest.fixture
async def sessions(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return create_session_factory(engine)


@pytest.fixture
async def tenant(sessions: async_sessionmaker[AsyncSession]) -> str:
    """A fresh tenant with one user, so tests do not see each other's data."""
    suffix = uuid.uuid4().hex[:8]
    async with sessions.begin() as session:
        session.add(Tenant(id=f"t-{suffix}", name="Acme"))
        await session.flush()
        session.add(
            User(
                id=f"u-{suffix}",
                tenant_id=f"t-{suffix}",
                email=f"{suffix}@x.in",
                groups=["finance"],
            )
        )
    return f"t-{suffix}"


def pytest_asyncio_loop_factories(
    config: pytest.Config, item: pytest.Item
) -> dict[str, Callable[[], asyncio.AbstractEventLoop]]:
    # psycopg async cannot run on the Windows default (Proactor) loop.
    return {"selector": asyncio.SelectorEventLoop}
