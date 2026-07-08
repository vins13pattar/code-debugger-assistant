"""Tests for app.core.diff_builder"""

import pytest
from app.core.diff_builder import build_unified_diff, build_diff_lines, has_changes


ORIGINAL = """\
def add(a, b)
    return a + b

result = add(10)
print(result)
"""

CORRECTED = """\
def add(a, b):
    return a + b

result = add(10, 20)
print(result)
"""


# ── build_unified_diff ────────────────────────────────────────────────────────

def test_unified_diff_produces_output():
    diff = build_unified_diff(ORIGINAL, CORRECTED, filename="buggy.py")
    assert diff  # non-empty
    assert "---" in diff
    assert "+++" in diff


def test_unified_diff_shows_additions():
    diff = build_unified_diff(ORIGINAL, CORRECTED)
    assert "+def add(a, b):" in diff


def test_unified_diff_shows_removals():
    diff = build_unified_diff(ORIGINAL, CORRECTED)
    assert "-def add(a, b)" in diff


def test_unified_diff_identical_code_is_empty():
    diff = build_unified_diff(ORIGINAL, ORIGINAL)
    assert diff == ""


# ── build_diff_lines ──────────────────────────────────────────────────────────

def test_diff_lines_returns_list():
    lines = build_diff_lines(ORIGINAL, CORRECTED)
    assert isinstance(lines, list)
    assert len(lines) > 0


def test_diff_lines_identical_returns_empty():
    lines = build_diff_lines(ORIGINAL, ORIGINAL)
    assert lines == []


def test_diff_lines_no_trailing_newlines():
    lines = build_diff_lines(ORIGINAL, CORRECTED)
    for line in lines:
        assert not line.endswith("\n"), f"Line should not end with newline: {line!r}"


def test_diff_lines_contain_plus_and_minus():
    lines = build_diff_lines(ORIGINAL, CORRECTED)
    add_lines = [l for l in lines if l.startswith("+") and not l.startswith("+++")]
    rem_lines = [l for l in lines if l.startswith("-") and not l.startswith("---")]
    assert add_lines
    assert rem_lines


# ── has_changes ───────────────────────────────────────────────────────────────

def test_has_changes_detects_difference():
    assert has_changes(ORIGINAL, CORRECTED) is True


def test_has_changes_identical():
    assert has_changes(ORIGINAL, ORIGINAL) is False


def test_has_changes_ignores_trailing_whitespace():
    a = "def foo():\n    pass\n"
    b = "def foo():\n    pass"  # no trailing newline
    assert has_changes(a, b) is False
