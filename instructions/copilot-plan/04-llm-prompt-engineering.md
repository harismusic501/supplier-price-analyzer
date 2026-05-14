# 04 — LLM Prompt Engineering

## Overview

The LLM layer uses Ollama running `qwen2.5:7b` locally. Its sole responsibility is to convert raw extracted text into a strict JSON array of price records. All prompt construction happens in `app/llm/prompts.py`.

---

## Ollama Client Setup (`ollama_client.py`)

```python
import requests
import json

OLLAMA_HOST = "http://ollama:11434"   # from .env / config
MODEL = "qwen2.5:7b"

def call_ollama(prompt: str) -> str:
    response = requests.post(
        f"{OLLAMA_HOST}/api/generate",
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        },
        timeout=120
    )
    response.raise_for_status()
    return response.json()["response"]
```

---

## System Prompt Design Principles

1. **Role definition** — tell the model exactly what it is
2. **Language scope** — English, Chinese (Simplified & Traditional), Malay
3. **Output format** — demand ONLY a JSON array, nothing else
4. **Field definitions** — define every field clearly in the prompt
5. **Forbidden behaviors** — explicitly forbid calculations, assumptions, and extra text
6. **Examples** — include 1-2 few-shot examples

---

## Master System Prompt Template (`prompts.py`)

```python
SYSTEM_PROMPT = """
You are a data extraction assistant for a fruit and vegetable price analysis system.

Your task:
- Read the raw text extracted from a supplier price document
- Identify all product entries with their price information
- Return ONLY a valid JSON array — no explanation, no markdown, no extra text

The supplier document may contain text in:
- English
- Chinese (Simplified or Traditional)
- Malay

For each product found, extract:
- raw_item_name: the exact name as it appears in the document
- normalized_item_name: the standard English canonical name (e.g., "Apple", "Banana", "Tomato")
- quantity: numeric value only (e.g., 1, 10, 0.5)
- unit: the unit as it appears (e.g., kg, pcs, box, 公斤)
- normalized_unit: standardized unit — use only: KG, PCS, BOX, BUNCH, BAG, TRAY, PACK
- price: numeric value only — do NOT include currency symbols
- currency: 3-letter ISO code (MYR, USD, SGD, CNY, etc.)
- confidence: your confidence in this extraction from 0.0 to 1.0

Rules:
- If a field cannot be determined, use null
- quantity defaults to 1 if not stated
- currency defaults to MYR if not stated
- Do NOT perform any calculations
- Do NOT add commentary or explanation
- Return ONLY the JSON array

JSON schema:
[
  {
    "raw_item_name": "string",
    "normalized_item_name": "string",
    "quantity": number_or_null,
    "unit": "string_or_null",
    "normalized_unit": "string_or_null",
    "price": number_or_null,
    "currency": "string",
    "confidence": number
  }
]
"""
```

---

## Few-Shot Example Appended to Prompt

```python
FEW_SHOT_EXAMPLE = """
Example input:
苹果 富士  10kg  RM 18.50
Banana  1 dozen  RM 6.00
Tomato  1kg  3.20

Expected output:
[
  {
    "raw_item_name": "苹果 富士",
    "normalized_item_name": "Apple",
    "quantity": 10,
    "unit": "kg",
    "normalized_unit": "KG",
    "price": 18.50,
    "currency": "MYR",
    "confidence": 0.95
  },
  {
    "raw_item_name": "Banana",
    "normalized_item_name": "Banana",
    "quantity": 1,
    "unit": "dozen",
    "normalized_unit": "BUNCH",
    "price": 6.00,
    "currency": "MYR",
    "confidence": 0.97
  },
  {
    "raw_item_name": "Tomato",
    "normalized_item_name": "Tomato",
    "quantity": 1,
    "unit": "kg",
    "normalized_unit": "KG",
    "price": 3.20,
    "currency": "MYR",
    "confidence": 0.98
  }
]
"""
```

---

## Final Prompt Assembly (`qwen_normalizer.py`)

```python
def build_prompt(raw_text: str, supplier_name: str = "") -> str:
    supplier_hint = f"Supplier: {supplier_name}\n\n" if supplier_name else ""
    return (
        SYSTEM_PROMPT
        + "\n\n"
        + FEW_SHOT_EXAMPLE
        + "\n\nNow process the following supplier document:\n\n"
        + supplier_hint
        + raw_text
        + "\n\nReturn ONLY the JSON array:"
    )
```

---

## LLM Response Handling

1. Call `call_ollama(prompt)`
2. Strip any markdown code fences (` ```json ` ... ` ``` `)
3. Attempt `json.loads(response)`
4. If parse fails → log error → store raw response to `output/json/failed/` → skip record
5. If parse succeeds → pass to validation layer

---

## LLM Configuration (from `.env`)

```env
OLLAMA_HOST=http://ollama:11434
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_TIMEOUT=120
```

---

## Retry Policy

- Retry LLM call up to **2 times** on timeout or HTTP error
- On 3rd failure: log and skip the file (do NOT crash pipeline)
- Each retry uses the same prompt (no prompt modification on retry)
