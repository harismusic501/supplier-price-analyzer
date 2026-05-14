import os
from datetime import date

from sqlalchemy.orm import Session

from app.db.repository import find_cheapest_suppliers
from app.exporters.excel_exporter import export_to_excel
from app.logger import get_logger

logger = get_logger(__name__)


def generate_report(
    session: Session,
    extracted_date: date,
    output_dir: str,
) -> str:
    """Generate the cheapest-supplier Excel report for extracted_date.

    Args:
        session:        Active SQLAlchemy session.
        extracted_date: The date to report on.
        output_dir:     Directory where the .xlsx file will be saved.

    Returns:
        Absolute path to the generated Excel file.
    """
    logger.info(
        f"[ReportingService] Generating report for date: {extracted_date}"
    )

    records = find_cheapest_suppliers(session, extracted_date)
    if not records:
        logger.warning(
            f"[ReportingService] No price records found for {extracted_date}. "
            "Report will be empty."
        )

    os.makedirs(output_dir, exist_ok=True)
    date_str = extracted_date.strftime("%Y-%m-%d")
    output_path = os.path.join(output_dir, f"cheapest_{date_str}.xlsx")

    export_to_excel(records, output_path)

    logger.info(
        f"[ReportingService] Report saved to: {output_path} "
        f"({len(records)} row(s))"
    )
    return output_path
