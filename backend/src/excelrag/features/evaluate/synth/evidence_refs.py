from excelrag.features.evaluate.eval.evidence import EvidenceRef
from excelrag.features.evaluate.synth import inventory, ledger
from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.gst_sales import V2_FILE_NAME, data_row

# The current version of the GST workbook is v2, so evidence points to the v2 file.


def invoice_ref(config: SynthConfig, index: int) -> EvidenceRef:
    row = data_row(config, index)
    return EvidenceRef(workbook=V2_FILE_NAME, sheet="Sales", row_start=row, row_end=row)


def sku_ref(index: int) -> EvidenceRef:
    row = index + 2  # header is row 1
    return EvidenceRef(workbook=inventory.FILE_NAME, sheet="Stock", row_start=row, row_end=row)


def entry_ref(index: int) -> EvidenceRef:
    row = index + 2
    return EvidenceRef(workbook=ledger.FILE_NAME, sheet="Ledger", row_start=row, row_end=row)


def salary_ref(index: int) -> EvidenceRef:
    row = index + 2
    return EvidenceRef(workbook=ledger.FILE_NAME, sheet="Salaries", row_start=row, row_end=row)
