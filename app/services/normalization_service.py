from datetime import date

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.db.models import WeeklyPrice
from app.db.repository import log_extraction_event
from app.logger import get_logger
from app.normalization.product_normalizer import ProductNormalizer
from app.normalization.unit_converter import convert_unit
from app.validators.duplicate_validator import is_duplicate
from app.validators.price_record import PriceRecord
from app.validators.unit_validator import validate_currency, validate_normalized_unit

logger = get_logger(__name__)

_product_normalizer = ProductNormalizer()


def normalize_and_validate(
    raw_records: list[dict],
    supplier_id: int,
    supplier_file_id: int,
    extracted_date: date,
    session: Session,
    source_label: str = "unknown",
) -> list[WeeklyPrice]:
    """Validate, normalize, and convert raw LLM dicts into WeeklyPrice ORM objects.

    Each record passes through:
      1. Pydantic field validation (PriceRecord)
      2. Unit normalization (unit_converter)
      3. Currency validation
      4. Product catalog lookup
      5. Duplicate detection

    Returns a list of WeeklyPrice objects ready for bulk insert.
    """
    valid_records: list[WeeklyPrice] = []
    skipped = 0

    for i, raw in enumerate(raw_records):
        record_label = f"{source_label}[{i}]"

        # ----------------------------------------------------------------
        # 1. Pydantic field validation
        # ----------------------------------------------------------------
        try:
            record = PriceRecord.model_validate(raw)
        except ValidationError as e:
            logger.warning(
                f"[NormalizationService] Pydantic validation failed for "
                f"{record_label}: {e}"
            )
            log_extraction_event(
                session,
                file_name=source_label,
                stage="VALIDATION",
                status="FAILED",
                message=f"Record {i}: Pydantic error — {e}",
            )
            skipped += 1
            continue

        # ----------------------------------------------------------------
        # 2. Unit normalization
        # ----------------------------------------------------------------
        normalized_unit = validate_normalized_unit(
            convert_unit(record.normalized_unit or record.unit)
        )

        # ----------------------------------------------------------------
        # 3. Currency validation
        # ----------------------------------------------------------------
        currency = validate_currency(record.currency or "MYR")

        # ----------------------------------------------------------------
        # 4. Product catalog lookup (best-effort)
        # ----------------------------------------------------------------
        product = _product_normalizer.resolve_product(
            session, record.normalized_item_name
        )
        product_id = product.id if product else None

        # ----------------------------------------------------------------
        # 5. Duplicate detection
        # ----------------------------------------------------------------
        if is_duplicate(
            session,
            supplier_id=supplier_id,
            normalized_item_name=record.normalized_item_name,
            normalized_unit=normalized_unit,
            price=record.price,
            extracted_date=extracted_date,
        ):
            log_extraction_event(
                session,
                file_name=source_label,
                stage="VALIDATION",
                status="DUPLICATE",
                message=(
                    f"Record {i}: duplicate — "
                    f"'{record.normalized_item_name}' price={record.price}"
                ),
            )
            skipped += 1
            continue

        # ----------------------------------------------------------------
        # 6. Build ORM object
        # ----------------------------------------------------------------
        wp = WeeklyPrice(
            supplier_id=supplier_id,
            supplier_file_id=supplier_file_id,
            raw_item_name=record.raw_item_name,
            normalized_item_name=record.normalized_item_name,
            product_id=product_id,
            quantity=record.quantity,
            unit=record.unit,
            normalized_unit=normalized_unit,
            price=record.price,
            currency=currency,
            extraction_confidence=record.confidence,
            extracted_date=extracted_date,
        )
        valid_records.append(wp)

    logger.info(
        f"[NormalizationService] {source_label}: "
        f"{len(valid_records)} accepted, {skipped} skipped."
    )
    return valid_records
