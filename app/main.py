import os
import sys
from datetime import date, datetime

import click
import requests

from app.config import settings
from app.db.database import check_db_connection, get_db
from app.db.repository import (
    log_extraction_event,
    save_weekly_prices,
    update_supplier_file_status,
)
from app.db.models import Supplier
from app.llm.qwen_normalizer import normalize
from app.logger import get_logger
from app.services.extraction_service import extract_file
from app.services.ingestion_service import (
    register_file,
    resolve_extracted_date,
    resolve_supplier_name,
    scan_input_folder,
)
from app.services.normalization_service import normalize_and_validate
from app.services.reporting_service import generate_report

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _check_ollama() -> bool:
    """Return True if Ollama is reachable."""
    try:
        resp = requests.get(
            f"{settings.OLLAMA_HOST}/api/tags", timeout=5
        )
        return resp.status_code == 200
    except Exception:
        return False


def _ensure_output_dirs() -> None:
    for subdir in ("reports", "json", os.path.join("json", "failed"), "logs"):
        os.makedirs(os.path.join(settings.OUTPUT_BASE_DIR, subdir), exist_ok=True)


# ---------------------------------------------------------------------------
# CLI group
# ---------------------------------------------------------------------------

@click.group()
def cli() -> None:
    """Supplier Price Analyzer — ETL pipeline CLI."""


# ---------------------------------------------------------------------------
# process command
# ---------------------------------------------------------------------------

