import json
import os
import re
from datetime import datetime

from app.config import settings
from app.llm.ollama_client import call_ollama_with_retry
from app.llm.prompts import build_prompt
from app.logger import get_logger

logger = get_logger(__name__)

# Matches ```json ... ``` or ``` ... ``` fences
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def normalize(
    raw_text: str,
    supplier_name: str = "",
    source_label: str = "document",
) -> list[dict] | None:
    """Call the LLM to normalise raw extracted text into a list of price dicts.

    Args:
        raw_text:      Raw text from the extractor.
        supplier_name: Optional supplier name appended to the prompt.
        source_label:  Used for naming the failure dump file (e.g. file stem).

    Returns:
        A list of raw dicts (not yet Pydantic-validated), or None on failure.
    """
    prompt = build_prompt(raw_text, supplier_name)
    raw_response = call_ollama_with_retry(prompt)

    if raw_response is None:
        logger.error(
            f"[QwenNormalizer] LLM returned no response for '{source_label}'."
        )
        return None

    cleaned = _strip_fences(raw_response)

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error(
            f"[QwenNormalizer] JSON parse failed for '{source_label}': {e}. "
            f"Saving raw response to failed/ directory."
        )
        _save_failed_response(raw_response, source_label)
        return None

    if not isinstance(parsed, list):
        # LLM sometimes returns a wrapper object instead of a bare array.
        # e.g.  {"items": [...]}  or  {"data": [...]}
        # Try to unwrap any list value from the dict first.
        if isinstance(parsed, dict):
            list_values = [v for v in parsed.values() if isinstance(v, list)]
            if list_values:
                # Use the longest list found — most likely the items array
                parsed = max(list_values, key=len)
                logger.info(
                    f"[QwenNormalizer] Unwrapped list from dict wrapper for '{source_label}'."
                )
            else:
                # Truly a single-item dict — wrap as 1-element list
                logger.warning(
                    f"[QwenNormalizer] Got a single dict for '{source_label}', "
                    "wrapping in list."
                )
                parsed = [parsed]
        else:
            logger.error(
                f"[QwenNormalizer] Expected JSON array but got "
                f"{type(parsed).__name__} for '{source_label}'. Saving raw response."
            )
            _save_failed_response(raw_response, source_label)
            return None

    logger.info(
        f"[QwenNormalizer] Successfully parsed {len(parsed)} record(s) "
        f"from '{source_label}'."
    )
    return parsed


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _strip_fences(text: str) -> str:
    """Remove markdown code fences if present; otherwise return text as-is."""
    match = _FENCE_RE.search(text)
    if match:
        return match.group(1).strip()
    return text.strip()


def _save_failed_response(raw_response: str, source_label: str) -> None:
    """Persist the raw LLM output to output/json/failed/ for debugging."""
    try:
        failed_dir = os.path.join(settings.OUTPUT_BASE_DIR, "json", "failed")
        os.makedirs(failed_dir, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
        safe_label = re.sub(r"[^\w\-]", "_", source_label)
        file_path = os.path.join(failed_dir, f"{safe_label}_{timestamp}.txt")
        with open(file_path, "w", encoding="utf-8") as fh:
            fh.write(raw_response)
        logger.info(f"[QwenNormalizer] Raw response saved to: {file_path}")
    except Exception as e:
        logger.warning(f"[QwenNormalizer] Could not save failed response: {e}")
