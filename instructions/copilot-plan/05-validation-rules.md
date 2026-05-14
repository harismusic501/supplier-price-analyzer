# 05 — Validation Rules

## Overview

Validation is the gate between LLM output and the database. Every record MUST pass all validation checks before being written to PostgreSQL. Invalid records are logged and skipped — the pipeline continues.

Validation is implemented using **Pydantic** models plus custom rule checkers.

---

## Validation Layers

```
LLM JSON Output
      │
      ▼
[1] JSON Structure Validation   (json_validator.py)
      │
      ▼
[2] Field-Level Validation       (Pydantic model)
      │
      ▼
[3] Business Rule Validation     (unit_validator.py)
      │
      ▼
[4] Duplicate Detection          (duplicate_validator.py)
      │
      ▼
Database Insertion
```

---

## Layer 1 — JSON Structure Validation (`json_validator.py`)

Rules:
- The LLM response must be parseable as valid JSON
- The top-level structure must be a list (`[]`)
- Each element must be a dict/object
- If the response is not a list → reject entire file response, log error
- Strip markdown code fences before parsing

```python
import json

def validate_json_structure(raw_response: str) -> list | None:
    cleaned = raw_response.strip().strip("```json").strip("```").strip()
    try:
        data = json.loads(cleaned)
        if not isinstance(data, list):
            raise ValueError("LLM response is not a JSON array")
        return data
    except (json.JSONDecodeError, ValueError) as e:
        log_error(f"JSON parse failed: {e}")
        return None
```

---

## Layer 2 — Field-Level Validation (Pydantic)

### Pydantic Model

```python
from pydantic import BaseModel, Field, field_validator
from typing import Optional

class PriceRecord(BaseModel):
    raw_item_name: str
    normalized_item_name: str
    quantity: Optional[float] = 1.0
    unit: Optional[str] = None
    normalized_unit: Optional[str] = None
    price: float
    currency: str = "MYR"
    confidence: float = Field(ge=0.0, le=1.0)

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, v):
        if v is None or v <= 0:
            raise ValueError("price must be greater than 0")
        return v

    @field_validator("quantity")
    @classmethod
    def quantity_must_be_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError("quantity must be greater than 0")
        return v

    @field_validator("normalized_item_name")
    @classmethod
    def name_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("normalized_item_name must not be empty")
        return v.strip()
```

### Field Rules Summary

| Field | Required | Rule |
|-------|----------|------|
| `raw_item_name` | Yes | Non-empty string |
| `normalized_item_name` | Yes | Non-empty string |
| `quantity` | No | Default 1.0; must be > 0 if provided |
| `unit` | No | Any string; null allowed |
| `normalized_unit` | No | Must be in allowed set if provided |
| `price` | Yes | Must be > 0 |
| `currency` | No | Default MYR; 2-5 char string |
| `confidence` | Yes | Float 0.0–1.0 |

---

## Layer 3 — Business Rule Validation (`unit_validator.py`)

### Allowed Normalized Units

```python
ALLOWED_NORMALIZED_UNITS = {"KG", "PCS", "BOX", "BUNCH", "BAG", "TRAY", "PACK"}

def validate_normalized_unit(unit: str | None) -> str | None:
    if unit is None:
        return None
    if unit.upper() in ALLOWED_NORMALIZED_UNITS:
        return unit.upper()
    # Try to map common raw values
    unit_map = {
        "kg": "KG", "kilogram": "KG", "kilograms": "KG",
        "pcs": "PCS", "pieces": "PCS", "piece": "PCS", "pc": "PCS",
        "box": "BOX", "boxes": "BOX",
        "bunch": "BUNCH", "bunches": "BUNCH",
        "bag": "BAG", "bags": "BAG",
        "tray": "TRAY", "trays": "TRAY",
        "pack": "PACK", "packs": "PACK",
        "公斤": "KG",
    }
    return unit_map.get(unit.lower(), unit.upper())  # fallback: uppercase as-is
```

### Currency Validation

```python
SUPPORTED_CURRENCIES = {"MYR", "USD", "SGD", "CNY", "THB", "IDR"}

def validate_currency(currency: str) -> str:
    currency = currency.upper().strip()
    if currency not in SUPPORTED_CURRENCIES:
        return "MYR"   # default fallback
    return currency
```

---

## Layer 4 — Duplicate Detection (`duplicate_validator.py`)

A record is a duplicate if all of these match an existing record in `weekly_prices` for the same `extracted_date` and `supplier_id`:
- `normalized_item_name`
- `normalized_unit`
- `price`

```python
def is_duplicate(session, supplier_id, normalized_item_name, normalized_unit, price, extracted_date) -> bool:
    existing = session.query(WeeklyPrice).filter_by(
        supplier_id=supplier_id,
        normalized_item_name=normalized_item_name,
        normalized_unit=normalized_unit,
        price=price,
        extracted_date=extracted_date
    ).first()
    return existing is not None
```

Duplicate records: log a warning, skip insertion (do NOT raise error).

---

## Validation Result Actions

| Result | Action |
|--------|--------|
| Valid record | Insert to `weekly_prices` |
| JSON parse failed | Log error, save raw to `output/json/failed/`, skip |
| Pydantic validation error | Log field error, skip record |
| Duplicate | Log warning, skip record |
| Unit unknown | Log warning, store with unit as-is |

---

## Validation Logging

All validation failures are written to:
1. `output/logs/` (Python logging)
2. `extraction_logs` database table with `stage='VALIDATION'`
