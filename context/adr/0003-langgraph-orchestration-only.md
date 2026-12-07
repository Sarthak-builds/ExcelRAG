---
status: superseded by ADR-0009 (LangGraph is built there; the "no LangChain" part was superseded by ADR-0005)
---

# LangGraph only for query orchestration; no LangChain in the core

The query flow (rewrite → route → retrieve/SQL → generate → verify, with repair and regenerate loops) runs as a LangGraph state graph. Each node calls one of our own plain functions. We do not use LangChain retrievers, document loaders, text splitters, prompt templates or chains. Reasons: the core parts (filtered hybrid search, RRF, row-group chunking, numeric verifier, SQL guard) are custom anyway; the eval needs clear inputs and outputs per stage; and building them by hand is the learning goal of this project. LangGraph adds value where we have real graph needs: conditional edges, retry loops, checkpointed conversation memory, and a later agentic route.

## Consequences
- Every node function is testable without LangGraph.
- If LangGraph is removed later, only `orchestration/` changes.
