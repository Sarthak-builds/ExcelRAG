# Query graph

Made by `make graph` from the real graphs (ADR-0009). Do not edit by hand.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__(<p>__start__</p>)
	route(route)
	decline_scope(decline_scope)
	retrieve(retrieve)
	sql(sql)
	plan(plan)
	assemble(assemble)
	__end__(<p>__end__</p>)
	__start__ --> route;
	route --> __end__;
	subgraph answer
	answer\3agate(gate)
	answer\3agenerate(generate)
	answer\3averify(verify)
	answer\3aretry(retry)
	answer\3agive_up(give_up)
	answer\3a__end__(<p>__end__</p>)
	answer\3agate -.-> answer\3a__end__;
	answer\3agate -.-> answer\3agenerate;
	answer\3agenerate -.-> answer\3a__end__;
	answer\3agenerate -.-> answer\3averify;
	answer\3aretry --> answer\3agenerate;
	answer\3averify -.-> answer\3a__end__;
	answer\3averify -.-> answer\3agive_up;
	answer\3averify -.-> answer\3aretry;
	answer\3agive_up --> answer\3a__end__;
	end
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```
