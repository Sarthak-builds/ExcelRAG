from alembic import context
from sqlalchemy import create_engine

from excelrag.db.models import Base

target_metadata = Base.metadata


def _url() -> str:
    # Tests pass their own URL through the config; otherwise the app settings decide.
    given = context.config.get_main_option("sqlalchemy.url")
    if given:
        return given
    from excelrag.core.config import Settings

    return Settings().database_url.get_secret_value()


def run_migrations_online() -> None:
    engine = create_engine(_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
