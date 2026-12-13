from pathlib import Path
from typing import Any

from excelrag.core.paths import REPO_ROOT
from excelrag.core.tracing import Tracing
from excelrag.embedding.embedder import FakeEmbedder
from excelrag.features.query.orchestration.answer_graph import AnswerNodes, build_answer_graph
from excelrag.features.query.orchestration.query_graph import QueryNodes, build_query_graph
from excelrag.features.query.retrieval.index import FakeKeywordIndex, FakeVectorIndex
from excelrag.features.query.retrieval.retriever import Retriever
from excelrag.features.query.routing.router import Router
from excelrag.llm.fake import FakeLLM

DIAGRAM_FILE = REPO_ROOT / "docs" / "query-graph.md"


def mermaid() -> str:
    """The query graph with the answer graph drawn inside it (a subgraph), as Mermaid text."""
    llm = FakeLLM([])
    answer: Any = build_answer_graph(
        AnswerNodes(llm, model="", pricing=None, tracing=Tracing(), decline_threshold=None)
    )

    async def no_tables(user: Any) -> list[Any]:
        return []

    retriever = Retriever(FakeEmbedder(8), FakeVectorIndex([]), FakeKeywordIndex([]))
    nodes = QueryNodes(Router(None), retriever, llm, no_tables, None, Tracing())
    query: Any = build_query_graph(nodes, answer)
    return str(query.get_graph(xray=True).draw_mermaid())


def write(path: Path = DIAGRAM_FILE) -> Path:
    text = (
        "# Query graph\n\nMade by `make graph` from the real graphs (ADR-0009). "
        "Do not edit by hand.\n\n```mermaid\n" + mermaid() + "```\n"
    )
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


if __name__ == "__main__":
    write()
