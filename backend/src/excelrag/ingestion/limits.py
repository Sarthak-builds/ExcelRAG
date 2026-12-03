import re
import zipfile
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from excelrag.core.errors import (
    FileTooLargeError,
    TooManySheetsError,
    UnsupportedFileError,
    ZipBombError,
)

_ZIP_MAGIC = b"PK\x03\x04"
_BIFF_MAGIC = b"\xd0\xcf\x11\xe0"  # the older .xls container
_SHEET_ENTRY = re.compile(r"^xl/worksheets/sheet\d+\.xml$")
_ZIP_FORMATS = {".xlsx", ".xlsm"}
_MIN_BYTES_FOR_RATIO = 1_000_000  # a tiny file can have an odd ratio: we only judge big ones
_SNIFF_BYTES = 4096


class IngestionLimits(BaseModel):
    """The one place for upload limits (architecture.md §4.1)."""

    model_config = ConfigDict(frozen=True)

    max_file_bytes: int = 50 * 1024 * 1024
    max_sheets: int = 200
    max_cells_per_sheet: int = 1_000_000
    max_uncompressed_bytes: int = 500 * 1024 * 1024
    max_ratio: int = 100  # unpacked size divided by size on disk


def _check_magic(path: Path) -> None:
    suffix = path.suffix.lower()
    with path.open("rb") as handle:
        head = handle.read(_SNIFF_BYTES)
    if suffix in _ZIP_FORMATS:
        ok = head.startswith(_ZIP_MAGIC)
    elif suffix == ".xls":
        ok = head.startswith(_BIFF_MAGIC)
    elif suffix == ".csv":
        ok = b"\x00" not in head
    else:
        raise UnsupportedFileError(f"file type not allowed: {suffix or 'no extension'}")
    if not ok:
        raise UnsupportedFileError(f"the content of {path.name} does not match its extension")


def _check_zip_directory(path: Path, limits: IngestionLimits) -> None:
    """Read only the zip directory: sizes are listed there, so nothing is unpacked."""
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
    except zipfile.BadZipFile:
        raise UnsupportedFileError(f"{path.name} is not a valid zip file") from None
    unpacked = sum(e.file_size for e in entries)
    packed = sum(e.compress_size for e in entries)
    if unpacked > limits.max_uncompressed_bytes:
        raise ZipBombError(f"{path.name} would unpack to {unpacked} bytes")
    if unpacked > _MIN_BYTES_FOR_RATIO and unpacked / max(packed, 1) > limits.max_ratio:
        raise ZipBombError(f"{path.name} unpacks {unpacked // max(packed, 1)} times its size")
    if sum(bool(_SHEET_ENTRY.match(e.filename)) for e in entries) > limits.max_sheets:
        raise TooManySheetsError(f"{path.name} has more than {limits.max_sheets} sheets")


def check_file(path: Path, limits: IngestionLimits) -> None:
    """Stop an unsafe file before it is parsed. Raises a `FileRejectedError`."""
    if path.stat().st_size > limits.max_file_bytes:
        raise FileTooLargeError(f"{path.name} is larger than {limits.max_file_bytes} bytes")
    _check_magic(path)
    if path.suffix.lower() in _ZIP_FORMATS:
        _check_zip_directory(path, limits)
