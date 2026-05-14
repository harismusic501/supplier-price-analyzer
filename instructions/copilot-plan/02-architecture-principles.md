# 02 — Architecture Principles

## Core Architectural Philosophy

> **Deterministic extraction first. AI semantic normalization second. Strict validation before any database write.**

The system is divided into five strict layers. Each layer has a single responsibility and must not bleed into the next.

---

## Layer Model

```
┌──────────────────────────────────────────────────┐
│  Layer 1 — Ingestion & File Detection             │
│  Detect file type, route to correct extractor     │
├──────────────────────────────────────────────────┤
│  Layer 2 — Extraction                             │
│  Convert raw files to raw text / table data       │
│  (pandas / pdfplumber / PaddleOCR)                │
├──────────────────────────────────────────────────┤
│  Layer 3 — LLM Normalization                      │
│  Send raw text to Ollama, receive structured JSON │
│  (qwen2.5:7b via Ollama)                          │
├──────────────────────────────────────────────────┤
│  Layer 4 — Validation                             │
│  Validate JSON schema, business rules, duplicates │
│  (Pydantic + custom validators)                   │
├──────────────────────────────────────────────────┤
│  Layer 5 — Persistence & Analytics               │
│  Store validated records in PostgreSQL            │
│  Compute cheapest suppliers                       │
│  Export Excel reports                             │
└──────────────────────────────────────────────────┘
```

---

## LLM Boundary Rules

The LLM (qwen2.5:7b) is ONLY responsible for:
- Understanding multilingual product names (EN / ZH / MS)
- Mapping raw names to normalized canonical names
- Parsing unstructured text into the defined JSON schema
- Identifying: item name, quantity, unit, price, currency

The LLM must NEVER:
- Perform arithmetic or price calculations
- Decide which supplier is cheapest
- Write to the database
- Make schema or data decisions

---

## Python Boundary Rules

Python is responsible for ALL logic except semantic text understanding:
- File I/O and routing
- OCR orchestration
- LLM prompt construction and API calls
- JSON parsing and validation
- Database reads and writes
- Analytics queries (via SQL)
- Report generation

---

## Extraction Routing Decision Tree

```
File received
    │
    ├── .xlsx / .xls  →  pandas (no OCR)
    │
    ├── .pdf
    │     ├── digital PDF  →  pdfplumber
    │     └── scanned PDF  →  PaddleOCR (fallback)
    │
    └── .png / .jpg / .jpeg  →  PaddleOCR
```

Detection of scanned vs digital PDF:
- Try pdfplumber first
- If extracted text length < threshold (e.g., 50 chars), treat as scanned → fallback to PaddleOCR

---

## Normalization Architecture

Normalization is two-phase:

**Phase 1 — LLM Normalization (at extraction time)**
- LLM maps multilingual raw names to normalized English names in JSON output
- LLM maps raw units to normalized units

**Phase 2 — Catalog Lookup (at persistence time)**
- Python looks up `master_product_catalog` to confirm or override LLM mapping
- Python looks up `product_aliases` table to match known aliases
- If unresolved: log warning, store as-is, flag for review

---

## Database Architecture

Single relational PostgreSQL database.

Key tables:
| Table | Role |
|-------|------|
| `suppliers` | Master supplier registry |
| `supplier_files` | Audit trail for every ingested file |
| `master_product_catalog` | Canonical product names |
| `product_aliases` | Multilingual/variant name mappings |
| `weekly_prices` | Core transactional pricing data |
| `extraction_logs` | Pipeline audit and error logs |

---

## No-Go Architecture Decisions
| What | Why it's excluded |
|------|-------------------|
| LangChain | Unnecessary abstraction for a direct Ollama call |
| Vector DB | No semantic search needed; relational SQL is sufficient |
| RAG | Documents are structured price lists, not knowledge bases |
| Cloud AI APIs | Must run fully locally |
| Frontend/UI | Backend-only; terminal commands and Excel output |
| Async processing | Batch processing is sufficient for weekly cadence |

---

## Module Dependency Graph

```
main.py
  └── services/
        ├── ingestion_service.py
        │     └── extractors/ (pdf, image, excel, file_detector)
        ├── extraction_service.py
        │     └── llm/ (ollama_client, prompts, qwen_normalizer)
        ├── normalization_service.py
        │     └── normalization/ (product_normalizer, unit_converter)
        │     └── validators/ (json_validator, unit_validator, duplicate_validator)
        └── reporting_service.py
              └── analytics/ (cheapest_supplier)
              └── exporters/ (excel_exporter)
              └── db/ (database, models, repository)
```
