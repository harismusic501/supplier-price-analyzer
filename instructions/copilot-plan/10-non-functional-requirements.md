# 10 — Non-Functional Requirements

## Performance

| Metric | Target |
|--------|--------|
| Single file processing time | < 60 seconds per file (OCR-heavy files may take longer) |
| LLM response time | < 30 seconds per call with qwen2.5:7b |
| Database insert throughput | 1000 records/minute minimum |
| Report generation | < 10 seconds for up to 500 items |

---

## Reliability

- The pipeline MUST NOT crash on a single bad file
- All files in the input batch must be attempted
- Partial success is acceptable — log failures, continue
- Database writes use transactions — no partial inserts per file

---

## Data Accuracy

- LLM normalization confidence must be stored with every record
- Records with `confidence < 0.5` should be logged as warnings
- Unit normalization must cover all standard variants (see validation rules)
- Duplicate detection prevents data inflation

---

## Auditability

- Every file processed has a record in `supplier_files`
- Every error has a record in `extraction_logs`
- Raw LLM responses are saved in `output/json/`
- Failed LLM responses are saved in `output/json/failed/`
- Pipeline log is persisted in `output/logs/pipeline.log`

---

## Security

- Database credentials stored in `.env` only — never hardcoded
- `.env` must be in `.gitignore`
- No external API calls — fully local
- No user authentication needed (backend-only batch system)
- Input folder is local mounted volume — no web-facing upload surface

---

## Maintainability

- Each module has a single responsibility (see architecture principles)
- No logic in `main.py` beyond orchestration
- Configuration centralized in `config.py` loaded from `.env`
- All constants (units, currencies, confidence thresholds) in named Python variables
- No magic numbers or hardcoded strings scattered through code

---

## Portability

- Runs on any machine with Docker and Docker Desktop
- No GPU required — PaddleOCR and Ollama run on CPU
- All dependencies pinned in `requirements.txt`
- Docker images use versioned tags — no `latest` for critical services (except Ollama)

---

## Scalability (future)

- PostgreSQL handles millions of weekly price records efficiently with proper indexes
- Adding new suppliers requires no code changes — derive from filename, insert to `suppliers`
- Adding new file formats requires only a new extractor class and registration in `file_detector.py`
- Adding new languages requires only updating PaddleOCR `lang` param and the LLM system prompt

---

## Observability

- Structured log format: `%(asctime)s [%(levelname)s] %(name)s — %(message)s`
- Log level configurable via `LOG_LEVEL` env var
- Per-file processing summary logged at INFO level:
  - Files attempted
  - Records extracted
  - Records inserted
  - Records rejected
  - Errors count

---

## Local Resource Constraints

| Resource | Assumed Minimum |
|----------|----------------|
| RAM | 8 GB (16 GB recommended for PaddleOCR + Ollama concurrent) |
| CPU | 4 cores |
| Disk | 20 GB free (Ollama model + PostgreSQL data + Docker layers) |
| OS | macOS (Apple Silicon or Intel), Linux |
