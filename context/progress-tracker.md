# Progress Tracker

Keep this file short. Use key: value. Task details are in the phase spec. Decisions are in ADRs. Metrics are in `docs/eval-reports/`.

## Now
- phase: 1 — Synthetic data and eval (tasks 1.1–1.5 built; waiting for your review and the Slide 15 cases)
- spec: `context/feature-specs/01-synthetic-data-and-eval.md`
- task: none active. 1.4 waits for your review of 10 questions (q001, q006, q008, q011, q015, q021, q024, q026, q028, q030). Phase 1 is built: next = code review of the branch, then PR (needs your yes), then Phase 2 (spec 02: grill it first).
- decision: the current version of the GST workbook is v2, so all GST questions read v2 and evidence points to `v2/GST_Sales_FY24-25.xlsx`. Added: Salaries sheet (group `hr`) in the ledger workbook, injection text in one inventory Remarks cell (SKU-0018). Not built (no question needs them): hidden sheet, multi-table sheet, mixed dates, names/cities/HSN lists.
- command: `uv run --directory backend python -m excelrag.synth` writes workbooks to `data/synth/out/` (gitignored) and `data/eval/questions.v1.jsonl` (committed). `make synth` comes in 1.5.
- code location: all Python in `backend/src/excelrag/synth/` (decision 2026-12-03, spec and architecture updated); only data files at repo root
- branch: `phase/01-synthetic-data-and-eval` (from `main` at `551b7f1`; Phase 0 fully merged via PR #9)
- status: 41 unit tests green; ruff, mypy --strict, pip-audit clean; 1.5 done: `eval/{pipeline,runner,scoring,report,evaluate,dataset,stub}.py`, `core/paths.py` (one source for repo paths), `make synth` and `make eval` (stub report in `docs/eval-reports/`, git-ignored: stub numbers are not system results); `EvidenceRef` now rejects row 0 and reversed ranges; per-stage recall is recorded for failure analysis (stage `final` is scored); 30 questions (21 en, 6 hinglish, 3 hi) in the planned category mix; 1.3 done (3 workbooks: GST sales with v2, inventory with lakh-text valuation, ledger; 2 deliberate invalid GSTINs listed in ground truth): `synth/{config,gst_sales,generator,ground_truth,stable_zip}.py` (byte-identical output with fixed zip time stamps; messiness switches merged title, Hindi headers, totals row; v2 workbook with 3 changed rows listed in ground truth; `openpyxl` + dev `pandas` added, mypy ignores their missing stubs); 1.1 done: `eval/evidence.py` (`EvidenceRef`), `eval/metrics/retrieval.py` (`recall_at_k`, `evidence_coverage`, `mrr`); 1.2 done: `synth/providers_in.py` (`generate_gstin`, `is_valid_gstin`, `format_inr`, `fy_period`; GSTIN checked against the GST portal sample 27AAPFU0939F1ZV)
- gap: the golden test uses a constructed example with the Slide 15 totals (0.58, 3 of 6), not the slide's six real cases. Replace it when the user gives the cases. Decline questions have empty needed evidence: `recall_at_k` divides by zero, so the runner (1.5) must skip retrieval metrics for them. `EvidenceRef` has no row validation yet; add when 1.5 loads eval files.

## Next
1. you: review the 10 questions in the chat (right answer, right evidence rows, natural wording); send the six Slide 15 cases (needed rows + returned rows per question)
2. you: create root `.env` from `.env.example` (set a letters/digits password; same in POSTGRES_PASSWORD and DATABASE_URL); install GNU make (optional)
3. after the review: `/code-review` of the branch against spec 01, then a PR for `phase/01-synthetic-data-and-eval`

## Decisions
- learning mode: every task is `AI` (2026-12-03). CLAUDE.md §6.3 changed; specs 00–03 headings updated.
- spec 01 grilled (2026-12-03): eval set v1 = 30 questions; no Faker; `openpyxl` + dev-only `pandas` approved; see the spec's Decisions section.
- testing scope: unit tests only; no integration or end-to-end tests until the user re-enables them (2026-12-03). Spike 0.3 = manual script.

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
| 0 | foundations | done; merged (PR #6, #9) |
| 1 | synthetic data + eval | built (1.1–1.5); review of 10 questions + Slide 15 cases open |
| 2 | ingestion | not started |
| 3 | chunking + indexing | not started |
| 4 | retrieval | no spec |
| 5 | generation + grounding | no spec |
| 6 | router + SQL tool | no spec |
| 7 | observability + eval hardening | no spec |
| 8 | frontend | no spec |
| 9 | polish + extras | no spec |

## Session log (last 10 only; newest first)
- 2026-12-03: PR #9 merged (phase 0 done); grilled spec 01; created `phase/01-synthetic-data-and-eval`; built task 1.1 (retrieval metrics).
- 2026-12-03: built tasks 0.4 (fakes), 0.5 (CI), 0.2 (health, worker, compose), 0.3 (BM25 spike, ADR-0004); ADR-0005 (LangChain allowed); architecture rules in CLAUDE.md; PR #6 merged before the last 2 commits.
- 2026-12-02: PR #3 and #4 merged; created `phase/00-foundations`; grilled task 0.5 (CI).
- 2026-12-02: task 0.1 built; review fixes: `.env` path from repo root, shared LogLevel type, `.python-version` un-ignored.
- 2026-12-02: grilled spec 00; decisions added to spec; task order changed; deps approved.
- 2026-12-02: context setup done (CLAUDE.md, context/, ADR 0001–0003, specs 00–03, hooks).
