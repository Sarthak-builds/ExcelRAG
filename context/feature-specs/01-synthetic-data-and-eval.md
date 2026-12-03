# 01 — Synthetic Data and Eval Skeleton

- status: built (1.1–1.5); open: real Slide 15 cases, your review of 10 questions
- branch: `phase/01-synthetic-data-and-eval`
- arch: `architecture.md` §12

## Goal
A seeded generator that writes realistic, messy workbooks with exact ground truth, a first eval set (30 questions), retrieval metrics, and an eval runner that works against any pipeline. Eval comes first so that every later phase is measured.

## Concepts
- An eval set with labelled evidence, expected behaviour and traps (Slide 16) → `data/eval/questions.v1.jsonl`.
- recall@k, full evidence coverage, MRR, and why MRR hides missing evidence (Slide 15) → `eval/metrics/retrieval.py`.
- Labels by `(sheet, row range)`, not by chunk id, so chunk-size changes do not break labels → `eval/dataset.py`.
- Failure analysis needs per-stage results (Slide 14) → runner records per-stage output.

## Scope
- In: generator (3 workbooks + messiness switches), ground-truth JSON, question templates, 30 questions, retrieval metrics, runner CLI, markdown report.
- Out: answer metrics, Ragas, judge (Phases 5, 7); Langfuse push (Phase 7); hand-made real-style files (Phase 2); growing the eval set to 150 (by Phase 7).

## Decisions (grilled 2026-12-03)
- Eval set v1 = 30 questions: exact_code_lookup 6, semantic_lookup 4, multi_row/multi_sheet 3, aggregate 7, hybrid 2, decline 3, stale_version 2, access 2, injection 1. About 9 are Hindi/Hinglish.
- No Faker. Names, cities, codes come from our own seeded lists in `providers_in.py`.
- New dependencies approved: `openpyxl` (runtime, writes the workbooks), `pandas` (dev only, totals check). Pin versions.
- Byte-identical output: fixed time stamps and fixed zip entry order; test with a file hash. After 2 failed attempts, compare cell content instead and report.
- Metrics: one function per metric, `k` is an argument. A needed range counts as found when a returned range overlaps at least one of its rows. hit@1 = `recall_at_k` with k=1.
- All tasks are mode `AI` (CLAUDE.md §6.3).
- The stub pipeline for `make eval` is our own fake, not a mock.
- Code location: all Python lives in `backend/src/excelrag/synth/` (so tests, ruff, mypy and CI cover it). Only data files stay at the repo root: `data/synth/out/` and `data/eval/questions.v1.jsonl`. Paths in task `Build:` lines are relative to `backend/src/excelrag/`.

## Acceptance criteria
- Given seed 42, when the generator runs twice, then the output files are byte-identical.
- Given generated GSTINs, when validated, then all pass the checksum (except the deliberate invalid ones, which are listed in ground truth).
- Given the ground truth, when totals are recomputed with pandas from the written file, then they equal the stored totals.
- Given the Slide 15 baseline example, when the metrics run, then average recall@3 = 0.58 and full coverage = 3 of 6.
- Given a stub pipeline, when `make eval` runs, then a report is written to `docs/eval-reports/` with per-question and per-category rows.

## Tasks (one task = one session)
### 1.1 Retrieval metrics — AI
Tests (TDD order):
1. `test_recall_at_k_is_fraction_of_needed_evidence_found`
2. `test_recall_counts_row_range_overlap_not_exact_match`
3. `test_full_coverage_true_only_when_all_evidence_found`
4. `test_mrr_uses_first_relevant_rank`
5. golden: `test_metrics_reproduce_course_slide_15` (0.58, 3 of 6)
Build: `eval/metrics/retrieval.py`.

### 1.2 Domain providers — AI
Tests:
1. `test_gstin_generator_produces_valid_checksum`
2. `test_inr_formatter_uses_indian_grouping` (`1,23,456.78`)
3. `test_fy_period_starts_1_april`
Build: `synth/providers_in.py` (GSTIN, HSN, PAN, Indian names/cities, lakh formats, Hindi headers).

### 1.3 Workbook generator — AI
Tests:
1. `test_generator_is_deterministic_for_seed`
2. `test_ground_truth_totals_match_written_file`
3. `test_messiness_switches_produce_merged_cells_hindi_headers_totals_rows`
4. `test_v2_workbook_differs_from_v1_in_listed_rows_only`
Build: `synth/generator.py`, `synth/config.py` (Pydantic `SynthConfig`, no YAML dependency) → `data/synth/out/` (gitignored).

### 1.4 Question set v1 — AI writes templates, you review 10 questions by hand
Tests:
1. `test_every_question_validates_against_schema`
2. `test_needed_evidence_points_to_existing_rows`
3. `test_category_counts_match_plan`
Build: `synth/templates.py`, `data/eval/questions.v1.jsonl` (30: codes, semantic, aggregate, decline, stale, access, injection; ~30 % Hindi/Hinglish).

### 1.5 Eval runner + report — AI
Tests:
1. `test_runner_calls_pipeline_once_per_question_with_user_groups`
2. `test_report_groups_metrics_by_category`
3. `test_runner_records_per_stage_candidates_when_present`
Build: `eval/dataset.py`, `eval/runner.py` (takes any `Pipeline` callable), `eval/report.py`, `make synth`, `make eval`.

## Interfaces
`Pipeline(question, user) -> PipelineResult(answer?, declined, stages: dict[str, list[EvidenceRef]])`; `EvidenceRef(workbook, sheet, row_start, row_end)`.

## Security notes
- Generated data only. No real customer data in the repo.
- The `Salaries` sheet (group `hr`) and injection cell exist for trap questions.

## Eval impact
Creates the eval set and report format. No system numbers yet (stub pipeline).

## Done
- [ ] all acceptance criteria pass (4 of 5 proven by tests; criterion 4 uses a constructed example until the real Slide 15 cases are given)
- [ ] golden Slide 15 test green
- [ ] 10 questions reviewed by you
- [x] progress-tracker updated
