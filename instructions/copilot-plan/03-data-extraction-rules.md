# 03 — Data Extraction Rules

## Overview

This document defines the exact rules for extracting data from each supported file type. The extractor layer is purely deterministic — no AI is involved at this stage.

---

## Supported File Types

| Extension | Extractor | Fallback |
|-----------|-----------|---------|
| `.xlsx`, `.xls` | pandas + openpyxl | None |
| `.pdf` (digital) | pdfplumber | PaddleOCR |
| `.pdf` (scanned) | PaddleOCR | None |
| `.png`, `.jpg`, `.jpeg` | PaddleOCR | None |

---

## File Detection Rules (`file_detector.py`)

1. Read file extension (case-insensitive)
2. Map to extractor:
   - `.xlsx` / `.xls` → `ExcelExtractor`
   - `.pdf` → `PdfExtractor` (which internally tries pdfplumber first)
   - `.png` / `.jpg` / `.jpeg` → `ImageExtractor`
3. Log the detected file type and chosen extractor
4. If unsupported extension → log error, skip file, do NOT crash pipeline

---

## Excel Extraction Rules (`excel_extractor.py`)

**Tool:** pandas + openpyxl

**Rules:**
- Read all sheets unless a specific sheet name is configured
- Skip rows that are entirely empty
- Detect header row automatically (first non-empty row with ≥3 non-null cells)
- Return raw DataFrame as-is — do NOT apply any normalization here
- Store raw text per cell; do not coerce types at extraction stage

**Output format:**
```python
{
    "file_name": "supplier_green_farm.xlsx",
    "extraction_method": "pandas",
    "raw_text": "<csv-like string of extracted table>",
    "confidence": 1.0
}
```

---

## PDF Extraction Rules (`pdf_extractor.py`)

### Step 1 — Try pdfplumber

- Extract all text from all pages
- Extract tables using `page.extract_tables()`
- Concatenate text and table content
- If total extracted character count < 50 → treat as scanned → go to Step 2

### Step 2 — Fallback to PaddleOCR

- Convert PDF pages to images (use `pdf2image`)
- Run PaddleOCR on each page image
- Concatenate results
- Store per-word confidence scores
- Compute average confidence

**Output format:**
```python
{
    "file_name": "supplier_alpha_fruits.pdf",
    "extraction_method": "pdfplumber",   # or "paddleocr"
    "raw_text": "<full extracted text>",
    "confidence": 0.95   # 1.0 for pdfplumber, actual score for PaddleOCR
}
```

---

## Image Extraction Rules (`image_extractor.py`)

**Tool:** PaddleOCR

**Rules:**
- Use PaddleOCR with `lang='ch'` to support Chinese, English, Malay in one pass
- Extract bounding boxes, text, and confidence per token
- Reconstruct line-level text by grouping bounding boxes with similar Y-coordinates (±10px threshold)
- Sort lines top-to-bottom, left-to-right
- Compute average confidence across all tokens

**Output format:**
```python
{
    "file_name": "supplier_mobile_photo.png",
    "extraction_method": "paddleocr",
    "raw_text": "<reconstructed line-by-line text>",
    "confidence": 0.87
}
```

---

## PaddleOCR Configuration

```python
from paddleocr import PaddleOCR

ocr = PaddleOCR(
    use_angle_cls=True,
    lang='ch',          # supports Chinese + English + Malay
    use_gpu=False,      # CPU only (no GPU assumed)
    show_log=False
)
```

---

## Raw Extraction Output Contract

Every extractor MUST return a dict conforming to:

```python
{
    "file_name": str,           # original filename
    "extraction_method": str,   # pandas | pdfplumber | paddleocr
    "raw_text": str,            # full raw text string
    "confidence": float         # 0.0 to 1.0
}
```

This output is what gets passed to the LLM normalization layer.

---

## What Extractors Must NOT Do

- Must NOT normalize product names
- Must NOT apply unit conversion
- Must NOT call the LLM
- Must NOT write to the database
- Must NOT crash the full pipeline (always catch exceptions, log, continue)
