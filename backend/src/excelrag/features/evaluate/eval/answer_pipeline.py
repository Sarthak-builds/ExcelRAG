from collections.abc import Callable

from excelrag.access.rule import SearchFilter
from excelrag.features.evaluate.eval.ablations import evidence_refs
from excelrag.features.evaluate.eval.evidence import prompt_refs
from excelrag.features.evaluate.eval.pipeline import Pipeline, PipelineResult, User
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.services.answer_service import AnswerService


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
        return PipelineResult(
            answer=answer.text,
            declined=answer.declined,
            stages={name: evidence_refs(h, key_of) for name, h in found.stages.items()},
            prompt_sources=prompt_refs(answer.sources, key_of),
        )

    return pipeline
