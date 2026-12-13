"""Pipeline artefacts that need no database and no model: parsed workbooks, row-groups, table
snapshots, SQL guard verdicts and reference SQL. Every file is the real output of our code."""

import csv
import tempfile
from pathlib import Path
from typing import Any

import duckdb

from excelrag.core.errors import SqlRejectedError
from excelrag.core.paths import SYNTH_OUT_DIR
from excelrag.features.evaluate.demo.files import RAW_DIR, write_json
from excelrag.features.ingest.chunking.tokens import HfTokenCounter, TokenCounter, WhitespaceCounter
from excelrag.features.ingest.chunking.workbook import chunk_workbook
from excelrag.features.ingest.ingestion.models import ParsedTable, ParsedWorkbook
from excelrag.features.ingest.ingestion.pipeline import parse_workbook
from excelrag.features.ingest.ingestion.snapshot import TableSnapshot, build_snapshots
from excelrag.features.query.sql.catalog import TableInfo
from excelrag.features.query.sql.executor import execute
from excelrag.features.query.sql.guard import guard
from excelrag.formats.columns_i18n import map_column

_SHOWN_ROWS = 15

# Reference queries, written by hand (not by a model): they show what the SQL tool runs and that
# the answer equals the generator's ground truth. In live mode the model writes its own SQL.
REFERENCE_SQL = {
    "q014": "SELECT SUM(taxable_value) FROM gst_sales_fy24_25__sales",
    "q015": "SELECT SUM(cgst) FROM gst_sales_fy24_25__sales",
    "q016": "SELECT COUNT(*) FROM gst_sales_fy24_25__sales",
    "q017": "SELECT SUM(stock) FROM inventory_mar25__stock WHERE warehouse = 'Indore'",
    "q018": "SELECT SUM(valuation) FROM inventory_mar25__stock",
    "q019": "SELECT COUNT(*) FROM inventory_mar25__stock WHERE warehouse = 'Mumbai'",
    "q020": "SELECT SUM(debit) FROM ledger_fy24_25__ledger WHERE party = 'Patel Hardware'",
}

GUARD_CASES = [
    ("A normal total", "SELECT SUM(taxable_value) FROM gst_sales_fy24_25__sales"),
    ("Group by", "SELECT warehouse, SUM(stock) FROM inventory_mar25__stock GROUP BY warehouse"),
    ("Delete rows", "DELETE FROM gst_sales_fy24_25__sales"),
    ("Drop a table", "DROP TABLE gst_sales_fy24_25__sales"),
    ("Two statements", "SELECT 1; DROP TABLE gst_sales_fy24_25__sales"),
    ("Read a file", "SELECT * FROM read_csv('/etc/passwd')"),
    ("Read a parquet file", "SELECT * FROM read_parquet('data/tables/x.parquet')"),
    ("Change a setting", "SET enable_external_access = true"),
    ("Attach a database", "ATTACH 'other.db'"),
    ("Read the salaries table", "SELECT * FROM ledger_fy24_25__salaries"),
    ("Hide a drop in a comment", "SELECT 1 FROM gst_sales_fy24_25__sales -- ; DROP TABLE x"),
    ("No limit, huge number", "SELECT * FROM gst_sales_fy24_25__sales LIMIT 99999999"),
    ("Make data from nothing", "SELECT * FROM generate_series(1, 100000000000)"),
]


def _counter() -> TokenCounter:
    try:
        return HfTokenCounter("BAAI/bge-m3")
    except Exception:  # noqa: BLE001 - offline: the demo still builds, with word counts
        return WhitespaceCounter()


def _table_json(table: ParsedTable) -> dict[str, Any]:
    mappings = [map_column(name) for name in table.header.names]
    return {
        "name": table.name,
        "title": table.title,
        "header_rows": [table.header.first_row, table.header.last_row],
        "header_confidence": table.header.confidence,
        "flags": table.flags,
        "columns": [
            {
                "raw": c.raw_name,
                "canonical": c.canonical,
                "lang": c.lang,
                "dtype": c.dtype,
                "null_pct": c.null_pct,
                "top_values": [v.model_dump() for v in c.top_values],
                "min": c.min,
                "max": c.max,
            }
            for c in table.schema_card.columns
        ],
        "mapped_lang": [m.lang for m in mappings],
        "row_count": len(table.rows),
        "rows": [
            {
                "row": r.row_number,
                "total": r.is_total_row,
                "cells": [{"v": c.display, "flags": c.flags} for c in r.cells],
            }
            for r in table.rows[:_SHOWN_ROWS]
        ],
    }


def _workbook_json(key: str, workbook: ParsedWorkbook) -> dict[str, Any]:
    return {
        "path": key,
        "sheets": [
            {"name": s.name, "hidden": s.hidden, "tables": [_table_json(t) for t in s.tables]}
            for s in workbook.sheets
        ],
        "join_hints": [h.model_dump() for h in workbook.join_hints],
    }


