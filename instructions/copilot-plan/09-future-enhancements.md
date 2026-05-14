# 09 — Future Enhancements

> These items are OUT OF SCOPE for the initial build. They are documented here so the architecture is designed to accommodate them without rewrites.

---

## Phase 2 Enhancements

### 1. Web Dashboard
- A simple read-only Flask or FastAPI web UI to browse extracted prices and cheapest suppliers by date
- Requires no changes to the ETL backend
- Add a `web/` service to docker-compose.yml

### 2. Email / Notification Alerts
- Send a summary email when weekly processing completes
- Include cheapest supplier Excel as attachment
- Use Python `smtplib` or an SMTP Docker service

### 3. Scheduled Automatic Ingestion
- Watch the `input/` folder with `watchdog` library or a cron job
- Automatically trigger `process` when new files appear
- Requires a long-running watcher process

### 4. Supplier Portal / File Upload API
- A minimal FastAPI endpoint for suppliers to upload their price lists directly
- Files are routed into the input folder and processed automatically

---

## Phase 3 Enhancements

### 5. Confidence Threshold Configuration
- Configurable minimum confidence score below which records are flagged for manual review
- Add a `review_queue` table for low-confidence records

### 6. Product Catalog Management UI
- Admin interface to review and edit `master_product_catalog` and `product_aliases`
- Allows human correction of LLM normalization errors

### 7. Historical Trend Analysis
- New analytics module computing price trends over weeks/months
- Output: Excel or chart showing price trajectory per product per supplier

### 8. Multi-Currency Normalization
- Integrate an exchange rate API (or static config) to convert all prices to a single base currency (MYR)
- Enables cross-currency comparison

### 9. Better OCR Models
- Replace PaddleOCR with a more accurate model for low-resolution mobile photos
- Candidate: Surya, Tesseract 5, or a fine-tuned vision model via Ollama

### 10. LLM Model Upgrade
- Swap `qwen2.5:7b` for a larger model (e.g., `qwen2.5:14b`) when better hardware is available
- The `OLLAMA_MODEL` env var makes this a zero-code change

---

## Design Decisions that Enable These Enhancements

| Decision | Why it helps |
|----------|-------------|
| Service layer separation | Each service is independently replaceable |
| `OLLAMA_MODEL` env var | Swap models without code changes |
| `master_product_catalog` table | Central catalog enables better normalization over time |
| `extraction_logs` table | Foundation for audit UI and review queue |
| `supplier_files` table | Traceability supports re-processing and deduplication |
| Docker Compose | Easy to add new services (web, scheduler) |
