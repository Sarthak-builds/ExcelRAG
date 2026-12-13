from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel

from excelrag.access.rule import SearchFilter
from excelrag.api.deps import get_conversation_service, get_identity, get_query_service
from excelrag.core.security import Identity
from excelrag.features.query.services.conversation_service import ConversationService
from excelrag.features.query.services.query_service import QueryOutcome, QueryService

router = APIRouter(prefix="/v1")


class QueryRequest(BaseModel):
    question: str  # tenant and groups come from the token only, never from the body
    thread_id: str | None = None  # a follow-up in an earlier conversation; none = a new one


class SourceOut(BaseModel):
    kind: str  # rows | sql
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
    route: str  # LOOKUP | AGGREGATE | HYBRID | OUT_OF_SCOPE
    sql_ok: (
        bool | None
    )  # None: no SQL was tried; False: it failed (a HYBRID answer then used rows only)
    thread_id: str | None  # send it back with the next question; none when memory is off


@router.post("/query", response_model=QueryResponse)
async def query(
    body: QueryRequest,
    identity: Annotated[Identity, Depends(get_identity)],
    service: Annotated[QueryService, Depends(get_query_service)],
    conversations: Annotated[ConversationService | None, Depends(get_conversation_service)],
) -> QueryResponse:
    if conversations is not None:
        talked = await conversations.ask(body.question, identity, body.thread_id)
        return _response(talked.outcome, talked.thread_id)
    if body.thread_id is not None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "conversation memory is off")
    user = SearchFilter(tenant_id=identity.tenant_id, groups=identity.groups)
    return _response(await service.answer(body.question, user), None)


@router.delete("/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def forget_thread(
    thread_id: str,
    identity: Annotated[Identity, Depends(get_identity)],
    conversations: Annotated[ConversationService | None, Depends(get_conversation_service)],
) -> Response:
    if conversations is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "conversation memory is off")
    await conversations.forget(thread_id, identity)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _response(outcome: QueryOutcome, thread_id: str | None) -> QueryResponse:
    result = outcome.result
    return QueryResponse(
        answer=result.text,
        declined=result.declined,
        decline_reason=result.decline_reason,
        sources=[
            SourceOut(
                kind=s.kind,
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
        route=outcome.route.route,
        sql_ok=outcome.sql_ok,
        thread_id=thread_id,
    )
