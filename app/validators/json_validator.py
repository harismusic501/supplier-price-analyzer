import json
import re

from app.logger import get_logger

logger = get_logger(__name__)

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def validate_json_structure(raw_response: str) -> list | None:
    """Strip markdown fences, parse JSON, and verify the result is a list."""
    text = raw_response.strip()
    match = _FENCE_RE.search(text)
    if match:
        text = match.group(1).strip()
    try:
        data = json.loads(text)
        if not isinstance(data, list):
            logger.error(
                f"[JsonValidator] Expected a JSON array but got {type(data).__name__}."
            )
            return None
        return data
    except json.JSONDecodeError as e:
        logger.error(f"[JsonValidator] JSON parse failed: {e}")
        return None
