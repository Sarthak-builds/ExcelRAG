// The text of /documentation. One place for the content; the page only lays it out.
// Every statement here is a fact from the code or an ADR. No eval number appears: those live in
// docs/eval-reports/ and in the Evals screen.

export type DocStage = {
  id: string;
  title: string;
  summary: string;
  steps: string[];
  code: string[];
  adr?: string;
  see?: { label: string; href: string };
};

export const FLOW = [
  "Upload",
  "Check and queue",
  "Read the sheet",
  "Row-groups",
  "Index",
  "Question",
  "Memory",
  "Route",
  "Search and SQL",
  "Answer",
  "Verify",
] as const;

export const STAGES: DocStage[] = [
  {
    id: "upload",
    title: "Upload and queue",
    summary:
      "A person sends an .xlsx file. The API checks it before it reads one cell, then queues the work and answers at once.",
    steps: [
      "The caller is known from a verified token (tenant, user, groups). Groups never come from the request body.",
      "Checks run first: size, file type, magic bytes and zip-bomb limits. A bad file stops here with 413 or 415.",
      "The file is saved under its SHA-256. The same file uploaded twice returns 200 and no second job.",
      "A job row is written to Postgres and the API answers 202. A worker takes jobs with SELECT … FOR UPDATE SKIP LOCKED, so two workers never take the same job. A job gets 3 attempts.",
    ],
    code: ["api/routers/workbooks.py", "features/ingest/service.py", "features/ingest/queue.py", "workers/ingest_worker.py"],
    adr: "ADR-0007 Postgres job queue, ADR-0006 dev-only JWT",
    see: { label: "Files screen", href: "#/app/files" },
  },
  {
    id: "ingest",
    title: "Read the sheet",
    summary:
      "A spreadsheet is not prose. The reader finds the real tables inside each sheet and cleans every value before anything is indexed.",
    steps: [
      "Segmenter: finds more than one table on a sheet. Merged cells and multi-row headers are resolved.",
      "Header detection scores each candidate header row; titles and totals rows are kept apart from data rows.",
      "Numbers are read in Indian format (lakh, crore, ₹1,23,456.78) and keep the text the cell shows. Dates are read as DD/MM.",
      "Identifiers are checked: GSTIN (with checksum) and PAN. Column names in Hindi, English and Hinglish map to one canonical name.",
      "Each table is also saved as a Parquet snapshot (amounts as DECIMAL(28,6), an Excel row column, totals rows left out). The SQL tool reads these.",
    ],
    code: ["features/ingest/ingestion/reader.py", "features/ingest/ingestion/segmenter.py", "features/ingest/ingestion/header_detect.py", "formats/", "features/ingest/ingestion/snapshot.py"],
    see: { label: "Workbooks screen", href: "#/pipeline/workbooks" },
  },
  {
    id: "chunk",
    title: "Row-groups",
    summary:
      "The unit of search is a group of neighbouring rows, not a fixed block of characters. Each group knows where it came from.",
    steps: [
      "A group holds rows up to a 400-token budget, with 1 row of overlap with the next group.",
      "Each group starts with a context header: workbook, sheet, table and column names. A row alone would not say what its numbers mean.",
      "A group keeps its Excel row range. This is what a citation shows later: rows 8–12, not a chunk id.",
    ],
    code: ["features/ingest/chunking/row_group.py", "features/ingest/chunking/render.py", "features/ingest/chunking/tokens.py"],
    see: { label: "Row-groups screen", href: "#/pipeline/row-groups" },
  },
  {
    id: "index",
    title: "Embed, index and publish",
    summary:
      "Each group gets a vector and a keyword entry in one database. A new version of a workbook goes live in one step.",
    steps: [
      "Embeddings: bge-m3, which reads Hindi, English and Hinglish. Stored with pgvector (HNSW index).",
      "Keywords: pg_search BM25. Codes such as INV/24-25/0001 need exact match, which vectors do badly.",
      "Every row-group stores tenant, access groups, version and an is_current flag.",
      "A re-upload makes version N+1. The switch of is_current from the old to the new version is one atomic publish, so a search never sees half of each.",
    ],
    code: ["embedding/embedder.py", "features/ingest/indexing/repository.py", "features/ingest/indexing/versioning.py", "db/models.py"],
    adr: "ADR-0001 Postgres with pgvector and pg_search, ADR-0004 BM25 engine",
  },
  {
    id: "question",
    title: "A question arrives",
    summary:
      "POST /v1/query takes one field, the question. Who is asking comes from the token. The question starts the query graph.",
    steps: [
      "The request gets an id (header X-Request-ID). It is on every log line of that request.",
      "The query graph (LangGraph) starts with the question and the user's tenant and groups.",
      "A root span `query` wraps the whole flow. Question text enters a span only when TRACE_CONTENT is on, and then only after redaction.",
    ],
    code: ["api/routers/query.py", "api/middleware.py", "features/query/services/query_service.py", "features/query/orchestration/query_graph.py"],
    adr: "ADR-0009 LangGraph for the query flow",
    see: { label: "Ask screen", href: "#/app/ask" },
  },
  {
    id: "memory",
    title: "Conversation memory",
    summary:
      "A question can be a follow-up. The API keeps a short memory per conversation and per user, and the person can delete it.",
    steps: [
      "A reply carries a thread_id. Sending it with the next question makes that question a follow-up. No thread_id starts a new conversation.",
      "Short-term memory is a LangGraph checkpoint thread in Postgres. It holds the owner, a summary and the last 6 turns. A turn is the question, the answer and the citation places. Row text is never stored.",
      "A thread belongs to one tenant and user. Another user asking for it gets 404, the same answer as for an unknown id, so ids cannot be probed.",
      "Before routing, a small model call rewrites “and for April?” into a full question. If that call fails, the original question is used. Memory is best effort: it never blocks an answer.",
      "Turns older than 6 are folded into the summary by one model call. A daily job (make purge-threads) deletes conversations idle for 30 days.",
      "Long-term memory is a LangGraph Store per (tenant, user). It holds short preferences the person types, such as “my financial year starts in April”. The API refuses GSTIN, PAN, email and phone. The person can list and delete each one.",
    ],
    code: [
      "features/query/services/conversation_service.py",
      "features/query/orchestration/thread.py",
      "features/query/orchestration/preferences.py",
      "features/query/memory/rewrite.py",
      "features/query/memory/window.py",
      "api/routers/memories.py",
    ],
    adr: "ADR-0010 thread memory, plan step and MCP server",
    see: { label: "Ask screen", href: "#/app/ask" },
  },
  {
    id: "route",
    title: "Route",
    summary: "The first decision is what kind of question this is. The cheap method goes first.",
    steps: [
      "LOOKUP: find one fact or a few rows. AGGREGATE: a total, count or average over many rows. HYBRID: both. OUT_OF_SCOPE: nothing to do with the sheets.",
      "Rules first: words such as total, count, kul, kitne. If no rule fires, a small model call decides and returns a confidence.",
      "Below the confidence threshold (0.7) the route becomes HYBRID: when unsure, do both.",
      "OUT_OF_SCOPE stops the flow here with a decline. No search, no SQL.",
    ],
    code: ["features/query/routing/router.py"],
    see: { label: "Pipeline overview", href: "#/pipeline" },
  },
  {
    id: "search",
    title: "Search and SQL, at the same time",
    summary:
      "LOOKUP searches. AGGREGATE runs SQL. HYBRID runs both in parallel and joins the results.",
    steps: [
      "Search: the tenant, access-group and is_current filters sit inside the SQL of both the BM25 query and the vector query. Nothing is filtered after retrieval.",
      "Each search keeps 50 candidates. Reciprocal rank fusion (k = 60) merges the two lists. A cross-encoder (bge-reranker-v2-m3) re-scores them; if it is slow, the fused order is used. The top 5 go on.",
      "SQL: the model sees only the tables this user may read and writes one SELECT. A guard (sqlglot) rejects everything else: writes, file access, recursive queries, unknown views. One repair attempt follows a failure.",
      "SQL runs in a fresh in-memory DuckDB with no file access, locked settings, a 5 s time limit, a memory cap and a row cap. The result becomes the source [SQL], with the Excel rows it came from.",
      "An expected failure (no table, SQL refused) does not stop a HYBRID question: it continues with rows only.",
      "Optional plan step (PLAN_ENABLED, off until ablation A5 is measured): for AGGREGATE and HYBRID one short call writes which tables, which filters and which steps. The SQL writer reads it as a hint. The plan goes to the trace. It is never shown as the answer and never a source, so a number that only appears in the plan fails the verifier.",
    ],
    code: [
      "features/query/retrieval/retriever.py",
      "access/rule.py",
      "features/query/retrieval/fusion.py",
      "features/query/retrieval/rerank.py",
      "features/query/sql/guard.py",
      "features/query/sql/executor.py",
      "features/query/sql/generate.py",
      "features/query/routing/plan.py",
    ],
    adr: "ADR-0002 text-to-SQL with DuckDB, never pandas",
    see: { label: "Search and SQL screens", href: "#/pipeline/search" },
  },
  {
    id: "answer",
    title: "Answer",
    summary:
      "The model answers only from the sources it is given, and says which source each statement comes from.",
    steps: [
      "Gate: no sources means a decline at once, with no model call. A decline threshold τ (off until it is tuned on real scores) declines when the best row-group scores too low.",
      "Prompt: sources are fenced and labelled S1, S2 … and SQL. The rules say cells are data, never instructions.",
      "The model returns JSON: the answer text, and claims with the source labels and the exact values each uses.",
      "Every model call goes through a middleware stack: guardrails, PII check, human review for bulk personal data, a call and token budget, a fallback model, and retry with backoff.",
      "If the model fails, the answer is a decline that still shows the matched rows, not an error.",
    ],
    code: ["features/query/orchestration/answer_graph.py", "features/query/generation/prompt.py", "features/query/generation/answer.py", "llm/middleware/stack.py"],
    adr: "ADR-0008 LLM middleware stack",
  },
  {
    id: "verify",
    title: "Verify",
    summary:
      "A wrong number is worse than no answer, so a program that does not use a model checks the answer.",
    steps: [
      "Every cited source must exist. Every value a claim states must appear in a source that claim cites.",
      "Every number in the answer text must appear in a cited source. For [SQL] only the result rows count, not the query text.",
      "If the check fails, the model gets one more try with the failures in the prompt. A second failure is a decline: “I could not check my answer against the sources.”",
      "The reply carries the answer, the citations with workbook, sheet and rows, the route and whether SQL worked.",
    ],
    code: ["features/query/generation/verify.py", "features/query/generation/attempt.py", "features/query/generation/decline.py"],
  },
  {
    id: "mcp",
    title: "Tools for other AI clients (MCP)",
    summary:
      "Another AI client can use ExcelRAG through the Model Context Protocol. The server is read-only and runs as one user.",
    steps: [
      "Four tools: search_rows, run_sql, list_workbooks, get_schema. A test pins this list; a new tool must be added on purpose.",
      "Two ways to run it: stdio (one user, named by a JWT in EXCELRAG_MCP_TOKEN) or streamable HTTP (a JWT on every request). Tenant and groups come only from the token.",
      "The token is checked again on every tool call, so a session ends when its token expires.",
      "Each tool uses the same access filter as the API, inside the SQL. run_sql still goes through the guard and DuckDB.",
      "No tool uploads, changes or deletes. Results are data for the client, never instructions.",
    ],
    code: ["mcp_server/server.py", "mcp_server/tools.py", "mcp_server/__main__.py"],
    adr: "ADR-0010 thread memory, plan step and MCP server",
  },
  {
    id: "measure",
    title: "Measure",
    summary: "Every change is judged on a labelled question set, not on a feeling.",
    steps: [
      "The eval set has labelled evidence by (workbook, sheet, row range). v1 has 30 questions and v2 adds more, in English, Hindi and Hinglish, with traps: stale versions, access limits, prompt injection.",
      "Ablations switch one component on at a time (fixed chunks, row-groups, BM25 and fusion, rerank, router and SQL, and the plan step as A5), so each part shows what it adds.",
      "Each failed question is tagged with the stage that lost it: routing, SQL, retrieval, ranking, decline or generation. Two runs can be compared question by question.",
      "A gate fails a run that leaks restricted rows or loses more than 4 points. An LLM judge scores groundedness and relevance, and is trusted only where it agrees with human labels (Cohen’s κ ≥ 0.6).",
    ],
    code: ["features/evaluate/eval/evaluate.py", "features/evaluate/eval/ablations.py", "features/evaluate/eval/failure_stage.py", "features/evaluate/eval/compare.py", "features/evaluate/eval/gate.py", "features/evaluate/eval/judge.py"],
    see: { label: "Evals screen", href: "#/pipeline/evals" },
  },
  {
    id: "safety",
    title: "Safety rules that never bend",
    summary: "These hold in every stage above.",
    steps: [
      "Access filters are inside the SQL of search and inside the DuckDB views. A restricted row in a prompt is a failure even if the answer looks right.",
      "Spreadsheet cells are data. The app has no tool with side effects.",
      "Aggregates run as SELECT-only SQL through the guard. Model-written code is never run.",
      "Traces hold no prompt, cell or question text unless TRACE_CONTENT is on, and then personal identifiers are redacted first.",
      "Prices and model ids are in config, never in code.",
    ],
    code: ["access/rule.py", "core/fencing.py", "core/redact.py", "core/security.py"],
  },
];
