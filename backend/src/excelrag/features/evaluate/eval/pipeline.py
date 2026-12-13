from collections.abc import Awaitable, Callable

from pydantic import BaseModel, Field

from excelrag.features.evaluate.eval.evidence import EvidenceRef
from excelrag.features.query.retrieval.retriever import (
    FINAL_STAGE,  # the scored stage; others are only recorded
)

__all__ = ["FINAL_STAGE", "Pipeline", "PipelineResult", "User"]


class User(BaseModel):
    groups: list[str]


class PipelineResult(BaseModel):
    answer: str | None = None
    declined: bool = False
    # Stage name -> candidates, e.g. "bm25", "vector", "fused", "reranked", "final".
    stages: dict[str, list[EvidenceRef]] = Field(default_factory=dict)
    # What was put in the prompt. The leak check looks at these (CLAUDE.md §10).
    prompt_sources: list[EvidenceRef] = Field(default_factory=list)
    route: str | None = None  # set by pipelines that route (A4)
    sql_ok: bool | None = None  # None: no SQL was tried


# Any system under test: from the stub to the full pipeline. Async, because the real ones do I/O.
Pipeline = Callable[[str, User], Awaitable[PipelineResult]]