@cli.command()
@click.option(
    "--input", "input_folder",
    required=True,
    help="Path to the weekly input folder (e.g. ./input/weekly_2026_05_14)",
)
@click.option(
    "--report", "run_report",
    is_flag=True,
    default=False,
    help="Also generate the Excel report after processing.",
)
def process(input_folder: str, run_report: bool) -> None:
    """Extract, normalise, and persist supplier price files."""
    # ------------------------------------------------------------------
    # Startup checks
    # ------------------------------------------------------------------
    if not os.path.isdir(input_folder):
        click.echo(f"[ERROR] Input folder does not exist: {input_folder}", err=True)
        sys.exit(1)

    if not check_db_connection():
        click.echo("[ERROR] Cannot connect to the database. Check DB settings.", err=True)
        sys.exit(1)

    if not _check_ollama():
        click.echo(
            f"[WARN] Ollama not reachable at {settings.OLLAMA_HOST}. "
            "LLM normalization will fail for all files."
        )

    _ensure_output_dirs()

    # ------------------------------------------------------------------
    # Resolve folder metadata
    # ------------------------------------------------------------------
    try:
        folder_date = resolve_extracted_date(input_folder)
    except ValueError as e:
        click.echo(f"[ERROR] {e}", err=True)
        sys.exit(1)

    files = scan_input_folder(input_folder)
    if not files:
        click.echo("No supported files found in the input folder. Exiting.")
        return

    logger.info(
        f"Processing {len(files)} file(s) from '{input_folder}' "
        f"for date {folder_date}"
    )

    # ------------------------------------------------------------------
    # Per-file pipeline
    # ------------------------------------------------------------------
    totals = {"attempted": 0, "inserted": 0, "rejected": 0, "errors": 0}

    with get_db() as session:
        for file_path in files:
            file_name = os.path.basename(file_path)
            supplier_name = resolve_supplier_name(file_name)
            totals["attempted"] += 1

            logger.info(f"--- Processing: {file_name} (supplier: {supplier_name}) ---")

            # 1. Register file
            try:
                supplier_stub = Supplier(supplier_name=supplier_name)
                supplier_file = register_file(
                    session, supplier_stub, file_path, folder_date
                )
                session.commit()
                supplier_id = supplier_file.supplier_id
                supplier_file_id = supplier_file.id
            except Exception as e:
                logger.error(f"Failed to register '{file_name}': {e}")
                totals["errors"] += 1
                continue

            # 2. Extract
            extraction = extract_file(file_path)
            if extraction is None:
                update_supplier_file_status(session, supplier_file_id, "FAILED")
                log_extraction_event(
                    session, file_name, "EXTRACTION", "FAILED",
                    "Extractor returned None."
                )
                session.commit()
                totals["errors"] += 1
                continue

            extraction_method = extraction.get("extraction_method", "unknown")
            extraction_confidence = extraction.get("confidence", 0.0)
            raw_text: str = extraction.get("raw_text", "")

            log_extraction_event(
                session, file_name, "EXTRACTION", "SUCCESS",
                f"method={extraction_method} confidence={extraction_confidence}"
            )

            # 3. LLM normalisation
            source_label = os.path.splitext(file_name)[0]
            raw_records = normalize(
                raw_text,
                supplier_name=supplier_name,
                source_label=source_label,
            )
            if raw_records is None:
                update_supplier_file_status(
                    session, supplier_file_id, "FAILED",
                    extraction_method=extraction_method,
                    extraction_confidence=extraction_confidence,
                )
                log_extraction_event(
                    session, file_name, "LLM", "FAILED",
                    "LLM returned no parseable response."
                )
                session.commit()
                totals["errors"] += 1
                continue

            log_extraction_event(
                session, file_name, "LLM", "SUCCESS",
                f"{len(raw_records)} raw record(s) returned."
            )

            # 4. Validate + normalise
            valid_prices = normalize_and_validate(
                raw_records,
                supplier_id=supplier_id,
                supplier_file_id=supplier_file_id,
                extracted_date=folder_date,
                session=session,
                source_label=source_label,
            )

            rejected = len(raw_records) - len(valid_prices)
            totals["rejected"] += rejected

            # 5. Persist to DB
            try:
                save_weekly_prices(session, valid_prices)
                session.commit()
                totals["inserted"] += len(valid_prices)
            except Exception as e:
                logger.error(f"DB insert failed for '{file_name}': {e}")
                session.rollback()
                update_supplier_file_status(
                    session, supplier_file_id, "FAILED",
                    extraction_method=extraction_method,
                    extraction_confidence=extraction_confidence,
                )
                session.commit()
                totals["errors"] += 1
                continue

            # 6. Update file status
            update_supplier_file_status(
                session, supplier_file_id, "SUCCESS",
                extraction_method=extraction_method,
                extraction_confidence=extraction_confidence,
            )
            log_extraction_event(
                session, file_name, "PIPELINE", "SUCCESS",
                f"Inserted {len(valid_prices)} record(s), rejected {rejected}."
            )
            session.commit()

            logger.info(
                f"  ✓ {file_name}: inserted={len(valid_prices)} rejected={rejected}"
            )

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    summary = (
        f"\n=== Processing Summary ===\n"
        f"  Attempted : {totals['attempted']}\n"
        f"  Inserted  : {totals['inserted']}\n"
        f"  Rejected  : {totals['rejected']}\n"
        f"  Errors    : {totals['errors']}\n"
    )
    click.echo(summary)
    logger.info(summary)

    # ------------------------------------------------------------------
    # Optionally generate report
    # ------------------------------------------------------------------
    if run_report:
        _run_report(folder_date)


# ---------------------------------------------------------------------------
# report command
# ---------------------------------------------------------------------------

@cli.command()
@click.option(
    "--date", "report_date",
    required=True,
    type=click.DateTime(formats=["%Y-%m-%d"]),
    help="Date to report on (YYYY-MM-DD).",
)
def report(report_date: datetime) -> None:
    """Generate the cheapest-supplier Excel report for a given date."""
    extracted_date = report_date.date()
    _run_report(extracted_date)


def _run_report(extracted_date: date) -> None:
    if not check_db_connection():
        click.echo("[ERROR] Cannot connect to the database.", err=True)
        sys.exit(1)

    _ensure_output_dirs()
    reports_dir = os.path.join(settings.OUTPUT_BASE_DIR, "reports")

    with get_db() as session:
        output_path = generate_report(session, extracted_date, reports_dir)

    click.echo(f"Report saved to: {output_path}")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    cli()
