"""
File loader: validate and read source code files from disk.
Uses plain Python pathlib/open() — no external dependencies.
"""

from pathlib import Path

from app.config import MAX_FILE_SIZE_BYTES


class FileLoaderError(Exception):
    """Base class for file loader errors."""


class EmptyFileError(FileLoaderError):
    """Raised when the file exists but contains no content."""


class FileTooLargeError(FileLoaderError):
    """Raised when the file exceeds the maximum allowed size."""


def load_file(path: str) -> tuple[str, Path]:
    """
    Validate and read a source code file.

    Args:
        path: Absolute or relative path to the source file.

    Returns:
        A tuple of (source_code, resolved_path).

    Raises:
        FileNotFoundError: If the path does not exist or is not a file.
        EmptyFileError: If the file is empty.
        FileTooLargeError: If the file exceeds MAX_FILE_SIZE_BYTES.
        OSError: If the file cannot be read (permissions, etc.).
    """
    resolved = Path(path).resolve()

    if not resolved.exists():
        raise FileNotFoundError(f"File not found: {resolved}")

    if not resolved.is_file():
        raise FileNotFoundError(f"Path is not a file: {resolved}")

    size = resolved.stat().st_size
    if size == 0:
        raise EmptyFileError(f"File is empty: {resolved}")

    if size > MAX_FILE_SIZE_BYTES:
        raise FileTooLargeError(
            f"File is too large ({size:,} bytes). "
            f"Maximum allowed: {MAX_FILE_SIZE_BYTES:,} bytes."
        )

    source_code = resolved.read_text(encoding="utf-8", errors="replace")

    if not source_code.strip():
        raise EmptyFileError(f"File contains only whitespace: {resolved}")

    return source_code, resolved
