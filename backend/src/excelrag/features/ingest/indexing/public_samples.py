from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# The only code that sets `is_public` (ADR-0012). No API route calls it: it runs from a command
# line, so a visitor can never make a file public.
_TABLES = ("workbooks", "chunks", "workbook_tables")


async def mark_tenant_public(sessions: async_sessionmaker[AsyncSession], tenant_id: str) -> None:
    """Make every workbook of one tenant readable from all tenants (the group check still applies).

    A file uploaded after this call is private again: the flag is set on rows, not on the tenant.
    """
    async with sessions.begin() as session:
        for table in _TABLES:
            await session.execute(
                text(f"UPDATE {table} SET is_public = true WHERE tenant_id = :tenant_id"),  # noqa: S608
                {"tenant_id": tenant_id},
            )
