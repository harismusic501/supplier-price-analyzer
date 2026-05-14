import os
from io import StringIO

import pandas as pd

from app.extractors import ExtractorError
from app.logger import get_logger

logger = get_logger(__name__)


class ExcelExtractor:
    """Extract raw text from .xlsx / .xls files using pandas."""

    def extract(self, file_path: str) -> dict:
        try:
            file_name = os.path.basename(file_path)
            logger.info(f"[ExcelExtractor] Processing: {file_name}")

            # Read all sheets; concatenate into one DataFrame
            xl = pd.ExcelFile(file_path, engine="openpyxl")
            frames: list[pd.DataFrame] = []
            for sheet in xl.sheet_names:
                df = xl.parse(sheet, header=None)
                df = df.dropna(how="all")
                if df.empty:
                    continue
                header_row = self._detect_header_row(df)
                df.columns = df.iloc[header_row]
                df = df.iloc[header_row + 1:].reset_index(drop=True)
                df = df.dropna(how="all")
                frames.append(df)

            if not frames:
                raise ExtractorError(f"No usable data found in Excel file: {file_name}")

            combined = pd.concat(frames, ignore_index=True)
            buffer = StringIO()
            combined.to_csv(buffer, index=False)
            raw_text = buffer.getvalue()

            logger.info(f"[ExcelExtractor] Extracted {len(combined)} rows from {file_name}")
            return {
                "file_name": file_name,
                "extraction_method": "pandas",
                "raw_text": raw_text,
                "confidence": 1.0,
            }
        except ExtractorError:
            raise
        except Exception as e:
            raise ExtractorError(f"ExcelExtractor failed for '{file_path}': {e}") from e

    @staticmethod
    def _detect_header_row(df: pd.DataFrame) -> int:
        """Return the index of the first row that has at least 3 non-null cells."""
        for i, row in df.iterrows():
            if row.notna().sum() >= 3:
                return int(i)  # type: ignore[arg-type]
        return 0
