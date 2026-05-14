# Technical Requirements (Summary)

> Condensed reference derived from `instructions/2-TECHNICAL-REQUIREMENTS.md`

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.12 |
| LLM | Ollama + qwen2.5:7b |
| OCR | PaddleOCR (local, CPU) |
| PDF Parsing | pdfplumber |
| Excel Parsing | pandas + openpyxl |
| ORM | SQLAlchemy 2.x |
| Validation | Pydantic v2 |
| Database | PostgreSQL 16+ |
| Containerization | Docker + Docker Compose |
| Logging | Python `logging` module |
| CLI | Click |
| Report Export | pandas + openpyxl |

---

## Supported Input Formats

| Format | Extractor |
|--------|-----------|
| `.xlsx`, `.xls` | pandas / openpyxl |
| `.pdf` (digital) | pdfplumber |
| `.pdf` (scanned) | PaddleOCR (via pdf2image) |
| `.png`, `.jpg`, `.jpeg` | PaddleOCR |

---

## Configuration

All config via environment variables loaded from `.env`:

| Variable | Purpose |
|----------|---------|
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | PostgreSQL connection |
| `OLLAMA_HOST`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT` | LLM settings |
| `INPUT_BASE_DIR` | Root folder for weekly input subfolders |
| `OUTPUT_BASE_DIR` | Root folder for reports / json / logs |
| `LOG_LEVEL` | Python logging level |

---

## CLI Commands

```bash
# Process a weekly batch
python app/main.py process --input ./input/weekly_2026_05_14

# Generate cheapest supplier report
python app/main.py report --date 2026-05-14
```

---

## LLM JSON Output Schema

```json
[
  {
    "raw_item_name": "string",
    "normalized_item_name": "string",
    "quantity": 1.0,
    "unit": "string | null",
    "normalized_unit": "KG | PCS | BOX | BUNCH | BAG | TRAY | PACK | null",
    "price": 0.0,
    "currency": "MYR",
    "confidence": 0.95
  }
]
```

---

## Excel Report Columns

| Column | Source |
|--------|--------|
| Item | `raw_item_name` |
| Normalized Item | `normalized_item_name` |
| Cheapest Price | `MIN(price)` |
| Supplier | `suppliers.supplier_name` |
| Contact | `suppliers.contact_number` |
| Email | `suppliers.email` |
| Quantity | `weekly_prices.quantity` |
| Unit | `weekly_prices.normalized_unit` |
| Currency | `weekly_prices.currency` |
| Date | `weekly_prices.extracted_date` |

---

## Hard Constraints

- NO vector database
- NO RAG
- NO LangChain
- NO cloud AI APIs (OpenAI, Azure, etc.)
- NO cloud OCR services (Google Vision, AWS Textract, etc.)
- NO frontend or web UI in initial build
- NO async/event-driven architecture — batch processing only
