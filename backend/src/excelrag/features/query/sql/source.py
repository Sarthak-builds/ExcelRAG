from excelrag.features.query.generation.prompt import PromptSource
from excelrag.features.query.sql.generate import SqlOutcome
from excelrag.features.query.sql.render import render_result


def sql_source(outcome: SqlOutcome) -> PromptSource:
    """The SQL result as the source `[SQL]`: the verifier checks answer numbers against it."""
    return PromptSource(
        label="SQL",
        kind="sql",
        workbook_name="SQL result",
        sheet=", ".join(outcome.result.views),
        text=render_result(outcome.result, outcome.rows_by_view),
    )
