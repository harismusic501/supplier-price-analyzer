import os
from typing import Any

from app.extractors import ExtractorError
from app.logger import get_logger

logger = get_logger(__name__)

# Lazy-load EasyOCR to avoid slow import at startup
_ocr_reader: Any = None


def _get_ocr():
    global _ocr_reader
    if _ocr_reader is None:
        try:
            import easyocr  # type: ignore
            # ch_sim covers Simplified Chinese; en covers English & Malay
            _ocr_reader = easyocr.Reader(
                ["en", "ch_sim"],
                gpu=False,
                verbose=False,
            )
        except Exception as e:
            raise ExtractorError(f"EasyOCR failed to initialise: {e}") from e
    return _ocr_reader


class ImageExtractor:
    """Extract raw text from image files using EasyOCR."""

    # Y-axis tolerance for grouping tokens into the same line (pixels)
    _LINE_TOLERANCE: int = 10

    def extract(self, file_path: str) -> dict:
        try:
            file_name = os.path.basename(file_path)
            logger.info(f"[ImageExtractor] Processing: {file_name}")

            reader = _get_ocr()
            results = reader.readtext(file_path)

            if not results:
                raise ExtractorError(f"EasyOCR returned no results for: {file_name}")

            tokens: list[tuple[float, str, float]] = []  # (y_mid, text, confidence)
            for (bbox, text, conf) in results:
                # bbox: [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
                y_mid = (bbox[0][1] + bbox[2][1]) / 2
                tokens.append((y_mid, text.strip(), float(conf)))

            if not tokens:
                raise ExtractorError(f"EasyOCR extracted no tokens from: {file_name}")

            raw_text = self._reconstruct_lines(tokens)
            avg_confidence = sum(c for _, _, c in tokens) / len(tokens)

            logger.info(
                f"[ImageExtractor] Extracted {len(tokens)} tokens, "
                f"avg confidence={avg_confidence:.2f} from {file_name}"
            )
            return {
                "file_name": file_name,
                "extraction_method": "easyocr",
                "raw_text": raw_text,
                "confidence": round(avg_confidence, 4),
            }
        except ExtractorError:
            raise
        except Exception as e:
            raise ExtractorError(f"ImageExtractor failed for '{file_path}': {e}") from e

    def _reconstruct_lines(
        self, tokens: list[tuple[float, str, float]]
    ) -> str:
        """Group tokens by Y proximity into lines, sort top-to-bottom."""
        tokens_sorted = sorted(tokens, key=lambda t: t[0])  # sort by y_mid
        lines: list[list[str]] = []
        current_line: list[str] = []
        current_y: float | None = None

        for y_mid, text, _ in tokens_sorted:
            if current_y is None or abs(y_mid - current_y) <= self._LINE_TOLERANCE:
                current_line.append(text)
                current_y = y_mid if current_y is None else (current_y + y_mid) / 2
            else:
                if current_line:
                    lines.append(current_line)
                current_line = [text]
                current_y = y_mid

        if current_line:
            lines.append(current_line)

        return "\n".join(" ".join(line) for line in lines)
