from collections.abc import Callable

from excelrag.access.rule import SearchFilter
from excelrag.features.evaluate.eval.ablations import evidence_refs
from excelrag.features.evaluate.eval.evidence import prompt_refs
from excelrag.features.evaluate.eval.pipeline import Pipeline, PipelineResult, User
from excelrag.features.query.services.query_service import QueryService


def build_query_pipeline(
    service: QueryService, key_of: Callable[[str], str], tenant_id: str = "acme"
) -> Pipeline:
    """Ablation A4: router, search, SQL tool and answer. The route and the SQL outcome are
    recorded so the report can show routing accuracy and SQL success."""

    async def pipeline(question: str, user: User) -> PipelineResult:
        outcome = await service.answer(
            question, SearchFilter(tenant_id=tenant_id, groups=user.groups)
        )
        result = outcome.result
        stages = (
            {name: evidence_refs(hits, key_of) for name, hits in outcome.found.stages.items()}
            if outcome.found
            else {}
        )
        return PipelineResult(
            answer=result.text,
            declined=result.declined,
            stages=stages,
            prompt_sources=prompt_refs(result.sources, key_of),
            route=outcome.route.route,
            sql_ok=outcome.sql_ok,
        )

    return pipeline
