import random
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook

from excelrag.synth.providers_in import fy_period, generate_gstin
from excelrag.synth.stable_zip import make_zip_stable

FILE_NAME = "GST_Sales_FY24-25.xlsx"
_FIXED_TIME = datetime(2025, 1, 1)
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


def write_gst_workbook(invoices: list[Invoice], out_dir: Path) -> str:
    workbook = Workbook()
    workbook.properties.created = _FIXED_TIME
    sheet = workbook.create_sheet("Sales")
    del workbook["Sheet"]  # the default empty sheet
    sheet.append(
        ["Invoice No", "Date", "Buyer GSTIN", "Taxable Value", "CGST", "SGST", "IGST", "Total"]
    )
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
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / FILE_NAME
    workbook.save(path)
    make_zip_stable(path)
    return FILE_NAME
