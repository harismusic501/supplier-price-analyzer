# 07 — Processing Flow

## Overview

This document describes the end-to-end data flow from raw input files to the final Excel report. Each stage maps directly to a service class in `app/services/`.

---

## End-to-End Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│  INPUT: ./input/weekly_YYYY_MM_DD/                              │
│  Files: PDF, XLSX, PNG, JPG                                     │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 1 — Ingestion Service (ingestion_service.py)             │
│  • Scan input folder                                            │
│  • Detect file types                                            │
│  • Resolve supplier name from filename                          │
│  • Register file in supplier_files table (status=PENDING)       │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 2 — Extraction Service (extraction_service.py)           │
│  • Route to correct extractor:                                  │
│    - .xlsx → ExcelExtractor (pandas)                            │
│    - .pdf  → PdfExtractor (pdfplumber → PaddleOCR fallback)    │
│    - image → ImageExtractor (PaddleOCR)                         │
│  • Returns: raw_text, extraction_method, confidence             │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 3 — LLM Normalization (qwen_normalizer.py)               │
│  • Build prompt (system + few-shot + raw_text)                  │
│  • Call Ollama qwen2.5:7b                                       │
│  • Receive JSON array response                                  │
│  • Save raw response to output/json/                            │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 4 — Normalization Service (normalization_service.py)     │
│  • Parse and validate JSON structure                            │
│  • Apply Pydantic field validation (per record)                 │
│  • Normalize units (unit_converter.py)                          │
│  • Lookup/confirm product in master_product_catalog             │
│  • Detect and skip duplicates                                   │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 5 — Database Persistence (repository.py)                 │
│  • Insert valid records into weekly_prices                      │
│  • Update supplier_files status → SUCCESS or FAILED            │
│  • Write extraction_logs entries                                │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 6 — Analytics + Report (reporting_service.py)            │
│  • Run cheapest supplier SQL query for target date              │
│  • Export Excel report via openpyxl                             │
│  • Save to output/reports/cheapest_YYYY_MM_DD.xlsx             │
└─────────────────────────────────────────────────────────────────┘
```

---

## CLI Entry Points (`main.py`)

### Process Command
```bash
python main.py process --input ./input/weekly_2026_05_14
```
Runs Steps 1–5 for all files in the specified folder.

### Report Command
```bash
python main.py report --date 2026-05-14
```
Runs Step 6 — generates cheapest supplier Excel report for the given date.

### Combined Command (optional convenience)
```bash
python main.py process --input ./input/weekly_2026_05_14 --report
```
Runs Steps 1–6 in one pass.

---

## Supplier Name Resolution

Supplier name is derived from the filename before the first underscore:

| Filename | Resolved Supplier |
|----------|------------------|
| `supplier_alpha_fruits.pdf` | alpha_fruits |
| `supplier_green_farm.xlsx` | green_farm |
| `supplier_asia_market.pdf` | asia_market |

If the supplier does not exist in the `suppliers` table → insert a new record with the derived name.

---

## Extracted Date Resolution

- Derived from the input folder name: `weekly_YYYY_MM_DD`
- `weekly_2026_05_14` → `extracted_date = date(2026, 5, 14)`
- All records from that run share the same `extracted_date`

---

## Per-File State Transitions

```
PENDING → (extraction attempted) → SUCCESS or FAILED
```

- `supplier_files.processing_status` is updated after each file completes
- On exception: mark as FAILED, log, continue to next file

---

## Analytics Query (Step 6)

```sql
SELECT
    wp.normalized_item_name,
    wp.normalized_unit,
    MIN(wp.price) AS cheapest_price,
    s.supplier_name,
    s.contact_number,
    s.email,
    wp.quantity,
    wp.currency,
    wp.extracted_date
FROM weekly_prices wp
JOIN suppliers s ON wp.supplier_id = s.id
WHERE wp.extracted_date = :target_date
GROUP BY
    wp.normalized_item_name,
    wp.normalized_unit,
    s.supplier_name,
    s.contact_number,
    s.email,
    wp.quantity,
    wp.currency,
    wp.extracted_date
ORDER BY wp.normalized_item_name;
```

---

## Excel Report Output Format

File: `output/reports/cheapest_YYYY_MM_DD.xlsx`

| Item | Normalized Item | Cheapest Price | Supplier | Contact | Quantity | Unit | Currency | Date |
|------|----------------|---------------|----------|---------|---------|------|---------|------|

- One worksheet named "Cheapest Suppliers"
- Header row bold, frozen
- Auto-column width
