# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase 11 (2026-12-13, branch `phase/11-feature-layout`): backend by feature, ADR-0011 (`features/{ingest,query,evaluate}` + shared `formats/`, `embedding/`). Order: ADR and docs, shared kernel, ingest, query, evaluate; one commit each, all tests green after each, no behaviour change. PR #29 and #30 merged. Done so far: ADR; shared kernel (`formats/`, `embedding/`, `db/snapshot_column.py`, import-rule test); `features/ingest` (ingestion, chunking, indexing, service, job queue); `features/query` (retrieval, routing, memory, orchestration, generation, sql, services). `features/evaluate` (eval, synth, demo); import-rule test covers shared, ingest, query, evaluate and the top level; `architecture.md` §16 updated. All moves done: open the PR.
- status 2026-12-11: project complete (phases 0–10 built). PR #29 (UI revamp, `GET /v1/workbooks`, judge items) open on `phase/10-agentic-layer`; merge after CI is green. Work now: learning mode (teach the project layer by layer).
- built (spec 10): thread memory (LangGraph checkpoint thread, owner check, last 6 turns + summary), follow-up rewrite, preferences (LangGraph Store, no PII), optional plan step (`PLAN_ENABLED`, off), read-only MCP server over stdio or HTTP (4 tools; the caller is checked on every call), `make purge-threads` (30-day expiry), A5 harness (`make eval ABL=A5`), API (`thread_id`, `/v1/threads`, `/v1/memories`), Ask screen with a conversation and a Preferences panel, `/documentation` stages for memory, plan and MCP.
- model provider: `LLM_PROVIDER=google` works (Gemini client `llm/google_client.py`, factory `llm/factory.py`); one structured call checked live with `gemini-3.5-flash-lite` (older Gemini ids were refused by the API). Gemini has no price in `pricing.toml`, so its cost shows as unknown.
- dependencies added (approved 2026-12-09): `google-genai`, `langgraph-checkpoint-postgres`, `mcp`; earlier (2026-12-08): `radix-ui`, `class-variance-authority`, `clsx`, `tailwind-merge`, `lucide-react`.
- evals run 2026-12-09 on the 30-question set: A0–A3 retrieval reports in `docs/eval-reports/2026-12-09-A*.md` (A3 with `RERANK_MODEL=cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, 0 reranker fallbacks). A first A3 run had 30 of 30 fallbacks (5 s timeout), so it was deleted and rerun; the eval now stops with `RerankFallbackError` in that case. A4 and A5 (router + SQL + answers, `gemini-3.5-flash-lite`, live) are in the same folder; A5 gives the same pass/fail per question as A4, so `PLAN_ENABLED` stays off. Numbers: read the reports.
- fixed 2026-12-09: a SQL SUM over no matching rows returned NULL and the model answered "the total is NULL" (eval q023); it now declines `no_matching_rows`. Eval labels q024 and q025 say OUT_OF_SCOPE but they are in-scope questions the data cannot answer (the system declined them correctly): decide whether to change those labels (open, your call).
- held-out set 2026-12-10 (`data/eval/questions.heldout.jsonl`, 36 questions, own phrasings and rows, labels from the data; `docs/eval-reports/2026-12-10-A4-heldout.md`): one live A4 run, no system code changed afterwards. Answer match 26/29, decline precision 0.88, recall 1.00, leaks 0, routing accuracy 0.89, SQL success 14/15. Failures: h011 and h013 (set-of-rows questions "fewer than" and "zyada" went to LOOKUP: the router rule list does not know those words, so the SQL tool did not run); h007 (voucher debit amount declined: the right row was not in the top 5). Known issues, not tuned. 36 questions is a small sample (a score of 90% has a 95% interval of about plus or minus 10 points). Command: `make eval ABL=A4` with `--heldout` (`uv run --directory backend python -m excelrag.features.evaluate.eval --ablation A4 --heldout --live`).
- τ decision 2026-12-10: `DECLINE_THRESHOLD` stays off (None). Decline recall is 1.00 on both sets (dev 30, held-out 36), so a τ cannot raise recall; any extra decline of an answerable question only lowers precision (held-out 0.88, dev 1.00). The model already declines by itself. Revisit when a run shows missed declines (recall below 1.00). The sweep code is `eval/sweeps.py`; the reports do not store per-question scores, so a sweep needs a new run that records them.
- CI gate baseline 2026-12-10: `docs/eval-reports/2026-12-10-A4-heldout.json`. After a change that touches retrieval, routing, SQL or generation: run `uv run --directory backend python -m excelrag.features.evaluate.eval --ablation A4 --heldout --live`, then `make eval-gate A=<baseline path relative to backend> B=<new report>`. Checked: the gate passes on the baseline against itself and fails on a copy with 6 answers marked wrong (answer match 0.90 to 0.69). It is not a CI step: a run needs Postgres, the models and a model API key, and CI has none of them.
- UI revamp 2026-12-10 (design direction in `context/design.md`, inspired by askpalette.com): the app has three areas. Landing page `#/` (near-black default, white theme on request, pill controls, a gallery of real recorded runs). Live workspace `#/app/ask` and `#/app/files` (calls the API only: Ask with citation chips and a source panel, Files with upload and a list). Pipeline explainer `#/pipeline/*` (recorded files only). `/documentation` is reachable only by its address. Backend: new `GET /v1/workbooks` (tenant and access-group filter in the SQL; 3 integration tests). Checked in a real browser against the running API and worker: upload reached `ready`, a Hinglish stock question gave 2837 with source rows 10-14. The API did not put `[S1]` in the answer text in that run, so the answer card lists its sources as chips. Not checked: screenshots of the final dark and light landing page (the preview stopped producing frames), the Files screen in the browser, a phone width. Fonts: Geist and Geist Mono (new packages), Newsreader and Hanken Grotesk removed.
- judge labels 2026-12-10: `uv run --directory backend python -m excelrag.features.evaluate.eval --record-judge-items` wrote `data/eval/judge-items.jsonl` (66 answers with their source texts, dev 30 + held-out 36). Not done: the 50 labels, the judge run and the kappa.
- review fixes 2026-12-10 (`/code-review` + architecture pass): the guard checks the argument count of `is_valid_gstin`; `QueryState.sql_ok` replaces `sql_tried`/`sql_reason`/`sql_failure` re-derivation (one reading of the SQL outcome); `eval/evidence.prompt_refs` is the one source-to-evidence mapping; `services/query_wiring.assemble_query_service` is the one place the pipeline parts are joined, used by the API and by the A4/A5 eval (τ, router threshold, SQL limits and plan switch now come from the settings in both). Still different in the eval: the model client is a replay client without the middleware stack (guardrails, PII, review, budget, fallback), and the router uses the answer model. So A4/A5 measure the pipeline logic, not the full production client stack. Not done (judged lower value): one SQL tool module with one DuckDB session (provenance reloads the tables), conversation memory in one module.
- fixed 2026-12-09 (multi-row): a router rule sends questions for a set of rows (list, below, above, fails) to HYBRID, so the SQL tool runs. Also, the synth labels joined list answers with commas but the scorer splits on `;`, so no multi-item list could match; the labels now use `; `. A4 rerun (`docs/eval-reports/2026-12-09-A4.md`): answer match 23/26, routing accuracy 0.90. q012 and q013 now pass. q021 and q022 had the same label fault (two values typed `text`, now `list`): rerun answer match 25/26. q011 (GSTIN checksum) was declined until the SQL tool got the fixed function `is_valid_gstin` (`tools/sql/functions.py`); A4 rerun then: answer match 26/26, decline F1 1.00, routing accuracy 0.90, leaks 0 (30 synthetic questions; the labels and rules were fixed after reading earlier failures, so read this as a regression check, not as a general score). Labels q011 to q013 now say HYBRID. CI has a `frontend` job (typecheck, test, build).
- verified: 695 backend unit tests, ruff, mypy --strict; frontend typecheck, build, 14 vitest tests.
- not done: two integration tests (thread survival after restart, purge; written, Docker was off); follow-up eval set (no labelled follow-up questions yet); τ sweep on the A4 scores; τ value; judge κ and labels; CI gate step (needs a committed baseline); Upload end-to-end against a running API.
- open: unit tests ~55 s vs the 10 s rule; `eval` layer rule; Langfuse compose profile; `src/lib/types.ts` holds hand-written types for the recorded demo files (not API types).

- waitlist 2026-12-17 (branch `phase/12-ui-polish`, commits c239166, 169db8a): landing section "Would you use ExcelRAG?" (beta badge, yes/maybe/no, use case, email, honeypot). It posts from the browser to Supabase (free tier, no backend, no new dependency): `features/landing/waitlist.ts`, `WaitlistSection.tsx`, table + insert-only RLS in `infra/supabase/waitlist.sql`. Header `apikey` only (a publishable key is not a JWT; a Bearer header gave a CORS error). Landing also: "Ready to ask?" panel redesigned; "From a file to a cited answer" is a timeline; FAQ is cards. Verified: typecheck, 30 vitest tests, build; the user saw the thank-you state in a browser. Not checked: the row in the Supabase table by me (no network from the agent machine), phone width of the new sections. Not pushed: github.com unreachable from the agent machine. You read signups in the Supabase dashboard; no admin page.

## Next
0. you: push `phase/12-ui-polish`, open the PR, merge after CI is green; set `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` in Vercel and redeploy
1. you: merge PR #29 after CI is green
2. you: Docker on, run `tests/integration/test_thread_memory.py` (thread survival, purge)
3. learning: teach the project layer by layer with `/teach` (plan approved 2026-12-11; folder decided at the first lesson)
4. optional, only if you ask: judge labels (50 of 66 items) and kappa; router words "fewer than" and "zyada"; inline `[S#]` in answers; unlabelled follow-up eval set

## Decisions
- outside sources checked (2026-12-08): design matches; formula lineage and period filters left out on purpose; note in `docs/research/excel-rag-sources.md`.
- learning mode: every task is `AI` (2026-12-03). CLAUDE.md §6.3 changed; specs 00–03 headings updated.
- spec 01 grilled (2026-12-03): eval set v1 = 30 questions; no Faker; `openpyxl` + dev-only `pandas` approved; see the spec's Decisions section.
- testing scope: integration tests re-enabled for Phase 3 (testcontainers, `make test-int`, CI job) (2026-12-04).

- LangChain allowed behind Protocols (ADR-0005, 2026-12-03). Tracing: keep OTel in code; viewer (Langfuse or LangSmith) decided in Phase 7; hosted viewers see prompt text = privacy risk.
- architecture rules (CLAUDE.md §8): layered packages, single source of truth, separation of concerns, no utils/helpers files.

- ports: a local PostgreSQL 18 service uses 5432 on the user's machine, so Docker Postgres publishes on 5433 (`POSTGRES_PORT`).
- BM25: pg_search 0.27.1 (ADR-0004); `relaxed_order` iterative scan required; code columns need the whitespace tokenizer and clean spacing (Phase 3 test).

## Blockers
- CI start delay: GitHub starts runs many minutes late, in bursts (2026-12-03: push runs for 5e7319c and 9272b6c appeared together). Push and PR triggers both work. Wait before you judge a run; check with `gh run list`.
- no branch protection: rulesets need GitHub Pro or a public repo (API 403). User will not upgrade. "CI must pass before merge" is a manual rule: check the PR run before you merge.

## Phases
| # | phase | status |
|---|---|---|
| 0–6 | foundations to router + SQL tool | done; merged |
| 7 | observability + eval hardening | done; held-out set, τ decision and CI gate baseline merged (PR #28) |
| 8 | frontend | done; landing page, live workspace, pipeline explainer (PR #29, open) |
| 9 | polish + extras | done; feedback → eval promotion not built (not planned) |
| 10 | agentic layer | done; merged (PR #22, #26–#28) |

## Session log (last 10 only; newest first)
- 2026-12-11: opened PR #29; closed docs; started learning mode.
- 2026-12-10: held-out set, τ decision, gate baseline, UI revamp, judge items, `GET /v1/workbooks`.
- 2026-12-07: merged PR #16–#18 (CI fixes: Linux OOM test, gitleaks false positives); built τ, sweeps, gate, LLM middleware stack, request-id middleware, README.
- 2026-12-06: built Phase 8 demo UI and Phase 7 (tracing, failure stages, eval v2, judge).
- 2026-12-05: built Phase 6 (6.1–6.7), reviewed with 2 sub-agents, fixed the findings.
- 2026-12-05: built Phase 5 (5.1–5.7), reviewed with 2 sub-agents, fixed the findings.
- 2026-12-05: built Phase 4 (4.1–4.7); ran A0–A2 on the 30 questions; A3 blocked by memory.
- 2026-12-04: built Phase 3 in one go (3.1–3.7): row rendering, row-groups, embedder, DB + migration, repository, versioning, queue, worker, upload API, dev JWT.
- 2026-12-03: built tasks 2.3–2.10 (identifiers, column lexicon, merged cells, segmenter, header detection, profiler, display values, limits, reader, pipeline, `excelrag inspect`); real-style fixtures found 6 defects, all fixed.
- 2026-12-03: built task 2.2 (dates and periods).
