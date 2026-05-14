# 01 — Project Overview

## Project Name
Supplier Price Analyzer

## One-Line Description
A production-style, fully local, AI-assisted ETL pipeline that ingests weekly supplier price documents (PDF / Excel / Images), extracts multilingual structured pricing data, normalizes it, stores it in PostgreSQL, and generates an Excel report identifying the cheapest supplier per item.

---

## Business Problem
Fruit and vegetable wholesalers receive weekly price lists from multiple suppliers. Each supplier uses a different format and layout. Products are named in English, Chinese, or Malay. The goal is to automatically process all supplier files and answer: **"Who is the cheapest supplier for each item this week?"**

---

## What This System Is
- A backend AI-assisted ETL pipeline
- A deterministic validation and normalization engine
- A PostgreSQL-backed analytics system
- A local Docker Compose application

## What This System Is NOT
- Not a chatbot
- Not a RAG system
- Not a vector-search system
- Not a frontend/GUI application
- Not a cloud-dependent service

---

## Core Workflow (High Level)

```
Input Folder (PDF/XLSX/PNG/JPG)
        ↓
File Detection & Routing
        ↓
Extraction (pandas / pdfplumber / PaddleOCR)
        ↓
LLM Normalization (Ollama qwen2.5:7b)
        ↓
Validation (Pydantic)
        ↓
Database Persistence (PostgreSQL via SQLAlchemy)
        ↓
Analytics (cheapest supplier per item)
        ↓
Excel Report Export (output/reports/)
```

---

## Key Priorities (in order)
1. **Accuracy** — extraction and normalization must be correct
2. **Reliability** — the pipeline must handle all file types gracefully
3. **Auditability** — every extraction, validation result, and error is logged
4. **Modularity** — each component is independently testable and replaceable
5. **Local-first** — no cloud APIs, no internet dependency

---

## Runtime Environment
| Component | Version / Tool |
|-----------|---------------|
| Python    | 3.12 (inside Docker) — host has 3.14 |
| Database  | PostgreSQL 16+ |
| LLM       | Ollama + qwen2.5:7b (locally installed) |
| OCR       | PaddleOCR (local) |
| Container | Docker Compose |

---

## Repository Root
All code lives under:
```
supplier-price-analyzer/
```

## Input / Output Convention
| Path | Purpose |
|------|---------|
| `input/weekly_YYYY_MM_DD/` | Drop supplier files here per week |
| `output/reports/` | Generated Excel cheapest-supplier reports |
| `output/json/` | Intermediate LLM JSON responses |
| `output/logs/` | Structured pipeline logs |
