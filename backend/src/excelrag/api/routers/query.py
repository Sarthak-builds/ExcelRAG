from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from excelrag.api.deps import get_answer_service, get_identity
from excelrag.core.security import Identity
from excelrag.retrieval.filters import SearchFilter
from excelrag.services.answer_service import AnswerService

router = APIRouter(prefix="/v1")


class QueryRequest(BaseModel):
    question: str  # nothing else is read: tenant and groups come from the token only


class SourceOut(BaseModel):
    label: str  # S1, S2: what `[S1]` in the answer points at
    workbook: str
    sheet: str
    row_start: int
    row_end: int
    version: int


class QueryResponse(BaseModel):
    answer: str
    declined: bool
    decline_reason: str | None
    sources: list[SourceOut]
    regenerated: bool


@router.post("/query", response_model=QueryResponse)
async def query(
    body: QueryRequest,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[AnswerService, Depends(get_answer_service)],
) -> QueryResponse:
    user = SearchFilter(tenant_id=identity.tenant_id, groups=identity.groups)
    result = await service.answer(body.question, user)
    return QueryResponse(
        answer=result.text,
        declined=result.declined,
        decline_reason=result.decline_reason,
        sources=[
            SourceOut(
                label=s.label,
                workbook=s.workbook_name,
                sheet=s.sheet,
                row_start=s.row_start,
                row_end=s.row_end,
                version=s.version,
            )
            for s in result.sources
        ],
        regenerated=result.regenerated,
    )
