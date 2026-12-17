import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Response, UploadFile, status
from pydantic import BaseModel

from excelrag.api.deps import get_identity, get_ingest_service, get_settings
from excelrag.core.config import Settings
from excelrag.core.errors import FileTooLargeError, UploadDisabledError
from excelrag.core.security import Identity
from excelrag.features.ingest.service import IngestService

router = APIRouter(prefix="/v1/workbooks")


class WorkbookStatus(BaseModel):
    id: uuid.UUID
    name: str
    version: int
    status: str  # queued | processing | ready | failed
    is_current: bool


class UploadResponse(BaseModel):
    workbook_id: uuid.UUID
    status: str


@router.post("", response_model=UploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_workbook(
    file: UploadFile,
    response: Response,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[IngestService, Depends(get_ingest_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    access_groups: Annotated[list[str] | None, Form()] = None,
) -> UploadResponse:
    """202: the file is accepted and queued. 200: the same file was uploaded before."""
    if settings.demo_mode:
        # Refuse before the file is read: strangers must not put files on the host.
        raise UploadDisabledError("uploads are switched off in the public demo")
    # Read one byte over the limit, so an oversized file is refused without reading it all.
    content = await file.read(service.max_bytes + 1)
    if len(content) > service.max_bytes:
        raise FileTooLargeError(f"file is larger than {service.max_bytes} bytes")
    submission = await service.submit(identity, file.filename or "upload", content, access_groups)
    if not submission.created:
        response.status_code = status.HTTP_200_OK
    return UploadResponse(workbook_id=submission.workbook_id, status=submission.status)


@router.get("", response_model=list[WorkbookStatus])
async def list_workbooks(
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[IngestService, Depends(get_ingest_service)],
) -> list[WorkbookStatus]:
    """The caller's files (tenant and access groups), newest first, every version."""
    return [
        WorkbookStatus(
            id=w.id, name=w.name, version=w.version, status=w.status, is_current=w.is_current
        )
        for w in await service.list_workbooks(identity)
    ]


@router.get("/{workbook_id}", response_model=WorkbookStatus)
async def get_workbook_status(
    workbook_id: uuid.UUID,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[IngestService, Depends(get_ingest_service)],
) -> WorkbookStatus:
    workbook = await service.workbook(identity, workbook_id)
    return WorkbookStatus(
        id=workbook.id,
        name=workbook.name,
        version=workbook.version,
        status=workbook.status,
        is_current=workbook.is_current,
    )
