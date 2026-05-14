import os


EXTENSION_MAP: dict[str, str] = {
    ".xlsx": "excel",
    ".xls": "excel",
    ".pdf": "pdf",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
}


def detect_file_type(file_path: str) -> str:
    """Return 'excel' | 'pdf' | 'image' | 'unsupported' based on file extension."""
    _, ext = os.path.splitext(file_path)
    return EXTENSION_MAP.get(ext.lower(), "unsupported")
