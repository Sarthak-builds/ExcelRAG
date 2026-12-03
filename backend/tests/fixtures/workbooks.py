"""Small hand-made workbooks, built in code so no binary .xlsx files are committed."""

from datetime import date
from pathlib import Path

from openpyxl import Workbook


def _save(workbook: Workbook, path: Path) -> Path:
    workbook.save(path)
    return path


def spanning_header(path: Path) -> Path:
    """`Tax` is merged over CGST, SGST and IGST (C1:E1)."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["Invoice No", "Taxable Value", "Tax", None, None, "Total"])
    sheet.merge_cells("C1:E1")
    sheet.append([None, None, "CGST", "SGST", "IGST", None])
    sheet.append(["INV/24-25/0001", 1000, 90, 90, 0, 1180])
    return _save(workbook, path)


def spanning_row_label(path: Path) -> Path:
    """`Supplier` is merged over three data rows (A2:A4)."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["Supplier", "Item", "Amount"])
    sheet.append(["Sharma Traders", "Bolt", 100])
    sheet.append([None, "Nut", 50])
    sheet.append([None, "Washer", 25])
    sheet.merge_cells("A2:A4")
    return _save(workbook, path)


def merged_block_in_data(path: Path) -> Path:
    """A 2x2 block of data is merged (C3:D4)."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["Item", "Qty", "Rate", "Note"])
    sheet.append(["Bolt", 10, 5, "ok"])
    sheet.append(["Nut", 20, 7, None])
    sheet.append(["Washer", 30, None, None])
    sheet.merge_cells("C3:D4")
    return _save(workbook, path)


def plain(path: Path, rows: int = 3) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["Item", "Qty"])
    for number in range(rows):
        sheet.append([f"item-{number}", number])
    return _save(workbook, path)


def many_sheets(path: Path, count: int) -> Path:
    workbook = Workbook()
    for number in range(count):
        workbook.create_sheet(f"S{number}")
    return _save(workbook, path)


def zip_bomb(path: Path) -> Path:
    """A zip with one entry of zeros: a few KB on disk, 5 MB unpacked (ratio far above 100)."""
    import zipfile

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/workbook.xml", b"\0" * 5_000_000)
    return path


def formula_without_cached_value(path: Path) -> Path:
    """openpyxl writes a formula but no cached result, as a file that was never opened in Excel."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["Qty", "Rate", "Amount"])
    sheet.append([2, 50, "=A2*B2"])
    return _save(workbook, path)


def hidden_parts(path: Path) -> Path:
    """A hidden sheet, and a hidden row (3) and column (C) on the visible sheet."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Visible"
    sheet.append(["A", "B", "C"])
    sheet.append([1, 2, 3])
    sheet.append([4, 5, 6])
    sheet.row_dimensions[3].hidden = True
    sheet.column_dimensions["C"].hidden = True
    secret = workbook.create_sheet("Secret")
    secret.append(["scratch", "note"])
    secret.append(["x", 1])
    secret.sheet_state = "hidden"
    return _save(workbook, path)


def number_formats(path: Path) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["Amount", "Day", "Rate"])
    sheet.append([1234567.5, None, 0.125])
    sheet["B2"] = date(2024, 4, 1)
    sheet["A2"].number_format = "#,##0.00"
    sheet["B2"].number_format = "dd-mmm-yy"
    sheet["C2"].number_format = "0.00%"
    return _save(workbook, path)


def two_tables(path: Path) -> Path:
    """Two tables, split by two blank rows (rows 4 and 5)."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Reports"
    sheet.append(["Invoice No", "Amount"])
    sheet.append(["INV/1", 100])
    sheet.append(["INV/2", 200])
    sheet.append([])
    sheet.append([])
    sheet.append(["SKU", "Qty"])
    sheet.append(["S1", 5])
    return _save(workbook, path)


def semicolon_csv(path: Path) -> Path:
    path.write_text("Item;Qty\nBolt;10\nNut;20\n", encoding="utf-8")
    return path


def text_dates(path: Path) -> Path:
    """A Date column typed as text, where nothing tells DD/MM from MM/DD."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["Invoice No", "Date", "Amount"])
    sheet.append(["INV/1", "01/04/2024", 100])
    sheet.append(["INV/2", "02/05/2024", 200])
    return _save(workbook, path)


def tally_ledger(path: Path) -> Path:
    """A Tally-style party ledger: company name, period, text dates, Dr and Cr columns, totals."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Ledger"
    sheet.append(["Sharma Traders"])
    sheet.append(["Ledger Account"])
    sheet.append(["1-Apr-2024 to 31-Mar-2025"])
    sheet.append([])
    sheet.append(["Date", "Particulars", "Vch Type", "Vch No.", "Debit", "Credit"])
    sheet.append(["1-Apr-24", "Opening Balance", None, None, 5000.00, None])
    sheet.append(["5-Apr-24", "Sales A/c", "Sales", "1", 11800.00, None])
    sheet.append(["9-Apr-24", "Bank A/c", "Receipt", "2", None, 6000.00])
    sheet.append(["Total", None, None, None, 16800.00, 6000.00])
    for row in (1, 2, 3):
        sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    return _save(workbook, path)


def gst_return(path: Path) -> Path:
    """A GSTR-1 style B2B table: a title, two header rows with merged groups, a totals row."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "B2B"
    sheet.append(["GSTR-1: B2B Invoices"])
    sheet.append([])
    sheet.append(["GSTIN/UIN of Recipient", "Invoice Details", None, None, "Taxable Value"])
    sheet["F3"], sheet["I3"] = "Tax Amount", None
    sheet.append([None, "Invoice Number", "Invoice Date", "Invoice Value", None])
    sheet["F4"], sheet["G4"], sheet["H4"] = "Integrated Tax", "Central Tax", "State/UT Tax"
    sheet.append(["27AAPFU0939F1ZV", "INV/24-25/0001", "05/04/2024", 11800, 10000])
    sheet["F5"], sheet["G5"], sheet["H5"] = 0, 900, 900
    sheet.append(["27AAPFU0939F1ZW", "INV/24-25/0002", "09/04/2024", 5900, 5000])
    sheet["F6"], sheet["G6"], sheet["H6"] = 0, 450, 450
    sheet.append(["Total", None, None, 17700, 15000])
    sheet["F7"], sheet["G7"], sheet["H7"] = 0, 1350, 1350
    sheet.merge_cells("B3:D3")
    sheet.merge_cells("F3:H3")
    return _save(workbook, path)


def stock_register(path: Path) -> Path:
    """A stock register: item groups merged down the rows, a hidden column, lakh text values."""
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Stock"
    sheet.append(["Stock Register - Indore Godown"])
    sheet.append(["Item Group", "Item", "Opening", "Receipts", "Issues", "Value"])
    sheet.append(["Fasteners", "Steel Bolt M8", 100, 50, 30, "1,23,456.78"])
    sheet.append([None, "Steel Nut M8", 200, 0, 40, "2,500.00"])
    sheet.append([None, "Washer 8mm", 300, 100, 10, "999.50"])
    sheet.append(["Wire", "Copper Wire 2mm", 50, 25, 5, "12,00,000.00"])
    sheet.append([None, "PVC Wire 1mm", 80, 0, 20, "45,000.00"])
    sheet.merge_cells("A3:A5")
    sheet.merge_cells("A6:A7")
    sheet.column_dimensions["C"].hidden = True
    return _save(workbook, path)
