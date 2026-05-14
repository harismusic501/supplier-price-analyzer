from app.logger import get_logger

logger = get_logger(__name__)

ALLOWED_NORMALIZED_UNITS: set[str] = {
    "KG", "PCS", "BOX", "BUNCH", "BAG", "TRAY", "PACK",
}

SUPPORTED_CURRENCIES: set[str] = {
    "MYR", "USD", "SGD", "CNY", "THB", "IDR",
}

# Mapping from raw/common strings → canonical unit
_UNIT_MAP: dict[str, str] = {
    # English
    "kg": "KG", "kilogram": "KG", "kilograms": "KG",
    "g": "KG", "gram": "KG", "grams": "KG",
    "pcs": "PCS", "pc": "PCS", "piece": "PCS", "pieces": "PCS",
    "unit": "PCS", "units": "PCS",
    "box": "BOX", "boxes": "BOX", "carton": "BOX", "ctn": "BOX",
    "bunch": "BUNCH", "bunches": "BUNCH", "bundle": "BUNCH", "dozen": "BUNCH",
    "bag": "BAG", "bags": "BAG", "sachet": "BAG",
    "tray": "TRAY", "trays": "TRAY",
    "pack": "PACK", "packs": "PACK", "packet": "PACK", "packets": "PACK",
    # Chinese
    "公斤": "KG", "千克": "KG", "克": "KG",
    "斤": "KG",    # jin ≈ 0.5 kg, normalise to KG label
    "个": "PCS", "粒": "PCS", "颗": "PCS",
    "箱": "BOX", "盒": "BOX", "纸箱": "BOX",
    "扎": "BUNCH", "束": "BUNCH",
    "袋": "BAG",
    "托": "TRAY", "盘": "TRAY",
    "包": "PACK",
    # Malay
    "kg": "KG",
    "biji": "PCS", "buah": "PCS",
    "kotak": "BOX", "karton": "BOX",
    "ikat": "BUNCH", "doz": "BUNCH",
    "beg": "BAG",
    "dulang": "TRAY",
    "pek": "PACK",
}


def validate_normalized_unit(unit: str | None) -> str | None:
    """Return a canonical unit string, or None if unit is None."""
    if unit is None:
        return None
    if unit.upper() in ALLOWED_NORMALIZED_UNITS:
        return unit.upper()
    mapped = _UNIT_MAP.get(unit.lower()) or _UNIT_MAP.get(unit)
    if mapped:
        return mapped
    # Fallback: uppercase as-is so the value is preserved for review
    logger.warning(f"[UnitValidator] Unknown unit '{unit}' — storing as-is.")
    return unit.upper()


def validate_currency(currency: str) -> str:
    """Return the currency string if supported, else fall back to MYR."""
    if not currency:
        return "MYR"
    normalised = currency.upper().strip()
    if normalised not in SUPPORTED_CURRENCIES:
        logger.warning(
            f"[UnitValidator] Unsupported currency '{currency}' — defaulting to MYR."
        )
        return "MYR"
    return normalised
