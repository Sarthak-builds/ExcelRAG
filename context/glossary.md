# ExcelRAG Glossary

Domain language for ExcelRAG: answering questions about Indian business spreadsheets with cited, checked answers. Use these terms in specs, tests and code. No implementation details here.

## Language

### Spreadsheets

**Workbook**:
One uploaded spreadsheet file with one or more sheets.
_Avoid_: File, document, Excel

**Workbook version**:
One upload of a workbook. A new upload of the same workbook with different content is a new version.
_Avoid_: Revision, copy

**Current version**:
The latest version of a workbook. Only the current version answers questions.
_Avoid_: Active, live, latest copy

**Sheet**:
One tab in a workbook.
_Avoid_: Tab, worksheet

**Table**:
One rectangular block of data in a sheet with one header. A sheet can hold more than one table.
_Avoid_: Range, region, dataframe

**Header row**:
The row (or rows) that names the columns of a table.
_Avoid_: Title row, column row

**Data row**:
One record in a table, below the header row.
_Avoid_: Record, line

**Totals row**:
A row that sums other rows, for example "Grand Total" or "कुल".
_Avoid_: Summary row, footer

**Canonical column**:
The standard name for a column meaning, the same for every workbook and language. For example "चालान संख्या" and "Invoice No" have one canonical column.
_Avoid_: Normalized name, mapped column

**Schema card**:
A summary of one table: its columns, types, value ranges and examples.
_Avoid_: Profile, metadata

**Display value**:
The text a person sees in a cell, for example "₹1,23,456.78". A citation shows the display value.
_Avoid_: Formatted value, shown value

**Canonical value**:
The typed value behind a cell (a number, a date or text). Calculations use it.
_Avoid_: Raw value, parsed value

**Table title**:
The single cell above a table that names it.
_Avoid_: Caption, heading

**Flag**:
A short tag on a cell, row or table that says how far to trust it, for example a formula with no stored result, or a hidden sheet.
_Avoid_: Warning, marker

**Join hint**:
A note that two tables can be linked, because they share a canonical column with the same values.
_Avoid_: Foreign key, relation

### Indian business data

**GSTIN**:
The 15-character GST registration number of a business. It includes a state code and a check character.
_Avoid_: GST number, tax ID

**is_valid_gstin**:
The one SQL function we add to DuckDB (ADR-0002). It runs the same shape, state-code and check-character test as ingestion. A NULL cell gives NULL, so an empty cell is not counted as an invalid GSTIN.

**HSN code**:
The product classification code on a GST invoice. SAC is the same for services.
_Avoid_: Product code

**CGST / SGST / IGST**:
The parts of GST. A sale in the same state has CGST + SGST. A sale to another state has IGST.

**Lakh / Crore**:
Indian number units: 1 lakh = 100,000; 1 crore = 10,000,000.

**Financial year (FY)**:
The Indian accounting year, 1 April to 31 March. "FY 2024-25" starts on 1 April 2024.
_Avoid_: Fiscal year, year

**Dr / Cr**:
Debit and credit sides of a ledger entry.

### Questions and answers

**Lookup question**:
A question answered by finding specific rows, for example "Which customer has invoice INV/24-25/0412?"
_Avoid_: Search query, retrieval question

**Aggregate question**:
A question answered by calculating over many rows, for example a total, count, average or top-k.
_Avoid_: Analytics query, math question

**Route**:
The path chosen for a question: lookup, aggregate, hybrid or out of scope.
_Avoid_: Intent, mode

**Row-group**:
A set of neighbouring data rows from one table, stored together with the table's header and location. It is the unit that search returns.
_Avoid_: Chunk (in domain talk), passage, document

**Contextual header**:
The text at the start of a row-group that names the workbook, sheet, table and rows.
_Avoid_: Prefix, title

**Token budget**:
The largest size, in embedding-model tokens, of one row-group (default 400, allowed 200–800). The contextual header counts. A single row that is longer is split by columns.
_Avoid_: Chunk size

**Content hash**:
SHA-256 of a row-group's text. If it is unchanged in a new version, the old embedding is reused.

**Publish**:
The step that makes a new workbook version current and retires the old one, in one transaction.
_Avoid_: Activate, deploy

