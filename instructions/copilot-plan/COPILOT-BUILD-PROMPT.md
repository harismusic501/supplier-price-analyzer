# COPILOT BUILD PROMPT — Supplier Price Analyzer

> **How to use this file:**
> Copy-paste each numbered prompt block into GitHub Copilot (agent mode) one at a time, in order.
> Wait for each step to complete and verify before proceeding to the next.
> All files must be created under: `/Users/haristhayyibu/POC/supplier-price-analyzer/`

---

## Pre-flight Checklist (do this manually first)

```bash
# Confirm Ollama is running with qwen2.5:7b
ollama list

# Confirm Docker Desktop is running
docker info

# Confirm you're in the right folder
cd /Users/haristhayyibu/POC/supplier-price-analyzer
```

---

## PROMPT 1 — Scaffold Project Structure

```
You are a Python expert and software architect.

Create the full project folder structure and all empty placeholder files for the Supplier Price Analyzer project under:
  /Users/haristhayyibu/POC/supplier-price-analyzer/

Required structure:
supplier-price-analyzer/
├── docker-compose.yml         (empty for now)
├── Dockerfile                 (empty for now)
├── requirements.txt           (empty for now)
├── .env.example               (with all required env variable keys, no values)
├── .gitignore                 (include .env, __pycache__, .venv, *.pyc, output/)
├── README.md                  (project title and one-line description only)
├── input/
│   └── weekly_2026_05_14/     (empty folder — add .gitkeep)
├── output/
│   ├── reports/               (.gitkeep)
│   ├── json/
│   │   └── failed/            (.gitkeep)
│   └── logs/                  (.gitkeep)
├── app/
│   ├── main.py                (empty for now)
│   ├── config.py              (empty for now)
│   ├── logger.py              (empty for now)
│   ├── extractors/            (__init__.py + file_detector.py + pdf_extractor.py + image_extractor.py + excel_extractor.py)
│   ├── llm/                   (__init__.py + ollama_client.py + prompts.py + qwen_normalizer.py)
│   ├── validators/            (__init__.py + json_validator.py + unit_validator.py + duplicate_validator.py)
│   ├── normalization/         (__init__.py + product_normalizer.py + unit_converter.py)
│   ├── analytics/             (__init__.py + cheapest_supplier.py)
│   ├── exporters/             (__init__.py + excel_exporter.py)
│   ├── db/                    (__init__.py + database.py + models.py + repository.py)
│   └── services/              (__init__.py + ingestion_service.py + extraction_service.py + normalization_service.py + reporting_service.py)
└── sql/
    └── init.sql               (empty for now)

Create every file listed. Use pass or empty content for Python files.
```

---

## PROMPT 2 — Configuration & Logging

```
You are a Python expert.

Context: We are building a Supplier Price Analyzer ETL pipeline.
Reference: instructions/copilot-plan/08-local-development-setup.md
Reference: instructions/copilot-plan/technical-requirements.md

Implement the following files in /Users/haristhayyibu/POC/supplier-price-analyzer/app/:

1. config.py
   - Load all settings from environment variables using python-dotenv
   - Expose a single Settings dataclass or Pydantic BaseSettings object with:
     DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD,
     OLLAMA_HOST, OLLAMA_MODEL, OLLAMA_TIMEOUT,
     INPUT_BASE_DIR, OUTPUT_BASE_DIR, LOG_LEVEL
   - Provide sensible defaults where appropriate
   - Create a singleton `settings` instance

2. logger.py
   - Set up Python logging using settings.LOG_LEVEL
   - Log to both console and output/logs/pipeline.log
   - Format: "%(asctime)s [%(levelname)s] %(name)s — %(message)s"
   - Expose a get_logger(name) function

3. .env.example
   - Fill in all keys with placeholder/example values

4. requirements.txt
   - Include all required packages with pinned versions:
     pandas, openpyxl, pdfplumber, pdf2image, paddleocr, paddlepaddle,
     SQLAlchemy, psycopg2-binary, pydantic, requests, python-dotenv, click
```

---

## PROMPT 3 — Database Models & Setup

