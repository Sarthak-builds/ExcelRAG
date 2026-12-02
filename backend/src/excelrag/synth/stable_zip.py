import re
import zipfile
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

# An .xlsx is a zip. Two things change on every run: the time stamp of each zip entry, and the
# "modified" time that openpyxl writes in docProps/core.xml (it ignores the value we set).
# We fix both and write the entries in a fixed order. Otherwise the same seed gives different bytes.
_FIXED_TIME = (2025, 1, 1, 0, 0, 0)
_FIXED_CREATED = datetime(2025, 1, 1)
_FIXED_MODIFIED = b"2025-01-01T00:00:00Z"
_CORE_PROPERTIES = "docProps/core.xml"
_MODIFIED = re.compile(rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)")


def make_zip_stable(path: Path) -> None:
    with zipfile.ZipFile(path) as source:
        entries = sorted((info.filename, source.read(info.filename)) for info in source.infolist())
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as target:
        for name, data in entries:
            if name == _CORE_PROPERTIES:
                data = _MODIFIED.sub(rb"\g<1>" + _FIXED_MODIFIED + rb"\g<2>", data)
            info = zipfile.ZipInfo(name, date_time=_FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(info, data)


def save_stable(workbook: Workbook, path: Path) -> None:
    """Save a workbook so that the same content always gives the same bytes."""
    workbook.properties.created = _FIXED_CREATED
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    make_zip_stable(path)
