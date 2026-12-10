---
status: accepted
---

# Aggregate questions use text-to-SQL on DuckDB, never LLM-generated pandas code

The LLM writes one SQL `SELECT`. A sqlglot guard checks it (single statement, SELECT only, allow-listed views, no file or extension functions, forced LIMIT). DuckDB runs it on read-only views that contain only the tables the user may see. We do not let the LLM write pandas/Python, because executing model-written Python is remote code execution, and a prompt-injection cell in a spreadsheet could take control of it. SQL can be parsed and checked; Python cannot be checked to the same level.

## Considered options
- Text-to-pandas (`df.query` / generated Python in a sandbox): more flexible, but needs a real sandbox and still leaks data through side channels. Rejected.
- Pre-built aggregate functions only: safe but cannot answer open questions. Rejected.

## Consequences
- Each table is also stored as a Parquet snapshot at ingest time.
- Access control for aggregates is enforced by which views exist, not by the prompt.
- Amendment 2026-12-10: the guard allows the functions listed in `tools/sql/functions.py` (today only `is_valid_gstin`, one argument) and refuses every other unknown function. These are fixed code, registered before the configuration is locked; the model cannot define or change one. A new name needs a line here. A Python function holds the GIL per row, so the time limit may not stop it on a very large table (not tested).
