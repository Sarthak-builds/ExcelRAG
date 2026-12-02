from fastapi import FastAPI

from excelrag.api.routers import health
from excelrag.core.config import Settings
from excelrag.core.logging import configure_logging
from excelrag.core.telemetry import configure_telemetry
from excelrag.db.health import DatabaseCheck, PostgresDatabaseCheck
from excelrag.db.session import create_engine


def create_app(database_check: DatabaseCheck | None = None) -> FastAPI:
    """App factory: tests build their own app with fakes instead of a shared global."""
    app = FastAPI(title="ExcelRAG")
    app.state.database_check = database_check
    app.include_router(health.router)
    return app


def build_app() -> FastAPI:
    """Production wiring. Run with `uvicorn --factory excelrag.api.main:build_app`."""
    settings = Settings()
    configure_logging(settings.log_level)
    engine = create_engine(settings.database_url)
    app = create_app(PostgresDatabaseCheck(engine))
    configure_telemetry(app, service_name="excelrag-api")
    return app
