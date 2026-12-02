from typing import Protocol

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine


class DatabaseCheck(Protocol):
    """Answers one question: can we reach the database right now?"""

    async def is_up(self) -> bool: ...


class PostgresDatabaseCheck:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def is_up(self) -> bool:
        try:
            async with self._engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except (SQLAlchemyError, OSError):
            return False
        return True


class FakeDatabaseCheck:
    def __init__(self, is_up: bool) -> None:
        self._is_up = is_up

    async def is_up(self) -> bool:
        return self._is_up
