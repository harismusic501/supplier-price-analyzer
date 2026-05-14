import time

import requests

from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)

_MAX_RETRIES = 2
_RETRY_DELAY_SECONDS = 5


def call_ollama(prompt: str) -> str:
    """Send a prompt to Ollama and return the raw response string."""
    url = f"{settings.OLLAMA_HOST}/api/generate"
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
    }
    response = requests.post(url, json=payload, timeout=settings.OLLAMA_TIMEOUT)
    response.raise_for_status()
    return response.json()["response"]


def call_ollama_with_retry(prompt: str) -> str | None:
    """Call Ollama with up to _MAX_RETRIES retries on network/timeout errors.

    Returns the response string, or None if all attempts fail.
    """
    last_error: Exception | None = None
    for attempt in range(1, _MAX_RETRIES + 2):  # attempts: 1, 2, 3
        try:
            return call_ollama(prompt)
        except (requests.Timeout, requests.ConnectionError) as e:
            last_error = e
            if attempt <= _MAX_RETRIES:
                logger.warning(
                    f"[OllamaClient] Attempt {attempt} failed ({type(e).__name__}). "
                    f"Retrying in {_RETRY_DELAY_SECONDS}s..."
                )
                time.sleep(_RETRY_DELAY_SECONDS)
        except requests.HTTPError as e:
            last_error = e
            if attempt <= _MAX_RETRIES:
                logger.warning(
                    f"[OllamaClient] HTTP error on attempt {attempt}: {e}. "
                    f"Retrying in {_RETRY_DELAY_SECONDS}s..."
                )
                time.sleep(_RETRY_DELAY_SECONDS)
        except Exception as e:
            logger.error(f"[OllamaClient] Unexpected error: {e}")
            return None

    logger.error(
        f"[OllamaClient] All {_MAX_RETRIES + 1} attempts failed. "
        f"Last error: {last_error}"
    )
    return None
