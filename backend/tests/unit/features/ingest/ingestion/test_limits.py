from pathlib import Path

import pytest

from excelrag.core.errors import (
    FileTooLargeError,
    TooManySheetsError,
    UnsupportedFileError,
    ZipBombError,
)
from excelrag.features.ingest.ingestion.limits import IngestionLimits, check_file
from tests.fixtures import workbooks


def test_check_file_accepts_a_small_workbook(tmp_path: Path) -> None:
    check_file(workbooks.plain(tmp_path / "a.xlsx"), IngestionLimits())


def test_check_file_raises_when_the_file_is_larger_than_the_limit(tmp_path: Path) -> None:
    path = workbooks.plain(tmp_path / "a.xlsx")

    with pytest.raises(FileTooLargeError):
        check_file(path, IngestionLimits(max_file_bytes=100))


def test_check_file_raises_for_a_zip_bomb_before_unpacking_it(tmp_path: Path) -> None:
    path = workbooks.zip_bomb(tmp_path / "bomb.xlsx")
    assert path.stat().st_size < 50_000  # small on disk

    with pytest.raises(ZipBombError):
        check_file(path, IngestionLimits())


def test_check_file_raises_when_the_unpacked_size_is_above_the_limit(tmp_path: Path) -> None:
    path = workbooks.plain(tmp_path / "a.xlsx")

    with pytest.raises(ZipBombError):
        check_file(path, IngestionLimits(max_uncompressed_bytes=1_000, max_ratio=10_000))


def test_check_file_raises_when_there_are_too_many_sheets(tmp_path: Path) -> None:
    path = workbooks.many_sheets(tmp_path / "s.xlsx", count=5)

    with pytest.raises(TooManySheetsError):
        check_file(path, IngestionLimits(max_sheets=3))


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("a.exe", b"MZ\x90\x00"),
        ("a.xlsx", b"this is not a zip"),
        ("a.xls", b"PK\x03\x04 not a BIFF file"),
        ("a.csv", b"a,b\n\x00\x01binary"),
    ],
)
def test_check_file_raises_when_extension_and_magic_bytes_do_not_match(
    tmp_path: Path, name: str, content: bytes
) -> None:
    path = tmp_path / name
    path.write_bytes(content)

    with pytest.raises(UnsupportedFileError):
        check_file(path, IngestionLimits())


def test_openpyxl_uses_defusedxml_for_parsing() -> None:
    from openpyxl.xml import DEFUSEDXML

    assert DEFUSEDXML is True