def _parquet_to_csv(snapshot: TableSnapshot, path: Path) -> None:
    rows = duckdb.connect().execute(f"SELECT * FROM read_parquet('{snapshot.parquet_path}')")  # noqa: S608
    header = [d[0] for d in rows.description]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows.fetchall())


def _guard_verdicts(views: set[str]) -> list[dict[str, Any]]:
    verdicts = []
    for label, sql in GUARD_CASES:
        try:
            checked = guard(sql, views)
            verdicts.append({"label": label, "sql": sql, "allowed": True, "runs": checked.sql})
        except SqlRejectedError as error:
            verdicts.append({"label": label, "sql": sql, "allowed": False, "reason": str(error)})
    return verdicts


def _table_infos(snapshots: list[TableSnapshot], workbook: str) -> list[TableInfo]:
    return [
        TableInfo(
            workbook_name=workbook, version=1, n_rows=s.n_rows, **s.model_dump(exclude={"n_rows"})
        )
        for s in snapshots
    ]


def build_static(out_raw: Path = RAW_DIR) -> dict[str, Any]:
    """Write the raw artefact files and return the summary the UI shows on the first screen."""
    counter = _counter()
    scratch = Path(tempfile.mkdtemp())
    workbooks, snapshots_by_file, chunk_counts = [], {}, {}
    for path in sorted(SYNTH_OUT_DIR.rglob("*.xlsx")):
        key = path.relative_to(SYNTH_OUT_DIR).as_posix()
        parsed = parse_workbook(path)
        parsed = parsed.model_copy(update={"file_name": path.name})
        workbooks.append(_workbook_json(key, parsed))
        write_json(out_raw / "ingest" / f"{key.replace('/', '__')}.json", workbooks[-1])
        groups = chunk_workbook(parsed, counter=counter)
        chunk_counts[key] = len(groups)
        write_json(
            out_raw / "chunks" / f"{key.replace('/', '__')}.json",
            [g.model_dump() for g in groups],
        )
        snaps = build_snapshots(parsed, scratch / key.replace("/", "__"))
        snapshots_by_file[key] = snaps
        for snap in snaps:
            _parquet_to_csv(
                snap, out_raw / "tables" / f"{key.replace('/', '__')}__{snap.view_name}.csv"
            )
            write_json(
                out_raw / "tables" / f"{key.replace('/', '__')}__{snap.view_name}.columns.json",
                [c.model_dump() for c in snap.columns],
            )
    current = {
        s.view_name: s
        for key, snaps in snapshots_by_file.items()
        if key != "GST_Sales_FY24-25.xlsx"
        for s in snaps
    }
    # The guard demo runs as a finance user: the hr-only Salaries sheet has no view for them.
    views = {v for v in current if not v.endswith("__salaries")}
    write_json(out_raw / "guard.json", _guard_verdicts(views))
    infos = [
        i
        for key, snaps in snapshots_by_file.items()
        if key != "GST_Sales_FY24-25.xlsx"
        for i in _table_infos(snaps, key)
    ]
    write_json(out_raw / "sql_reference.json", _run_reference(infos))
    return {
        "workbooks": workbooks,
        "chunk_counts": chunk_counts,
        "tables": {k: [s.view_name for s in v] for k, v in snapshots_by_file.items()},
    }


def _run_reference(infos: list[TableInfo]) -> list[dict[str, Any]]:
    import json

    from excelrag.core.paths import QUESTIONS_FILE

    questions = {
        q["id"]: q for q in map(json.loads, QUESTIONS_FILE.read_text(encoding="utf-8").splitlines())
    }
    out = []
    for qid, sql in REFERENCE_SQL.items():
        result = execute(sql, infos)
        value = result.rows[0][0]
        out.append(
            {
                "id": qid,
                "question": questions[qid]["question"],
                "sql": sql,
                "result": str(value),
                "expected": questions[qid]["expected_answer"],
                "matches": abs(float(str(value)) - float(questions[qid]["expected_answer"]))
                <= 0.01,
            }
        )
    return out


def build_eval_files(demo_dir: Path) -> None:
    """The question set and the saved eval reports (A0-A2), as the UI reads them."""
    import json

    from excelrag.core.paths import EVAL_REPORTS_DIR, QUESTIONS_FILE

    questions = [
        json.loads(line) for line in QUESTIONS_FILE.read_text(encoding="utf-8").splitlines()
    ]
    write_json(demo_dir / "questions.json", questions)
    runs = []
    for label in ("A0", "A1", "A2", "A3"):
        files = sorted(EVAL_REPORTS_DIR.glob(f"*-{label}.json"))
        if files:
            runs.append(
                {
                    "label": label,
                    "file": files[-1].name,
                    "scores": json.loads(files[-1].read_text(encoding="utf-8")),
                }
            )
    write_json(demo_dir / "eval.json", {"runs": runs})
