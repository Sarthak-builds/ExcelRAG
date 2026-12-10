import duckdb
from duckdb.sqltypes import BOOLEAN, VARCHAR

from excelrag.ingestion.normalize.identifiers import is_valid_gstin

# The only functions we add to DuckDB (ADR-0002). They are our own fixed code: the model can call
# them by name but cannot define or change one. The guard allows these names, with this many
# arguments, and no others.
GSTIN_CHECK = "is_valid_gstin"
ALLOWED_FUNCTIONS = {GSTIN_CHECK: 1}  # name -> number of arguments


def register(connection: duckdb.DuckDBPyConnection) -> None:
    """Add the allowed functions. Call it before the configuration is locked. A NULL cell gives
    NULL (DuckDB's default), so an empty GSTIN cell is not counted as an invalid one."""
    connection.create_function(GSTIN_CHECK, is_valid_gstin, [VARCHAR], BOOLEAN)
