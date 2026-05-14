from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.models import (
    ExtractionLog,
    MasterProductCatalog,
    Supplier,
    SupplierFile,
    WeeklyPrice,
)
from app.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Suppliers
# ---------------------------------------------------------------------------

def get_or_create_supplier(session: Session, supplier_name: str) -> Supplier:
    supplier = (
        session.query(Supplier)
        .filter_by(supplier_name=supplier_name)
        .first()
    )
    if supplier is None:
        supplier = Supplier(supplier_name=supplier_name)
        session.add(supplier)
        session.flush()
        logger.info(f"Created new supplier: {supplier_name}")
    return supplier


# ---------------------------------------------------------------------------
# Supplier Files
# ---------------------------------------------------------------------------

def save_supplier_file(
    session: Session,
    supplier_id: int,
    file_name: str,
    file_type: str,
    file_path: str,
) -> SupplierFile:
    supplier_file = SupplierFile(
        supplier_id=supplier_id,
        file_name=file_name,
        file_type=file_type,
        file_path=file_path,
        processing_status="PENDING",
    )
    session.add(supplier_file)
    session.flush()
    return supplier_file


def update_supplier_file_status(
    session: Session,
    file_id: int,
    status: str,
    extraction_method: str | None = None,
    extraction_confidence: float | None = None,
) -> None:
    supplier_file = session.get(SupplierFile, file_id)
    if supplier_file is None:
        logger.warning(f"SupplierFile id={file_id} not found for status update.")
        return
    supplier_file.processing_status = status
    supplier_file.processed_at = datetime.utcnow()
    if extraction_method is not None:
        supplier_file.extraction_method = extraction_method
    if extraction_confidence is not None:
        supplier_file.extraction_confidence = extraction_confidence
    session.flush()


# ---------------------------------------------------------------------------
# Weekly Prices
# ---------------------------------------------------------------------------

def save_weekly_prices(session: Session, records: list[WeeklyPrice]) -> None:
    if not records:
        return
    try:
        session.add_all(records)
        session.flush()
        logger.info(f"Saved {len(records)} weekly price record(s).")
    except Exception as e:
        logger.error(f"Failed to save weekly prices: {e}")
        raise


# ---------------------------------------------------------------------------
# Extraction Logs
# ---------------------------------------------------------------------------

def log_extraction_event(
    session: Session,
    file_name: str,
    stage: str,
    status: str,
    message: str,
) -> None:
    log_entry = ExtractionLog(
        file_name=file_name,
        stage=stage,
        status=status,
        message=message,
        created_at=datetime.utcnow(),
    )
    session.add(log_entry)
    try:
        session.flush()
    except Exception as e:
        logger.warning(f"Could not persist extraction log: {e}")


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------

def find_cheapest_suppliers(session: Session, extracted_date: date) -> list[dict]:
    sql = text("""
        SELECT
            wp.normalized_item_name,
            wp.normalized_unit,
            MIN(wp.price)       AS cheapest_price,
            s.supplier_name,
            s.contact_number,
            s.email,
            wp.quantity,
            wp.currency,
            wp.extracted_date
        FROM weekly_prices wp
        JOIN suppliers s ON wp.supplier_id = s.id
        WHERE wp.extracted_date = :target_date
          AND wp.price = (
              SELECT MIN(wp2.price)
              FROM weekly_prices wp2
              WHERE wp2.normalized_item_name = wp.normalized_item_name
                AND wp2.extracted_date = :target_date
          )
        GROUP BY
            wp.normalized_item_name,
            wp.normalized_unit,
            s.supplier_name,
            s.contact_number,
            s.email,
            wp.quantity,
            wp.currency,
            wp.extracted_date
        ORDER BY wp.normalized_item_name
    """)
    result = session.execute(sql, {"target_date": extracted_date})
    rows = result.mappings().all()
    return [dict(row) for row in rows]
