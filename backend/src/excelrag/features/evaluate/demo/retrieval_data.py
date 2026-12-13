"""Record what the search stages return for every eval question (real database, real bge-m3)."""

import json
from pathlib import Path
from typing import Any

from excelrag.access.rule import SearchFilter
from excelrag.core.config import Settings
from excelrag.core.paths import QUESTIONS_FILE, SYNTH_OUT_DIR
from excelrag.db.session import create_engine, create_session_factory
from excelrag.embedding.embedder import SentenceTransformerEmbedder
from excelrag.features.evaluate.demo.files import DEMO_DIR, write_json
from excelrag.features.evaluate.eval.ablations import build_retriever
from excelrag.features.evaluate.eval.dataset import load_questions
from excelrag.features.evaluate.eval.evidence import EvidenceRef
from excelrag.features.evaluate.eval.loader import EVAL_TENANT, load_corpus
from excelrag.features.evaluate.eval.question import Question
from excelrag.features.ingest.chunking.tokens import HfTokenCounter
from excelrag.features.query.retrieval.index import Hit
from excelrag.features.query.retrieval.query import normalise_query
from excelrag.features.query.retrieval.retriever import Retriever, RetrieverConfig
from excelrag.features.query.routing.router import Router

_SHOWN = 10  # hits per stage in the recording
_SNIPPET = 700


def _hit_json(rank: int, hit: Hit, key: str, needed: list[EvidenceRef]) -> dict[str, Any]:
    ref = EvidenceRef(workbook=key, sheet=hit.sheet, row_start=hit.row_start, row_end=hit.row_end)
    return {
        "rank": rank,
        "workbook": key,
        "sheet": hit.sheet,
        "row_start": hit.row_start,
        "row_end": hit.row_end,
        "version": hit.version,
        "score": round(hit.score, 5),
        "text": hit.text[:_SNIPPET],
        "gold": any(ref.overlaps(n) for n in needed),
    }


async def _question_json(
    q: Question,
    retriever: Retriever,
    router: Router,
    keys: dict[str, str],
) -> dict[str, Any]:
    found = await retriever.search(
        q.question, SearchFilter(tenant_id=EVAL_TENANT, groups=q.user_groups)
    )
    decision = await router.route(q.question)
    query = normalise_query(q.question)
    stages = {
        name: [
            _hit_json(i, h, keys[h.workbook_id], q.needed_evidence)
            for i, h in enumerate(hits[:_SHOWN], 1)
        ]
        for name, hits in found.stages.items()
    }
    return {
        "id": q.id,
        "route": decision.model_dump(),
        "query": query.model_dump(),
        "stages": stages,
        "gold_rank": {
            name: next((h["rank"] for h in hits if h["gold"]), None)
            for name, hits in stages.items()
        },
    }


async def build_retrieval() -> None:
    settings = Settings()
    sessions = create_session_factory(create_engine(settings.database_url))
    embedder = SentenceTransformerEmbedder(
        settings.embedding_model, settings.embedding_dimensions, settings.model_cache_dir
    )
    counter = HfTokenCounter(settings.embedding_model)
    corpus = await load_corpus(
        sessions,
        embedder,
        counter,
        SYNTH_OUT_DIR,
        tables_dir=Path(DEMO_DIR.parent.parent / ".demo_tables"),
    )
    retriever = build_retriever(
        "A2", sessions=sessions, embedder=embedder, reranker=None,
        config=RetrieverConfig(stage_size=50, final_k=5), codes_boost=settings.bm25_codes_boost,
    )  # fmt: skip
    router = Router(None)  # rules only: the model part needs a key
    questions = load_questions(QUESTIONS_FILE)
    recorded = [await _question_json(q, retriever, router, corpus.keys) for q in questions]
    write_json(
        DEMO_DIR / "retrieval.json",
        {
            "model": settings.embedding_model,
            "budget": settings.chunk_token_budget,
            "stage_size": 50,
            "files": sorted(set(corpus.keys.values())),
            "note": (
                "Recorded with ablation A2 (vector + BM25 + RRF). "
                "The reranker and the answer model did not run."
            ),
            "questions": recorded,
        },
    )
    json.dumps(recorded)  # fail early if anything is not serialisable
