from datetime import date
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from app.logger import get_logger

logger = get_logger(__name__)

# Column definitions: (header label, record key)
_COLUMNS: list[tuple[str, str]] = [
    ("Item",             "normalized_item_name"),
    ("Normalized Item",  "normalized_item_name"),
    ("Cheapest Price",   "cheapest_price"),
    ("Supplier",         "supplier_name"),
    ("Contact",          "contact_number"),
    ("Email",            "email"),
    ("Quantity",         "quantity"),
    ("Unit",             "normalized_unit"),
    ("Currency",         "currency"),
    ("Date",             "extracted_date"),
]

# Index of the "Cheapest Price" column (1-based)
_PRICE_COL_IDX = 3


def export_to_excel(records: list[dict], output_path: str) -> None:
    """Write cheapest-supplier records to an Excel workbook.

    Formatting:
    - Bold, light-grey header row
    - Top row frozen
    - Price column formatted as number with 2 decimal places
    - Column widths auto-fitted to content
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Cheapest Suppliers"

    headers = [col[0] for col in _COLUMNS]
    keys = [col[1] for col in _COLUMNS]

    # ----------------------------------------------------------------
    # Header row
    # ----------------------------------------------------------------
    header_font = Font(bold=True)
    header_fill = PatternFill(
        fill_type="solid", fgColor="D9D9D9"
    )
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    # Freeze the header row
    ws.freeze_panes = "A2"

    # ----------------------------------------------------------------
    # Data rows
    # ----------------------------------------------------------------
    price_number_format = "#,##0.00"

    for row_idx, record in enumerate(records, start=2):
        for col_idx, key in enumerate(keys, start=1):
            value = _get_value(record, key)
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            if col_idx == _PRICE_COL_IDX and value is not None:
                cell.number_format = price_number_format

    # ----------------------------------------------------------------
    # Auto-fit column widths
    # ----------------------------------------------------------------
    for col_idx, header in enumerate(headers, start=1):
        col_letter = get_column_letter(col_idx)
        max_len = len(header)
        for row_idx in range(2, ws.max_row + 1):
            cell_val = ws.cell(row=row_idx, column=col_idx).value
            if cell_val is not None:
                max_len = max(max_len, len(str(cell_val)))
        # Add a small padding
        ws.column_dimensions[col_letter].width = max_len + 4

    wb.save(output_path)
    logger.info(
        f"[ExcelExporter] Saved {len(records)} row(s) to '{output_path}'"
    )


def _get_value(record: dict, key: str) -> Any:
    """Safely retrieve a value from a record dict."""
    val = record.get(key)
    if isinstance(val, date):
        return val.isoformat()
    return val