**Ingest job**:
A row in `ingest_jobs`: one upload waiting for, or in, parsing and indexing.

**Baseline chunk**:
A fixed-size piece of plain table text, used only by ablation A0. It has no header, no row borders and no filters. It is what row-groups must beat.
_Avoid_: Naive chunk

**SQL guard**:
The check that parses model-written SQL and allows only one SELECT on the views the user may read. The text that runs is rebuilt from the parsed tree.
_Avoid_: Sanitizer

**Table snapshot**:
A Parquet file with the typed values of one table, read by the SQL tool. Totals rows are not in it.
_Avoid_: Export, dump

**Verifier**:
The deterministic check that every cited source exists and every value in an answer is in a cited source. No model is used.
_Avoid_: Fact checker, grader

**Candidate**:
A row-group that the first search stage returns, before rerank.

**Source**:
A row-group or SQL result given to the model and labelled `[S#]` or `[SQL]`.
_Avoid_: Context, evidence (when it means a prompt item)

**Citation**:
A reference from a statement in an answer to the source that supports it.
_Avoid_: Reference, footnote

**Grounded answer**:
An answer in which every statement has a citation and every number appears in a cited source.
_Avoid_: Faithful answer, verified answer

**Decline**:
An answer that says the data does not contain the answer, and why.
_Avoid_: Refusal, fallback

**Access group**:
A named group of users that may see a workbook, for example `finance` or `hr`.
_Avoid_: Role, permission

**Leak**:
A restricted row-group in a prompt for a user who may not see it. A leak is a failure even if the answer looks correct.
_Avoid_: Exposure

### Evaluation

**Eval set**:
The fixed, labelled list of questions used to measure the system.
_Avoid_: Test set, benchmark

**Needed evidence**:
The sheet and row ranges that contain the answer to an eval question.
_Avoid_: Gold chunks, ground truth chunks

**Trap question**:
An eval question that tests a known failure: stale version, restricted data, near-identical code, or instructions inside a cell.

**Evidence coverage**:
True when all needed evidence for a question is in the top results.
_Avoid_: Full recall

**End-to-end success**:
An answer that is correct, permitted and free of unsupported statements.
_Avoid_: Accuracy

**Ablation**:
One eval run with a named set of components switched on (A0–A5), to measure what each component adds.
_Avoid_: Experiment, variant

**Failure stage**:
The pipeline step that caused a wrong answer: retrieval, ranking, routing, SQL or generation.

**Decline threshold (τ)**:
The lowest top-source score at which the system still answers. Below it, it declines with `low_score`. Chosen on a train split, reported on a held-out split (`eval/sweeps.py`).
_Avoid_: Cutoff, confidence

**LLM middleware**:
A class that wraps an `LLMClient` and does one job (retry, fallback, budget, PII, review, guardrails). See ADR-0008.
_Avoid_: Plugin, hook

**Graceful degradation**:
When the model fails, the answer is a decline that still shows the matched rows, not an error.

**Review gate**:
The place where a person approves a high-risk model call. The default gate denies.

**Query graph**:
The LangGraph state graph that runs one question: route, then search and SQL (at the same time for HYBRID), then the answer graph. See ADR-0009.
_Avoid_: Pipeline (the eval word for one ablation), chain

**Answer graph**:
The LangGraph subgraph that builds the prompt, calls the model, verifies the answer, retries once and declines. The retry rule is one edge of it.

**Thread**:
One conversation. The API gives a `thread_id`; sending it back makes the next question a follow-up. A thread belongs to one tenant and user. Its memory is a LangGraph checkpoint (ADR-0010).
_Avoid_: Session, chat

**Turn**:
One question with its answer and the citation places. Memory stores turns, never row text.

**Preference**:
A short setting a person types to be remembered across conversations ("my financial year starts in April"). It holds no personal identifiers and no data facts.
_Avoid_: Profile, long-term fact

**Plan**:
A short structured note (tables, filters, steps) made before SQL for AGGREGATE and HYBRID questions. A hint for the SQL writer and a line in the trace. It is not shown as the answer and is never a source.
_Avoid_: Chain of thought, reasoning

**MCP server**:
The read-only tool server (`search_rows`, `run_sql`, `list_workbooks`, `get_schema`) for other AI clients. It runs as one user named by a token.
