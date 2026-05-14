# 06 — Error Handling Strategy

## Philosophy

> The pipeline must NEVER crash completely due to a single bad file or record. Errors are isolated, logged, and the pipeline continues processing remaining files.

Every layer catches its own exceptions and logs them. No exception should bubble unhandled to `main.py` except truly unrecoverable system errors (e.g., database connection failure on startup).

---

## Error Categories

| Category | Examples | Action |
|----------|----------|--------|
| File I/O Error | File not found, permission denied | Log, skip file, continue |
| Unsupported Format | `.docx`, `.bmp` | Log warning, skip file |
| OCR Failure | PaddleOCR crash, corrupt image | Log error, skip file |
| PDF Parse Failure | pdfplumber exception | Log, retry with PaddleOCR |
| LLM Timeout | Ollama unresponsive | Retry ×2, then log + skip |
| LLM Bad JSON | Non-JSON or malformed response | Save raw to `failed/`, skip |
| Validation Failure | Price ≤ 0, empty name | Log per-record, skip record |
| Duplicate Record | Already in DB for same date | Log warning, skip record |
| DB Error | Transaction failure | Rollback, log, continue |

---

## Retry Logic

### LLM Retries
```python
MAX_LLM_RETRIES = 2
RETRY_DELAY_SECONDS = 5

def call_ollama_with_retry(prompt: str) -> str | None:
    for attempt in range(1, MAX_LLM_RETRIES + 2):
        try:
            return call_ollama(prompt)
        except (requests.Timeout, requests.ConnectionError) as e:
            logger.warning(f"LLM attempt {attempt} failed: {e}")
            if attempt <= MAX_LLM_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS)
    logger.error("LLM failed after all retries — skipping file")
    return None
```

### PDF OCR Fallback
```python
def extract_pdf(file_path: str) -> ExtractionResult:
    try:
        result = pdfplumber_extract(file_path)
        if len(result.raw_text.strip()) < 50:
            raise ValueError("pdfplumber returned insufficient text — likely scanned")
        return result
    except Exception as e:
        logger.warning(f"pdfplumber failed ({e}), falling back to PaddleOCR")
        return paddleocr_extract(file_path)
```

---

## Database Transaction Handling

Each file's records are inserted in a **single transaction**. On any DB error:
1. Rollback the entire transaction for that file
2. Log the error with file name and exception details
3. Continue to the next file

```python
def save_records(session, records: list[WeeklyPrice]):
    try:
        session.add_all(records)
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"DB transaction failed: {e}")
        raise
```

---

## Failed JSON Storage

When LLM returns invalid JSON, the raw response is saved for debugging:

```
output/json/failed/
  └── <filename>_<timestamp>_raw_llm_response.txt
```

---

## Extraction Logs Schema (Database)

Every error is also persisted to the `extraction_logs` table:

```python
ExtractionLog(
    file_name=file_name,
    stage="OCR" | "LLM" | "VALIDATION" | "DB",
    status="FAILED" | "WARNING",
    message=str(exception_or_details),
    created_at=datetime.utcnow()
)
```

---

## Pipeline-Level Error Boundary

`main.py` wraps the entire per-file processing in a try/except:

```python
for file_path in input_files:
    try:
        process_file(file_path)
    except Exception as e:
        logger.error(f"Unhandled error for {file_path}: {e}", exc_info=True)
        # Log to extraction_logs, then continue
```

Only `SystemExit` or `KeyboardInterrupt` stops the pipeline.

---

## Startup Validation

Before processing any files, `main.py` performs:

1. **Database connectivity check** — if DB is unreachable, exit with clear error message
2. **Ollama connectivity check** — if Ollama is unreachable, log warning (continue; some files don't need LLM)
3. **Input folder existence check** — if input path doesn't exist, exit with error
4. **Output folder creation** — create `output/reports/`, `output/json/`, `output/logs/` if missing

---

## Logging Configuration

```python
import logging

logging.basicConfig(
    level=logging.INFO,   # from env: LOG_LEVEL
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(),                          # console
        logging.FileHandler("output/logs/pipeline.log")  # file
    ]
)
```

Log levels used:
| Level | When |
|-------|------|
| DEBUG | Detailed per-record tracing |
| INFO | File start/end, record counts |
| WARNING | Duplicates, low confidence, unit fallback |
| ERROR | Parse failures, DB errors, LLM failures |
| CRITICAL | Startup failures (DB unreachable) |
