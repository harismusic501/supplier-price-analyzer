import os
import tempfile

import pdfplumber  # type: ignore

from app.extractors import ExtractorError
from app.logger import get_logger

logger = get_logger(__name__)

# Minimum character count from pdfplumber before falling back to OCR
_MIN_TEXT_LENGTH = 50


class PdfExtractor:
    """Extract text from PDF files.

    Strategy:
      1. Try pdfplumber (fast, accurate for digital PDFs).
      2. If extracted text is too short (scanned PDF), fall back to PaddleOCR
         by converting pages to images via pdf2image then using ImageExtractor.
    """

    def extract(self, file_path: str) -> dict:
        try:
            file_name = os.path.basename(file_path)
            logger.info(f"[PdfExtractor] Processing: {file_name}")

            result = self._try_pdfplumber(file_path, file_name)
            if result is not None:
                return result

            logger.warning(
                f"[PdfExtractor] pdfplumber returned insufficient text "
                f"(<{_MIN_TEXT_LENGTH} chars) — falling back to EasyOCR for {file_name}"
            )
            return self._fallback_paddleocr(file_path, file_name)

        except ExtractorError:
            raise
        except Exception as e:
            raise ExtractorError(f"PdfExtractor failed for '{file_path}': {e}") from e

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _try_pdfplumber(self, file_path: str, file_name: str) -> dict | None:
        try:
            text_parts: list[str] = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text() or ""
                    text_parts.append(page_text)

                    tables = page.extract_tables()
                    for table in tables:
                        for row in table:
                            row_text = "  ".join(
                                str(cell) if cell is not None else ""
                                for cell in row
                            )
                            text_parts.append(row_text)

            raw_text = "\n".join(text_parts).strip()
            if len(raw_text) < _MIN_TEXT_LENGTH:
                return None

            logger.info(f"[PdfExtractor] pdfplumber succeeded for {file_name}")
            return {
                "file_name": file_name,
                "extraction_method": "pdfplumber",
                "raw_text": raw_text,
                "confidence": 1.0,
            }
        except Exception as e:
            logger.warning(f"[PdfExtractor] pdfplumber error for {file_name}: {e}")
            return None

    def _fallback_paddleocr(self, file_path: str, file_name: str) -> dict:
        try:
            from pdf2image import convert_from_path  # type: ignore
            from app.extractors.image_extractor import ImageExtractor

            pages = convert_from_path(file_path, dpi=200)
            all_texts: list[str] = []
            all_confidences: list[float] = []

            with tempfile.TemporaryDirectory() as tmpdir:
                extractor = ImageExtractor()
                for i, page_img in enumerate(pages):
                    tmp_path = os.path.join(tmpdir, f"page_{i}.png")
                    page_img.save(tmp_path, "PNG")
                    page_result = extractor.extract(tmp_path)
                    all_texts.append(page_result["raw_text"])
                    all_confidences.append(page_result["confidence"])

            raw_text = "\n".join(all_texts).strip()
            avg_confidence = (
                sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
            )

            logger.info(
                f"[PdfExtractor] PaddleOCR fallback succeeded for {file_name}, "
                f"avg confidence={avg_confidence:.2f}"
            )
            return {
                "file_name": file_name,
                "extraction_method": "paddleocr",
                "raw_text": raw_text,
                "confidence": round(avg_confidence, 4),
            }
        except Exception as e:
            raise ExtractorError(
                f"PdfExtractor PaddleOCR fallback failed for '{file_path}': {e}"
            ) from e
