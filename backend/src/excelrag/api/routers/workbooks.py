import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, Response, UploadFile, status
from pydantic import BaseModel

from excelrag.api.deps import (
    caller_address,
    get_identity,
    get_ingest_service,
    get_settings,
    get_upload_limiter,
)
from excelrag.api.rate_limit import SlidingWindowLimiter
from excelrag.core.config import Settings
from excelrag.core.errors import FileTooLargeError, UploadDisabledError
from excelrag.core.guest import is_guest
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
    request: Request,
    file: UploadFile,
    response: Response,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[IngestService, Depends(get_ingest_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    upload_limiter: Annotated[SlidingWindowLimiter | None, Depends(get_upload_limiter)],
    access_groups: Annotated[list[str] | None, Form()] = None,
) -> UploadResponse:
    """202: the file is accepted and queued. 200: the same file was uploaded before."""
    if settings.demo_mode and not is_guest(identity):
        # Refuse before the file is read: strangers must not put files on the host.
        raise UploadDisabledError("uploads are switched off in the shared demo: try with your file")
    guest = settings.demo_mode  # in demo mode only guests get here
    if guest and upload_limiter is not None:
        upload_limiter.check(caller_address(request))
    limit = (
        min(service.max_bytes, settings.guest_max_file_mb * 1024 * 1024)
        if guest
        else service.max_bytes
    )
    # Read one byte over the limit, so an oversized file is refused without reading it all.
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise FileTooLargeError(f"file is larger than {limit} bytes")
    name = file.filename or "upload"
    if guest:  # a guest cannot choose groups: the form field is not read
        submission = await service.submit_guest(identity, name, content)
    else:
        submission = await service.submit(identity, name, content, access_groups)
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
