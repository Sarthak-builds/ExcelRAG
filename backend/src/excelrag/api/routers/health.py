from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from excelrag.api.deps import get_database_check
from excelrag.db.health import DatabaseCheck

router = APIRouter()


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    """Liveness only: no database call, so a database outage does not restart the process."""
    return {"status": "ok"}


@router.get("/readyz")
async def readyz(
    response: Response, database: Annotated[DatabaseCheck, Depends(get_database_check)]
) -> dict[str, str]:
    """Readiness: 503 tells the orchestrator to stop sending traffic until the database is back."""
    if not await database.is_up():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unavailable", "reason": "database"}
    return {"status": "ok"}
