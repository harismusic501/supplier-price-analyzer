from datetime import date

from sqlalchemy.orm import Session

from app.db.models import WeeklyPrice
from app.logger import get_logger

logger = get_logger(__name__)


def is_duplicate(
    session: Session,
    supplier_id: int,
    normalized_item_name: str,
    normalized_unit: str | None,
    price: float,
    extracted_date: date,
) -> bool:
    """Return True if an identical record already exists in weekly_prices."""
    existing = (
        session.query(WeeklyPrice)
        .filter_by(
            supplier_id=supplier_id,
            normalized_item_name=normalized_item_name,
            normalized_unit=normalized_unit,
            price=price,
            extracted_date=extracted_date,
        )
        .first()
    )
    if existing is not None:
        logger.warning(
            f"[DuplicateValidator] Duplicate skipped — "
            f"supplier_id={supplier_id} item='{normalized_item_name}' "
            f"unit={normalized_unit} price={price} date={extracted_date}"
        )
        return True
    return False
