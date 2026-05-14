from app.logger import get_logger

logger = get_logger(__name__)

# Comprehensive raw-unit → canonical-unit mapping.
# Keys are lowercase (or exact multibyte string) for Chinese/Malay.
_UNIT_MAP: dict[str, str] = {
    # English — weight
    "kg": "KG", "kgs": "KG", "kilogram": "KG", "kilograms": "KG",
    "g": "KG", "gram": "KG", "grams": "KG", "gr": "KG",
    "lb": "KG", "lbs": "KG", "pound": "KG", "pounds": "KG",
    # English — count
    "pcs": "PCS", "pc": "PCS", "piece": "PCS", "pieces": "PCS",
    "unit": "PCS", "units": "PCS", "nos": "PCS", "no": "PCS",
    # English — box/carton
    "box": "BOX", "boxes": "BOX", "carton": "BOX", "cartons": "BOX",
    "ctn": "BOX", "ctns": "BOX",
    # English — bunch/bundle
    "bunch": "BUNCH", "bunches": "BUNCH",
    "bundle": "BUNCH", "bundles": "BUNCH",
    "dozen": "BUNCH", "doz": "BUNCH",
    # English — bag
    "bag": "BAG", "bags": "BAG",
    "sachet": "BAG", "sachets": "BAG",
    "pouch": "BAG",
    # English — tray
    "tray": "TRAY", "trays": "TRAY",
    # English — pack
    "pack": "PACK", "packs": "PACK",
    "packet": "PACK", "packets": "PACK",
    # Chinese — weight
    "公斤": "KG", "千克": "KG", "克": "KG",
    "斤": "KG",   # jin (~0.5 kg) — normalise label, not value
    "两": "KG",
    # Chinese — count
    "个": "PCS", "粒": "PCS", "颗": "PCS", "只": "PCS",
    # Chinese — box
    "箱": "BOX", "盒": "BOX", "纸箱": "BOX",
    # Chinese — bunch
    "扎": "BUNCH", "束": "BUNCH", "把": "BUNCH",
    # Chinese — bag
    "袋": "BAG",
    # Chinese — tray
    "托": "TRAY", "盘": "TRAY", "托盘": "TRAY",
    # Chinese — pack
    "包": "PACK",
    # Malay — weight
    "biji": "PCS", "buah": "PCS",
    "kotak": "BOX", "karton": "BOX",
    "ikat": "BUNCH", "ikatan": "BUNCH",
    "beg": "BAG",
    "dulang": "TRAY",
    "pek": "PACK", "paket": "PACK",
}


def convert_unit(raw_unit: str | None) -> str | None:
    """Convert a raw unit string to a canonical unit.

    Returns None if raw_unit is None.
    Falls back to the uppercased raw value if no mapping is found.
    """
    if raw_unit is None:
        return None
    # Try exact multibyte match first (Chinese/Malay keys)
    mapped = _UNIT_MAP.get(raw_unit) or _UNIT_MAP.get(raw_unit.lower())
    if mapped:
        return mapped
    logger.warning(f"[UnitConverter] No mapping for unit '{raw_unit}' — keeping as-is.")
    return raw_unit.upper()