```
You are a Python expert and database architect.

Context: Supplier Price Analyzer — PostgreSQL persistence layer.
Reference: instructions/copilot-plan/database-design.md

Implement the following files:

1. app/db/database.py
   - SQLAlchemy engine and session factory
   - Use settings from app/config.py
   - Expose: engine, SessionLocal, get_db() context manager
   - Include startup check: verify DB connection on import, log error if unreachable

2. app/db/models.py
   - SQLAlchemy ORM models for ALL tables:
     Supplier, SupplierFile, MasterProductCatalog, ProductAlias, WeeklyPrice, ExtractionLog
   - Use exact column names and types from database-design.md
   - Include all foreign keys, indexes, unique constraints, and check constraints
   - Use snake_case throughout

3. app/db/repository.py
   - CRUD functions for each model
   - Key functions needed:
     get_or_create_supplier(session, supplier_name) -> Supplier
     save_supplier_file(session, ...) -> SupplierFile
     update_supplier_file_status(session, file_id, status)
     save_weekly_prices(session, records: list) -> None  (with transaction + rollback)
     log_extraction_event(session, file_name, stage, status, message)
     find_cheapest_suppliers(session, extracted_date) -> list[dict]

4. sql/init.sql
   - Full DDL for all 6 tables with all constraints and indexes
   - Matches models.py exactly
   - Include CREATE TABLE IF NOT EXISTS pattern
```

---

## PROMPT 4 — File Extractors

```
You are a Python expert specializing in document processing and OCR.

Context: Supplier Price Analyzer — extraction layer.
Reference: instructions/copilot-plan/03-data-extraction-rules.md
Reference: instructions/copilot-plan/02-architecture-principles.md

Implement the following files in app/extractors/:

1. file_detector.py
   - detect_file_type(file_path: str) -> str  (returns: "excel" | "pdf" | "image" | "unsupported")
   - Case-insensitive extension matching
   - Supported: .xlsx, .xls → excel; .pdf → pdf; .png, .jpg, .jpeg → image

2. excel_extractor.py
   - ExcelExtractor class with extract(file_path: str) -> dict method
   - Use pandas + openpyxl
   - Return: {"file_name", "extraction_method": "pandas", "raw_text": str, "confidence": 1.0}
   - Detect header row automatically
   - Convert DataFrame to CSV-like string for raw_text

3. pdf_extractor.py
   - PdfExtractor class with extract(file_path: str) -> dict method
   - Try pdfplumber first
   - If extracted text < 50 chars, fall back to PaddleOCR via ImageExtractor
   - Log which method was used
   - Return standard extraction dict

4. image_extractor.py
   - ImageExtractor class with extract(file_path: str) -> dict method
   - Use PaddleOCR with lang='ch' (supports EN + ZH + MS)
   - Reconstruct lines from bounding boxes
   - Compute average confidence
   - Return standard extraction dict

All extractors must:
- Catch all exceptions and raise a descriptive custom ExtractorError
- Never normalize data — return raw text only
- Use get_logger from app/logger.py
```

---

## PROMPT 5 — LLM Integration

```
You are a Python expert specializing in LLM integration and prompt engineering.

Context: Supplier Price Analyzer — LLM normalization layer.
Reference: instructions/copilot-plan/04-llm-prompt-engineering.md

Implement the following files in app/llm/:

1. ollama_client.py
   - call_ollama(prompt: str) -> str
   - POST to OLLAMA_HOST/api/generate with model and stream=False
   - Set timeout from settings.OLLAMA_TIMEOUT
   - call_ollama_with_retry(prompt: str) -> str | None
     - Retry up to 2 times on timeout/connection error with 5s delay
     - Return None after all retries fail, log error

2. prompts.py
   - SYSTEM_PROMPT constant (as defined in 04-llm-prompt-engineering.md)
   - FEW_SHOT_EXAMPLE constant
   - build_prompt(raw_text: str, supplier_name: str = "") -> str
     - Combines system prompt + few-shot example + raw text

3. qwen_normalizer.py
   - normalize(raw_text: str, supplier_name: str = "") -> list[dict] | None
   - Builds prompt, calls LLM, strips markdown fences
   - Parses JSON response
   - On parse failure: save raw response to output/json/failed/<filename>_<timestamp>.txt
   - Returns list of raw dicts (not yet validated) or None on total failure
```

