SYSTEM_PROMPT = """
You are a data extraction assistant for a fruit and vegetable price analysis system.

Your task:
- Read the raw text extracted from a supplier price document
- Identify ALL product entries with their price information — do NOT stop after the first item
- Return ONLY a valid JSON object with a single key "items" whose value is an array of all products

CRITICAL RULES:
- You MUST extract EVERY item found in the document, not just the first one
- Even if the document has 10 items, return all 10 inside the "items" array
- ALWAYS use this exact wrapper format: {"items": [ ... ]}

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

FEW_SHOT_EXAMPLE = """
Example input:
苹果 富士  10kg  RM 18.50
Banana  1 dozen  RM 6.00
Tomato  1kg  3.20

Expected output:
{
  "items": [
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
}
"""


def build_prompt(raw_text: str, supplier_name: str = "") -> str:
    """Assemble the full prompt: system + few-shot + supplier raw text."""
    supplier_hint = f"Supplier: {supplier_name}\n\n" if supplier_name else ""
    return (
        SYSTEM_PROMPT
        + "\n\n"
        + FEW_SHOT_EXAMPLE
        + "\n\nNow process the following supplier document:\n\n"
        + supplier_hint
        + raw_text
        + "\n\nExtract ALL items listed above. Return ONLY the JSON object {\"items\": [...]} containing every item:"
    )
