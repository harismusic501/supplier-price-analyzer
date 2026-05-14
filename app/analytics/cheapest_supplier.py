from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.logger import get_logger

logger = get_logger(__name__)

# Cheapest supplier per item for a given date.
# Uses a correlated subquery to find the single cheapest price per item,
# then returns the matching supplier details.
_CHEAPEST_SQL = text("""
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


def get_cheapest_suppliers(session: Session, extracted_date: date) -> list[dict]:
    """Return the cheapest supplier per item for the given extracted_date."""
    result = session.execute(_CHEAPEST_SQL, {"target_date": extracted_date})
    rows = result.mappings().all()
    records = [dict(row) for row in rows]
    logger.info(
        f"[CheapestSupplier] Found {len(records)} item(s) for date {extracted_date}"
    )
    return records