---

## PROMPT 6 — Validators & Normalization

```
You are a Python expert specializing in data validation.

Context: Supplier Price Analyzer — validation and normalization layer.
Reference: instructions/copilot-plan/05-validation-rules.md

Implement the following files:

1. app/validators/json_validator.py
   - validate_json_structure(raw_response: str) -> list | None
   - Strip markdown fences, parse JSON, verify it's a list

2. app/validators/unit_validator.py
   - ALLOWED_NORMALIZED_UNITS set
   - Unit mapping dict for common raw values including Chinese units (公斤)
   - validate_normalized_unit(unit: str | None) -> str | None
   - validate_currency(currency: str) -> str  (with MYR fallback)

3. app/validators/duplicate_validator.py
   - is_duplicate(session, supplier_id, normalized_item_name, normalized_unit, price, extracted_date) -> bool

4. app/normalization/unit_converter.py
   - convert_unit(raw_unit: str | None) -> str | None
   - Full mapping including Malay and Chinese unit variants

5. app/normalization/product_normalizer.py
   - ProductNormalizer class
   - resolve_product(session, normalized_item_name: str) -> MasterProductCatalog | None
     - Looks up master_product_catalog and product_aliases
     - Returns match or None

Also implement the Pydantic PriceRecord model in app/validators/json_validator.py
(or a new file app/validators/price_record.py) exactly as specified in 05-validation-rules.md
```

---

## PROMPT 7 — Services Layer

```
You are a Python expert specializing in clean service-oriented architecture.

Context: Supplier Price Analyzer — orchestration services.
Reference: instructions/copilot-plan/07-processing-flow.md

Implement the following service files in app/services/:

1. ingestion_service.py
   - scan_input_folder(folder_path: str) -> list[str]  (returns list of file paths)
   - resolve_supplier_name(file_name: str) -> str  (from filename before first underscore)
   - resolve_extracted_date(folder_name: str) -> date  (from weekly_YYYY_MM_DD pattern)
   - register_file(session, supplier, file_path, folder_date) -> SupplierFile

2. extraction_service.py
   - extract_file(file_path: str) -> dict | None
   - Routes to correct extractor using file_detector
   - Catches ExtractorError, logs, returns None on failure

3. normalization_service.py
   - normalize_and_validate(raw_records: list[dict], supplier_id: int, supplier_file_id: int, extracted_date: date, session) -> list[WeeklyPrice]
   - For each record:
     a. Validate with PriceRecord Pydantic model
     b. Normalize unit
     c. Look up product_id from catalog
     d. Check for duplicates
     e. Build WeeklyPrice ORM object
   - Returns list of valid WeeklyPrice objects ready for DB insert

4. reporting_service.py
   - generate_report(session, extracted_date: date, output_dir: str) -> str  (returns output file path)
   - Calls repository.find_cheapest_suppliers()
   - Passes to excel_exporter
```

---

## PROMPT 8 — Analytics & Excel Export

```
You are a Python expert.

Context: Supplier Price Analyzer — analytics and reporting.
Reference: instructions/copilot-plan/07-processing-flow.md (Step 6)
Reference: instructions/copilot-plan/technical-requirements.md (Excel Report Columns)

Implement:

1. app/analytics/cheapest_supplier.py
   - get_cheapest_suppliers(session, extracted_date: date) -> list[dict]
   - Execute the SQL query from database-design.md (cheapest supplier per item)
   - Return list of dicts with columns: normalized_item_name, normalized_unit, cheapest_price,
     supplier_name, contact_number, email, quantity, currency, extracted_date

2. app/exporters/excel_exporter.py
   - export_to_excel(records: list[dict], output_path: str) -> None
   - Use openpyxl
   - Worksheet name: "Cheapest Suppliers"
   - Columns (in order): Item, Normalized Item, Cheapest Price, Supplier,
     Contact, Email, Quantity, Unit, Currency, Date
   - Bold header row
   - Freeze top row
   - Auto-fit column widths (approximate: max content length)
   - Format price column as number with 2 decimal places
```

