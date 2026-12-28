"""
Shared validation helpers for CareerPath.

These utilities are used by multiple blueprints to enforce
file, path, and input safety rules.
"""
import os

ALLOWED_EXTENSIONS = {"pdf", "docx"}
ALLOWED_MIME_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def allowed_extension(filename: str) -> bool:
    """Return True if the filename has an allowed extension."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def is_path_within_upload_dir(filepath: str, upload_dir: str) -> bool:
    """Return True if the resolved filepath is strictly inside upload_dir.

    Prevents path traversal attacks.
    """
    real_upload = os.path.realpath(os.path.abspath(upload_dir))
    real_file = os.path.realpath(os.path.abspath(filepath))
    return real_file.startswith(real_upload + os.sep) or real_file == real_upload


def sanitize_string(value: str, max_length: int = 500) -> str:
    """Strip leading/trailing whitespace and truncate to max_length.

    Returns an empty string for non-string inputs.
    """
    if not isinstance(value, str):
        return ""
    return value.strip()[:max_length]
