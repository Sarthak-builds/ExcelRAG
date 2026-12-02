from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


def create_engine(database_url: SecretStr) -> AsyncEngine:
    # pool_pre_ping: a dead connection after a database restart is replaced, not reused.
    return create_async_engine(database_url.get_secret_value(), pool_pre_ping=True)
