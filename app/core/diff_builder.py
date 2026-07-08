"""
Diff builder: generate a unified diff between original and corrected code.
Uses Python's standard library difflib — no external dependencies.
"""

import difflib
from pathlib import Path


def build_unified_diff(
    original: str,
    corrected: str,
    filename: str = "source",
) -> str:
    """
    Generate a unified diff string between original and corrected code.

    Args:
        original: The original source code.
        corrected: The corrected source code proposed by the LLM.
        filename: Label shown in the diff header (e.g. the file basename).

    Returns:
        A unified diff string. Empty string if the code is identical.
    """
    original_lines = original.splitlines(keepends=True)
    corrected_lines = corrected.splitlines(keepends=True)

    diff_lines = list(
        difflib.unified_diff(
            original_lines,
            corrected_lines,
            fromfile=f"original/{filename}",
            tofile=f"corrected/{filename}",
            lineterm="",
        )
    )

    return "\n".join(diff_lines)


def build_diff_lines(
    original: str,
    corrected: str,
    filename: str = "source",
) -> list[str]:
    """
    Return the diff as a list of individual lines (without trailing newlines).
    Useful for line-by-line rendering in the Textual UI.

    Args:
        original: The original source code.
        corrected: The corrected source code.
        filename: Label shown in the diff header.

    Returns:
        List of diff lines, each prefixed with '+', '-', ' ', or '@@'.
        Empty list if the code is identical.
    """
    diff_str = build_unified_diff(original, corrected, filename)
    if not diff_str:
        return []
    return diff_str.splitlines()


def has_changes(original: str, corrected: str) -> bool:
    """Return True if original and corrected differ (ignoring trailing whitespace)."""
    return original.rstrip() != corrected.rstrip()
