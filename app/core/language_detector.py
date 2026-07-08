"""
Language detector: map file extension → language name.
Falls back to Pygments content-based detection if extension is unknown.
"""

from pathlib import Path

from app.config import EXTENSION_TO_LANGUAGE


def detect_language(file_path: Path | str) -> str:
    """
    Detect the programming language of a source file.

    Strategy:
    1. Look up the file extension in EXTENSION_TO_LANGUAGE.
    2. If not found, attempt Pygments content-based lexer guessing.
    3. Return "Unknown" if both strategies fail.

    Args:
        file_path: Path to the source file (extension is used first).

    Returns:
        Human-readable language name, e.g. "Python", "JavaScript", "Unknown".
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    # Strategy 1: extension map (fast, deterministic)
    if ext in EXTENSION_TO_LANGUAGE:
        return EXTENSION_TO_LANGUAGE[ext]

    # Strategy 2: Pygments content-based fallback
    try:
        from pygments.lexers import guess_lexer_for_filename, guess_lexer
        from pygments.util import ClassNotFound

        source = path.read_text(encoding="utf-8", errors="replace")

        try:
            lexer = guess_lexer_for_filename(path.name, source)
        except ClassNotFound:
            lexer = guess_lexer(source)

        name = lexer.name
        # Filter out Pygments' generic/fallback lexers
        if name not in ("Text only", "Plain Text", ""):
            return name
    except Exception:
        pass

    return "Unknown"
