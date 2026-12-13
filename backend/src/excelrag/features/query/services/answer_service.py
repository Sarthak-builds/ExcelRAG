from typing import Any

from excelrag.access.rule import SearchFilter
from excelrag.core.errors import GraphStateError
from excelrag.core.tracing import Tracing
from excelrag.features.query.generation.prompt import PromptSource, to_sources
from excelrag.features.query.generation.result import AnswerResult
from excelrag.features.query.orchestration.answer_graph import AnswerNodes, build_answer_graph
from excelrag.features.query.orchestration.state import QueryState
from excelrag.features.query.retrieval.retriever import FINAL_STAGE, RetrievalResult, Retriever
from excelrag.llm.base import LLMClient, Usage
from excelrag.llm.pricing import Pricing


class AnswerService:
    """Question in, cited answer out. Search, then `answer_graph` (prompt, model, verifier,
    one retry, decline). The rules are in `generation/`; the flow is in `orchestration/`."""

    def __init__(
        self,
        retriever: Retriever,
        llm: LLMClient,
        *,
        model: str = "",
        pricing: Pricing | None = None,
        tracing: Tracing | None = None,
        decline_threshold: float | None = None,
    ) -> None:
        self._retriever = retriever
        nodes = AnswerNodes(
            llm,
            model=model,
            pricing=pricing,
            tracing=tracing or Tracing(),
            decline_threshold=decline_threshold,
        )
        self._graph: Any = build_answer_graph(nodes)

    @property
    def graph(self) -> Any:
        """The compiled `answer_graph`, so `QueryService` can use it as a subgraph."""
        return self._graph

    async def answer(self, question: str, user: SearchFilter) -> AnswerResult:
        return await self.answer_from(question, await self._retriever.search(question, user))

    async def answer_from(self, question: str, found: RetrievalResult) -> AnswerResult:
        """Answer from a search that was already done (the eval keeps the stages of the search)."""
        final = found.stages[FINAL_STAGE]
        top = final[0].score if final else None
        return await self.answer_from_sources(question, to_sources(final), top_score=top)

    async def answer_from_sources(
        self,
        question: str,
        sources: list[PromptSource],
        extra_usage: Usage | None = None,
        top_score: float | None = None,
    ) -> AnswerResult:
        """Answer from sources chosen by the caller (row-groups, a SQL result, or both)."""
        state = QueryState(
            question=question,
            sources=sources,
            top_score=top_score,
            usage=extra_usage or Usage(),  # tokens already spent (for example on the SQL)
        )
        final = QueryState.model_validate(await self._graph.ainvoke(state))
        if final.result is None:  # every path of the graph ends with a result
            raise GraphStateError("the answer graph ended without a result")
        return final.result
