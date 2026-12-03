from datetime import date, datetime

# What openpyxl gives for one cell. Money and quantities arrive as int or float and are turned
# into Decimal by `normalize/numbers_inr.py` only when the column is known to hold amounts.
CellValue = str | int | float | bool | date | datetime | None
