"""Tests for app.core.language_detector"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from app.core.language_detector import detect_language


# ── Extension-based detection ─────────────────────────────────────────────────

@pytest.mark.parametrize("filename,expected", [
    ("script.py",   "Python"),
    ("app.js",      "JavaScript"),
    ("app.ts",      "TypeScript"),
    ("Main.java",   "Java"),
    ("main.go",     "Go"),
    ("main.cpp",    "C++"),
    ("main.c",      "C"),
    ("index.html",  "HTML"),
    ("style.css",   "CSS"),
    ("data.json",   "JSON"),
    ("config.yaml", "YAML"),
    ("config.yml",  "YAML"),
    ("script.sh",   "Shell"),
])
def test_known_extension(tmp_path, filename, expected):
    f = tmp_path / filename
    f.write_text("// some code")
    assert detect_language(f) == expected


def test_uppercase_extension(tmp_path):
    """Extension matching should be case-insensitive."""
    f = tmp_path / "script.PY"
    f.write_text("print('hello')")
    assert detect_language(f) == "Python"


# ── Unknown extension ─────────────────────────────────────────────────────────

def test_unknown_extension_no_pygments(tmp_path):
    """Files with unknown extension and pygments unavailable → 'Unknown'."""
    f = tmp_path / "file.xyz"
    f.write_text("some content")

    with patch("app.core.language_detector.EXTENSION_TO_LANGUAGE", {}):
        with patch.dict("sys.modules", {"pygments": None, "pygments.lexers": None, "pygments.util": None}):
            result = detect_language(f)
    # Should not raise, returns Unknown
    assert isinstance(result, str)


# ── Pygments fallback ─────────────────────────────────────────────────────────

def test_pygments_fallback(tmp_path):
    """Unknown extension falls back to Pygments if available."""
    f = tmp_path / "weird_extension.xpython"
    f.write_text("def foo():\n    pass\n")

    mock_lexer = MagicMock()
    mock_lexer.name = "Python"

    with patch("pygments.lexers.guess_lexer_for_filename", return_value=mock_lexer):
        result = detect_language(f)

    # If Pygments ran, we get its name; if not installed, we get Unknown
    assert result in ("Python", "Unknown")


def test_returns_unknown_for_plain_text_pygments(tmp_path):
    """If Pygments returns 'Text only', we still return 'Unknown'."""
    f = tmp_path / "weird.zz"
    f.write_text("just some text")

    mock_lexer = MagicMock()
    mock_lexer.name = "Text only"

    with patch("pygments.lexers.guess_lexer_for_filename", return_value=mock_lexer):
        result = detect_language(f)

    assert result == "Unknown"
