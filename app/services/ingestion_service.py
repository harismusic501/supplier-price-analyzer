import os
import re
from datetime import date

from sqlalchemy.orm import Session

from app.db.models import Supplier, SupplierFile
from app.db.repository import get_or_create_supplier, save_supplier_file
from app.extractors.file_detector import detect_file_type
from app.logger import get_logger

logger = get_logger(__name__)

# Matches folder names like weekly_2026_05_14
_FOLDER_DATE_RE = re.compile(r"weekly_(\d{4})_(\d{2})_(\d{2})")

# Supported file types for scanning
_SUPPORTED_TYPES = {"excel", "pdf", "image"}


def scan_input_folder(folder_path: str) -> list[str]:
    """Return absolute paths for all supported files in folder_path."""
    if not os.path.isdir(folder_path):
        logger.error(f"[IngestionService] Input folder not found: {folder_path}")
        return []
    found: list[str] = []
    for entry in sorted(os.scandir(folder_path), key=lambda e: e.name):
        if entry.is_file():
            file_type = detect_file_type(entry.path)
            if file_type in _SUPPORTED_TYPES:
                found.append(entry.path)
            else:
                logger.debug(
                    f"[IngestionService] Skipping unsupported file: {entry.name}"
                )
    logger.info(
        f"[IngestionService] Found {len(found)} supported file(s) in {folder_path}"
    )
    return found


def resolve_supplier_name(file_name: str) -> str:
    """Derive supplier name from the filename stem before 'supplier_'.

    Filename pattern: supplier_<name>.ext  → returns <name>
    If the prefix 'supplier_' is absent, returns the full stem.
    """
    stem = os.path.splitext(os.path.basename(file_name))[0]
    # Strip leading 'supplier_' prefix if present
    if stem.lower().startswith("supplier_"):
        return stem[len("supplier_"):]
    # Fallback: everything before the first underscore
    parts = stem.split("_", 1)
    return parts[1] if len(parts) > 1 else stem


def resolve_extracted_date(folder_name: str) -> date:
    """Parse extracted_date from a folder named weekly_YYYY_MM_DD."""
    base = os.path.basename(folder_name.rstrip("/\\"))
    match = _FOLDER_DATE_RE.search(base)
    if not match:
        raise ValueError(
            f"[IngestionService] Cannot parse date from folder name: '{folder_name}'. "
            "Expected pattern: weekly_YYYY_MM_DD"
        )
    year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
    return date(year, month, day)


def register_file(
    session: Session,
    supplier: Supplier,
    file_path: str,
    folder_date: date,
) -> SupplierFile:
    """Get-or-create the supplier and persist a SupplierFile row."""
    file_name = os.path.basename(file_path)
    _, ext = os.path.splitext(file_name)
    file_type = detect_file_type(file_path)

    supplier_row = get_or_create_supplier(session, supplier.supplier_name)
    sf = save_supplier_file(
        session,
        supplier_id=supplier_row.id,
        file_name=file_name,
        file_type=file_type,
        file_path=file_path,
    )
    logger.info(
        f"[IngestionService] Registered file '{file_name}' "
        f"for supplier '{supplier_row.supplier_name}' (id={sf.id})"
    )
    return sf
