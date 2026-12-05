from collections.abc import Callable

from excelrag.eval.ablations import evidence_refs
from excelrag.eval.evidence import EvidenceRef
from excelrag.eval.pipeline import Pipeline, PipelineResult, User
from excelrag.retrieval.filters import SearchFilter
from excelrag.retrieval.retriever import Retriever
from excelrag.services.answer_service import AnswerService


def build_answer_pipeline(
    retriever: Retriever,
    service: AnswerService,
    key_of: Callable[[str], str],
    tenant_id: str,
) -> Pipeline:
    """Retrieval and generation, scored together. The stages come from the one search the
    answer is built on, so retrieval metrics and answer metrics describe the same run."""

    async def pipeline(question: str, user: User) -> PipelineResult:
        found = await retriever.search(
            question, SearchFilter(tenant_id=tenant_id, groups=user.groups)
        )
        answer = await service.answer_from(question, found)
        prompt_sources = [
            EvidenceRef(
                workbook=key_of(s.workbook_id),
                sheet=s.sheet,
                row_start=s.row_start,
                row_end=s.row_end,
            )
            for s in answer.sources
        ]
        return PipelineResult(
            answer=answer.text,
            declined=answer.declined,
            stages={name: evidence_refs(h, key_of) for name, h in found.stages.items()},
            prompt_sources=prompt_sources,
        )

    return pipeline
