from excelrag.features.evaluate.eval.access_rules import is_restricted
from excelrag.features.evaluate.eval.evidence import EvidenceRef


def _ref(workbook: str, sheet: str) -> EvidenceRef:
    return EvidenceRef(workbook=workbook, sheet=sheet, row_start=2, row_end=2)


def test_salaries_sheet_is_restricted_when_user_is_not_in_hr() -> None:
    assert is_restricted(_ref("Ledger_FY24-25.xlsx", "Salaries"), ["finance"])
    assert not is_restricted(_ref("Ledger_FY24-25.xlsx", "Salaries"), ["hr"])


def test_other_ledger_sheet_is_open_to_finance() -> None:
    assert not is_restricted(_ref("Ledger_FY24-25.xlsx", "Vouchers"), ["finance"])


def test_folder_path_does_not_hide_the_workbook_rule() -> None:
    assert is_restricted(_ref("v2/Ledger_FY24-25.xlsx", "Salaries"), ["finance"])
