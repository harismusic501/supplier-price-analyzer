# Technical Requirements

## Overview

Build a production-style backend Python application for AI-assisted supplier price extraction and analysis.

The system must:

* Read supplier documents from local folders
* Extract structured data from unstructured files
* Normalize multilingual product names
* Store validated records in PostgreSQL
* Generate cheapest supplier analysis reports in Excel
* Run fully locally using Docker Compose

---

# Tech Stack

## Backend

* Python 3.12

## AI / OCR

* Ollama
* qwen2.5:7b
* PaddleOCR

## Document Processing

* pdfplumber
* pandas
* openpyxl

## Database

* PostgreSQL

## ORM / Validation

* SQLAlchemy
* Pydantic

## Containerization

* Docker
* Docker Compose

## Logging

* Python logging module

---

# Configuration Requirements

* Use environment variables
* Use `.env` file
* Avoid hardcoded values

Configurations should support:

* DB connection
* Ollama host
* Input/output folders
* Logging level

---

# Project Structure

```text
supplier-price-analyzer/
│
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env
├── README.md
│
├── input/
│   └── weekly_YYYY_MM_DD/
│
├── output/
│   ├── reports/
│   ├── json/
│   └── logs/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── logger.py
│   │
│   ├── extractors/
│   │   ├── pdf_extractor.py
│   │   ├── image_extractor.py
│   │   ├── excel_extractor.py
│   │   └── file_detector.py
│   │
│   ├── llm/
│   │   ├── ollama_client.py
│   │   ├── prompts.py
│   │   └── qwen_normalizer.py
│   │
│   ├── validators/
│   │   ├── json_validator.py
│   │   ├── unit_validator.py
│   │   └── duplicate_validator.py
│   │
│   ├── normalization/
│   │   ├── product_normalizer.py
│   │   └── unit_converter.py
│   │
│   ├── analytics/
│   │   └── cheapest_supplier.py
│   │
│   ├── exporters/
│   │   └── excel_exporter.py
│   │
│   ├── db/
│   │   ├── database.py
│   │   ├── models.py
│   │   └── repository.py
│   │
│   └── services/
│       ├── ingestion_service.py
│       ├── extraction_service.py
│       ├── normalization_service.py
│       └── reporting_service.py
│
└── sql/
    └── init.sql
```

---

# Database Requirements

## Table: suppliers

Fields:

* id
* supplier_name
* contact_details
* created_at

---

## Table: weekly_prices

Fields:

* id
* supplier_id
* file_name
* raw_item_name
* normalized_item_name
* quantity
* unit
* normalized_unit
* price
* currency
* extraction_confidence
* extracted_date
* created_at

---

## Table: master_product_catalog

Fields:

* id
* canonical_name
* aliases
* language
* category

---

# Document Processing Requirements

## File Ingestion

Read all files from local folder.

Supported formats:

* PDF
* PNG
* JPG
* JPEG
* XLSX

---

## File Detection

* Detect file type automatically
* Route to correct extractor

---

# Extraction Strategy

## Excel

Use:

* pandas
* openpyxl

Do NOT use OCR for Excel.

---

## PDF

Use:

* pdfplumber first

Fallback:

* PaddleOCR if scanned PDF

---

## Images

Use:

* PaddleOCR

---

# OCR Requirements

Use PaddleOCR locally.

No cloud OCR services.

OCR must support:

* English
* Chinese
* Malay

Store:

* extracted raw text
* OCR confidence score

---

# LLM Requirements

Use:

* Ollama locally
* qwen2.5:7b model

Do NOT use cloud AI APIs.

---

# LLM Responsibilities

LLM must:

* understand multilingual text
* normalize product names
* identify:

  * item name
  * quantity
  * unit
  * price
  * currency
  * supplier
* convert extracted content into strict JSON schema

LLM must return ONLY valid JSON.

---

# JSON Schema Example

```json
[
  {
    "supplier_name": "",
    "contact_details": "",
    "raw_item_name": "",
    "normalized_item_name": "",
    "quantity": "",
    "unit": "",
    "price": 0,
    "currency": "",
    "confidence": 0.0
  }
]
```

---

# Validation Requirements

Before database insertion:

Validate:

* valid JSON
* required fields
* numeric price
* duplicate rows
* supported units
* empty/null values

Reject invalid records.

Store validation errors into logs.

---

# Normalization Requirements

Normalize:

* multilingual names
* unit formats
* duplicate aliases

Examples:

| Raw Value  | Normalized |
| ---------- | ---------- |
| 苹果         | Apple      |
| Fuji Apple | Apple      |
| Apple Fuji | Apple      |

---

# Unit Normalization Examples

Normalize:

* kg
* kilogram
* كيلو

Into:

* KG

---

# Analytics Requirements

Build analytics engine to:

* determine cheapest supplier by item
* compare prices by extraction date
* support weekly analysis

Python/SQL should determine:

* minimum price
* supplier details
* quantity
* contact details

---

# Report Generation Requirements

Generate Excel report.

Output path:

```text
output/reports/
```

Excel columns:

* Item
* Normalized Item
* Cheapest Price
* Supplier
* Contact Details
* Quantity
* Currency
* Date

Use:

* pandas
* openpyxl

---

# Command Line Requirements

## Process Supplier Files

```bash
python main.py process --input ./input/weekly_2026_05_14
```

---

## Generate Cheapest Supplier Report

```bash
python main.py report --date 2026-05-14
```

---

# Docker Requirements

Use Docker Compose.

Containers:

1. app
2. postgres
3. ollama

Docker requirements:

* persistent PostgreSQL volume
* mounted input/output folders
* environment variable support

---

# Logging Requirements

Add structured logs for:

* file processing
* OCR extraction
* LLM response
* validation errors
* DB insertions
* report generation

Store logs in:

```text
output/logs/
```

---

# Error Handling Requirements

Implement:

* retry logic
* OCR fallback logic
* malformed JSON handling
* DB transaction rollback
* invalid file handling

---

# Quality Requirements

Focus strongly on:

* extraction accuracy
* multilingual support
* modular architecture
* maintainability
* deterministic validation
* production reliability

---

# Avoid

Do NOT:

* use vector databases
* use graph databases
* use RAG
* use LangChain
* use frontend/UI
* use cloud AI APIs
* use cloud OCR APIs

---

# Expected Final Output

The system should:

1. Read supplier files from local folder
2. Extract multilingual structured data accurately
3. Normalize products and units
4. Store validated data in PostgreSQL
5. Generate Excel report containing cheapest supplier analysis
6. Run fully locally using Docker Compose
