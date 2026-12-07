---
status: accepted
supersedes: 0003 (the "no LangChain" part only)
---

# LangChain is allowed, behind our Protocols

ADR-0003 banned LangChain retrievers, loaders, splitters, prompts and chains. On 2026-12-03 the project owner removed this ban. LangChain components may now be used where they save work. LangGraph stays the tool for query orchestration, and it stays in `orchestration/`.

Two limits keep the earlier reasons that still matter: the eval needs clear inputs and outputs per stage, and the security filters must stay in our own SQL (`CLAUDE.md` §10).
- LangChain code sits behind our Protocols (`Embedder`, `Reranker`, `LLMClient`, `KeywordIndex`, `VectorIndex`) and inside one dedicated module. LangChain types never appear in other modules.
- Access-group, tenant and `is_current` filters stay in our SQL. No LangChain retriever may filter after retrieval.
- Adding the package needs the owner's approval, like any dependency.

## Considered options
- Keep the ban (ADR-0003): maximum learning value, more custom code. Rejected by the owner.
- Allow LangChain everywhere: faster, but its types and defaults would spread through the code and weaken per-stage eval. Rejected.

## Consequences
- Any LangChain component can be replaced by our own function without changing callers, because callers see only the Protocol.
- LangGraph for orchestration: see ADR-0009. We write no LangChain code yet; `langchain-core` is installed only as a dependency of `langgraph`.