---

## PROMPT 9 — Main Entrypoint & Docker Setup

```
You are a Python expert and DevOps engineer.

Context: Supplier Price Analyzer — CLI entrypoint and containerization.
Reference: instructions/copilot-plan/08-local-development-setup.md

Implement:

1. app/main.py
   - Use Click for CLI
   - Two commands:
     a. process --input <folder_path>
        - Startup checks: DB connectivity, Ollama connectivity, folder exists
        - Create output subdirs if missing
        - For each file in input folder:
          1. Register file (ingestion_service)
          2. Extract (extraction_service)
          3. Call LLM (qwen_normalizer)
          4. Validate + normalize (normalization_service)
          5. Save to DB (repository.save_weekly_prices)
          6. Update file status
        - Log per-file summary (attempted/inserted/rejected/errors)
     b. report --date <YYYY-MM-DD>
        - Generate Excel report for the given date
        - Save to output/reports/cheapest_<date>.xlsx
        - Print output file path to console
   - Optional: --report flag on process command to run both

2. Dockerfile
   - FROM python:3.12-slim
   - Install system deps: libgl1, libglib2.0, poppler-utils, libsm6, libxrender1, libxext6
   - Copy requirements.txt, pip install
   - Copy app/ and sql/
   - No CMD — run via docker compose exec or entrypoint

3. docker-compose.yml
   - Three services: app, postgres, ollama
   - Mount ./input and ./output as volumes
   - Use .env file
   - pg_data and ollama_data named volumes
   - supplier-net network
   - NOTE: Add comment that OLLAMA_HOST can be set to http://host.docker.internal:11434
     if using Ollama already running on the Mac host (skip the ollama service in that case)

4. sql/init.sql
   - Complete DDL (CREATE TABLE IF NOT EXISTS) for all 6 tables
   - All indexes and constraints
   - INSERT seed data for master_product_catalog with at least 10 common fruits/vegetables
   - INSERT seed aliases for Chinese and Malay names for those products
```

---

## PROMPT 10 — End-to-End Test Run

```
You are a Python expert and QA engineer.

Context: Supplier Price Analyzer — validation and test run.

The project is now built. Help me:

1. Verify the project builds correctly:
   docker compose build

2. Start all services:
   docker compose up -d

3. Copy the sample files from instructions/sample-doc/ into input/weekly_2026_05_14/

4. Run the process command:
   docker compose exec app python app/main.py process --input ./input/weekly_2026_05_14

5. Check output:
   - output/logs/pipeline.log for any errors
   - output/json/ for LLM responses

6. Generate the report:
   docker compose exec app python app/main.py report --date 2026-05-14

7. Verify output/reports/cheapest_2026-05-14.xlsx exists and has data

If any errors occur during the run, diagnose and fix them.
Show me the final Excel report contents as a table.
```

---

## Quick Reference — Key Decisions

| Decision | Value |
|----------|-------|
| Python version (Docker) | 3.12 |
| LLM | Ollama qwen2.5:7b |
| OCR | PaddleOCR lang='ch' |
| PDF parse | pdfplumber → PaddleOCR fallback |
| Validation | Pydantic v2 |
| ORM | SQLAlchemy 2.x |
| DB | PostgreSQL 16 |
| CLI | Click |
| Config | python-dotenv + Pydantic settings |
| Ollama host (Docker) | `http://ollama:11434` |
| Ollama host (Mac native) | `http://localhost:11434` or `http://host.docker.internal:11434` |

---

## If Ollama Is Already Running on Your Mac (Recommended)

Since you already have Ollama 0.17.7 with qwen2.5:7b installed on your Mac, the simplest setup is:

1. In `.env`, set: `OLLAMA_HOST=http://host.docker.internal:11434`
2. In `docker-compose.yml`, comment out or remove the `ollama` service
3. Ensure Ollama is running: `ollama serve` (or it auto-starts)

This avoids running a second Ollama inside Docker.
