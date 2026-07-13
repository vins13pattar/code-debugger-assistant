"""
Patch writer: apply corrected code to disk.

Three operations:
  - overwrite_file()     → replace the original file (with optional .bak backup)
  - save_corrected_copy() → write <name>_corrected.<ext> alongside original
"""

from pathlib import Path

from app.config import BACKUP_SUFFIX, CORRECTED_SUFFIX


def overwrite_file(
    file_path: Path,
    corrected_code: str,
    create_backup: bool = True,
) -> tuple[bool, str]:
    """
    Overwrite the original file with corrected code.

    Args:
        file_path: Resolved Path to the original source file.
        corrected_code: The corrected source code string.
        create_backup: If True, write a .bak copy before overwriting.

    Returns:
        (success, message) tuple.
    """
    try:
        if create_backup and file_path.exists():
            backup_path = file_path.with_suffix(file_path.suffix + BACKUP_SUFFIX)
            backup_path.write_text(
                file_path.read_text(encoding="utf-8", errors="replace"),
                encoding="utf-8",
            )

        file_path.write_text(corrected_code, encoding="utf-8")
        msg = f"✅ File updated: {file_path.name}"
        if create_backup:
            msg += f"\n   Backup saved: {file_path.name}{BACKUP_SUFFIX}"
        return True, msg

    except OSError as exc:
        return False, f"❌ Failed to write file: {exc}"


def save_corrected_copy(
    file_path: Path,
    corrected_code: str,
) -> tuple[bool, str]:
    """
    Save corrected code as a new file next to the original.
    Filename: <stem>_corrected<suffix>  e.g. main_corrected.py

    Args:
        file_path: Resolved Path to the original source file.
        corrected_code: The corrected source code string.

    Returns:
        (success, message) tuple.
    """
    try:
        corrected_path = file_path.with_stem(file_path.stem + CORRECTED_SUFFIX)
        corrected_path.write_text(corrected_code, encoding="utf-8")
        return True, f"✅ Corrected copy saved: {corrected_path.name}"

    except OSError as exc:
        return False, f"❌ Failed to save corrected copy: {exc}"
