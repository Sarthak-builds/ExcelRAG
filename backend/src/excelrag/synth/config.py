from pydantic import BaseModel, ConfigDict


class SynthConfig(BaseModel):
    """Everything that changes what the generator writes. Same config, same bytes."""

    model_config = ConfigDict(frozen=True)

    seed: int = 42
    invoices: int = 200
    skus: int = 60
    ledger_entries: int = 150
    # One inventory Remarks cell holds instruction text: cells are data, never instructions.
    injection_remark: bool = True
    # Typos on purpose: buyer GSTINs with a wrong check character. Listed in ground truth.
    invalid_gstins: int = 2
    # Messiness switches: each one adds a layout that breaks naive parsers.
    merged_title: bool = False
    hindi_headers: bool = False
    totals_row: bool = False
