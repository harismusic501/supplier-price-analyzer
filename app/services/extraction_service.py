from app.extractors import ExtractorError
from app.extractors.excel_extractor import ExcelExtractor
from app.extractors.file_detector import detect_file_type
from app.extractors.image_extractor import ImageExtractor
from app.extractors.pdf_extractor import PdfExtractor
from app.logger import get_logger

logger = get_logger(__name__)

_excel_extractor = ExcelExtractor()
_pdf_extractor = PdfExtractor()
_image_extractor = ImageExtractor()


def extract_file(file_path: str) -> dict | None:
    """Route file_path to the correct extractor and return the extraction dict.

    Returns None if the file type is unsupported or extraction fails.
    """
    file_type = detect_file_type(file_path)

    try:
        if file_type == "excel":
            return _excel_extractor.extract(file_path)
        elif file_type == "pdf":
            return _pdf_extractor.extract(file_path)
        elif file_type == "image":
            return _image_extractor.extract(file_path)
        else:
            logger.warning(
                f"[ExtractionService] Unsupported file type for: {file_path}"
            )
            return None
    except ExtractorError as e:
        logger.error(f"[ExtractionService] Extraction failed for '{file_path}': {e}")
        return None
    except Exception as e:
        logger.error(
            f"[ExtractionService] Unexpected error extracting '{file_path}': {e}"
        )
        return None
