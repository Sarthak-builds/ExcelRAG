import random
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook

from excelrag.features.evaluate.synth.config import SynthConfig
from excelrag.features.evaluate.synth.providers_in import (
    HINDI_HEADERS,
    HINDI_TOTALS_LABEL,
    corrupt_gstin,
    generate_gstin,
)
from excelrag.features.evaluate.synth.stable_zip import save_stable
from excelrag.formats.dates import fy_period

FILE_NAME = "GST_Sales_FY24-25.xlsx"
V2_DIR = "v2"  # a new upload of the same workbook keeps its file name
V2_FILE_NAME = f"{V2_DIR}/{FILE_NAME}"
HEADERS = ("Invoice No", "Date", "Buyer GSTIN", "Taxable Value", "CGST", "SGST", "IGST", "Total")
_RATES = (Decimal("5"), Decimal("12"), Decimal("18"))


@dataclass(frozen=True)
class Invoice:
    invoice_no: str
    invoice_date: date
    buyer_gstin: str
    taxable_value: Decimal
    cgst: Decimal
    sgst: Decimal
    igst: Decimal

    @property
    def total(self) -> Decimal:
        return self.taxable_value + self.cgst + self.sgst + self.igst


def build_invoices(rng: random.Random, count: int) -> list[Invoice]:
    seller_state = "27"
    start, end = fy_period(2024)
    invoices = []
    for number in range(1, count + 1):
        taxable = Decimal(rng.randint(1_000, 5_000_000)) / 100
        tax = (taxable * rng.choice(_RATES) / 100).quantize(Decimal("0.01"))
        buyer = generate_gstin(rng)
        same_state = buyer.startswith(seller_state)
        half = (tax / 2).quantize(Decimal("0.01"))
        invoices.append(
            Invoice(
                invoice_no=f"INV/24-25/{number:04d}",
                invoice_date=date.fromordinal(rng.randint(start.toordinal(), end.toordinal())),
                buyer_gstin=buyer,
                taxable_value=taxable.quantize(Decimal("0.01")),
                cgst=half if same_state else Decimal("0.00"),
                sgst=tax - half if same_state else Decimal("0.00"),
                igst=Decimal("0.00") if same_state else tax,
            )
        )
    return invoices


def column_totals(invoices: list[Invoice]) -> dict[str, Decimal]:
    return {
        "Taxable Value": sum((i.taxable_value for i in invoices), Decimal(0)),
        "CGST": sum((i.cgst for i in invoices), Decimal(0)),
        "SGST": sum((i.sgst for i in invoices), Decimal(0)),
        "IGST": sum((i.igst for i in invoices), Decimal(0)),
        "Total": sum((i.total for i in invoices), Decimal(0)),
    }


def corrupt_gstins(
    rng: random.Random, invoices: list[Invoice], count: int
) -> tuple[list[Invoice], list[str]]:
    """Give `count` invoices a buyer GSTIN with a wrong check character. Returns their numbers."""
    picked = sorted(rng.sample(range(len(invoices)), count))
    corrupted = list(invoices)
    for i in picked:
        corrupted[i] = replace(invoices[i], buyer_gstin=corrupt_gstin(invoices[i].buyer_gstin))
    return corrupted, [invoices[i].invoice_no for i in picked]


def data_row(config: SynthConfig, index: int) -> int:
    """Excel row (1-based) of invoice `index`: optional title row, header row, then data."""
    return index + 2 + (1 if config.merged_title else 0)


def revise_invoices(
    rng: random.Random, invoices: list[Invoice], count: int
) -> tuple[list[Invoice], list[int]]:
    """Make v2: `count` invoices get double amounts (a quantity fix). Returns their indexes."""
    changed = sorted(rng.sample(range(len(invoices)), count))
    revised = list(invoices)
    for i in changed:
        inv = invoices[i]
        revised[i] = replace(
            inv,
            taxable_value=inv.taxable_value * 2,
            cgst=inv.cgst * 2,
            sgst=inv.sgst * 2,
            igst=inv.igst * 2,
        )
    return revised, changed


def write_gst_workbook(
    invoices: list[Invoice], out_dir: Path, config: SynthConfig, name: str = FILE_NAME
) -> str:
    workbook = Workbook()
    sheet = workbook.create_sheet("Sales")
    del workbook["Sheet"]  # the default empty sheet
    if config.merged_title:
        sheet.append(["GST Sales Register FY 2024-25"])
        sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(HEADERS))
    sheet.append([HINDI_HEADERS[h] if config.hindi_headers else h for h in HEADERS])
    for inv in invoices:
        sheet.append(
            [
                inv.invoice_no,
                inv.invoice_date,
                inv.buyer_gstin,
                inv.taxable_value,
                inv.cgst,
                inv.sgst,
                inv.igst,
                inv.total,
            ]
        )
    if config.totals_row:
        label = HINDI_TOTALS_LABEL if config.hindi_headers else "Grand Total"
        sheet.append([label, None, None, *column_totals(invoices).values()])
    save_stable(workbook, out_dir / name)
    return name
