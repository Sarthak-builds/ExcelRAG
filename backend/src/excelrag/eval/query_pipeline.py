from collections.abc import Callable

from excelrag.eval.ablations import evidence_refs
from excelrag.eval.evidence import EvidenceRef
from excelrag.eval.pipeline import Pipeline, PipelineResult, User
from excelrag.retrieval.filters import SearchFilter
from excelrag.services.query_service import QueryService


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
        prompt_sources = [
            EvidenceRef(
                workbook=key_of(s.workbook_id),
                sheet=s.sheet,
                row_start=s.row_start,
                row_end=s.row_end,
            )
            for s in result.sources
            if s.kind == "rows"  # the SQL result is not a sheet: the leak check is for row-groups
        ]
        return PipelineResult(
            answer=result.text,
            declined=result.declined,
            stages=stages,
            prompt_sources=prompt_sources,
            route=outcome.route.route,
            sql_ok=outcome.sql_ok,
        )

    return pipeline
