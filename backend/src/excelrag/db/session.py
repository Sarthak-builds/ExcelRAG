from pydantic import SecretStr
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def create_engine(database_url: SecretStr) -> AsyncEngine:
    # pool_pre_ping: a dead connection after a database restart is replaced, not reused.
    return create_async_engine(database_url.get_secret_value(), pool_pre_ping=True)


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    # expire_on_commit=False: objects stay readable after the commit, with no hidden reload.
    return async_sessionmaker(engine, expire_on_commit=False)
