# 02 — Ingestion

- status: not started
- branch: `phase/02-ingestion`
- arch: `architecture.md` §4

## Goal
Turn any messy workbook into a clean `ParsedWorkbook`: tables found, headers detected, merged cells expanded, columns mapped to canonical names, values parsed (₹, lakh/crore, dates, GSTIN), and a schema card per table. Pure code: no DB.

## Concepts
- Structure-aware splitting starts with knowing the structure: tables, headers, totals rows (Slide 5) → `segmenter.py`, `header_detect.py`.
- Metadata is created at ingest time, not later (Slide 6) → schema card, row numbers, flags.
- Exact codes must survive parsing unchanged for BM25 later (Slide 9) → `identifiers.py`.
- Displayed value vs canonical value: the citation must match what the user sees → `numbers_inr.py`, `dates.py`.

## Scope
- In: modules in arch §4; CLI `excelrag inspect <file>`.
- Out: chunking, DB, embeddings (Phase 3).

## Acceptance criteria
- Given every synthetic workbook and every hand-made fixture, when `excelrag inspect` runs, then it prints schema cards and the output matches the stored snapshot.
- Given a sheet with two tables split by blank rows, then two tables are returned with correct Excel row numbers.
- Given a merged header "Tax" over CGST/SGST/IGST, then the columns are `Tax › CGST`, `Tax › SGST`, `Tax › IGST`.
- Given Hindi headers, then canonical columns equal those of the English twin file.
- Given a formula cell without a cached value, then the value is empty and flagged `value_missing_formula`.
- Given a file > 50 MB or with a zip-bomb ratio, then parsing stops with a clear error before full decompression.

## Tasks (one task = one session)
### 2.1 Indian number parsing — You-test
Tests: table-driven cases from arch §4.5; Hypothesis `parse_inr(format_inr(x)) == x`; invalid input → typed error.
Build: `ingestion/normalize/numbers_inr.py`.

### 2.2 Dates and periods — AI
Tests: Excel serials; DD/MM preferred; `1-Apr-24`; per-column vote; ambiguity flag; `FY 2024-25`, `Q2 FY25` ranges.
Build: `ingestion/normalize/dates.py`.

### 2.3 Identifiers — You-test
Tests: GSTIN valid/invalid checksum; state code → state; HSN, PAN, invoice patterns; codes extracted unchanged.
Build: `ingestion/normalize/identifiers.py`.

### 2.4 Bilingual column mapping — AI
Tests: English, Devanagari, Hinglish → same canonical; unmapped keeps raw; lexicon file validates.
Build: `ingestion/normalize/columns_i18n.py`, `lexicon/columns.yaml`.

### 2.5 Merged cells — You-test
Tests (hand-made fixtures): spanning header; spanning row label; merged block inside data.
Build: `ingestion/merged_cells.py`.

### 2.6 Table segmentation — AI
Tests: two tables; title row → `table_title`; totals row flagged; notes below table ignored.
Build: `ingestion/segmenter.py`.

### 2.7 Header detection — You-test
Tests: header on row 1; header on row 4 under a title; two-row header joined with `›`; duplicate/empty names; confidence value.
Build: `ingestion/header_detect.py`.

### 2.8 Profiler + join hints — AI
Tests: dtypes, null %, min/max, top-k; `invoice_no` in two sheets → join hint.
Build: `ingestion/profiler.py`.

### 2.9 Pipeline + reader + CLI — AI
Tests: snapshot of `ParsedWorkbook` per fixture; hidden sheet tagged; size and zip-bomb limits; `.xls` and `.csv` paths.
Build: `ingestion/reader.py`, `ingestion/pipeline.py`, `excelrag inspect`.

## Interfaces
`parse_workbook(path, options) -> ParsedWorkbook(sheets: [Sheet(tables: [Table(header, rows, schema_card, flags)])])`. Each row keeps its Excel row number. Each cell keeps `display` and `value`.

## Security notes
- defusedxml; uncompressed-size check before load; file-size and cell limits.
- Cell text is data. Do not evaluate or follow it.

## Eval impact
None directly. Phase 3 uses this output for baseline A0/A1.

## Done
- [ ] all acceptance criteria pass
- [ ] coverage ≥ 85 % on `ingestion/`
- [ ] snapshots reviewed by you
- [ ] progress-tracker updated
