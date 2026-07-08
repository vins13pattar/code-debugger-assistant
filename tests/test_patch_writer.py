"""Tests for app.core.patch_writer"""

import pytest
from pathlib import Path

from app.core.patch_writer import overwrite_file, save_corrected_copy


ORIGINAL_CODE = "def add(a, b)\n    return a + b\n"
CORRECTED_CODE = "def add(a, b):\n    return a + b\n"


# ── overwrite_file ────────────────────────────────────────────────────────────

def test_overwrite_file_success(tmp_path):
    src = tmp_path / "buggy.py"
    src.write_text(ORIGINAL_CODE)

    success, msg = overwrite_file(src, CORRECTED_CODE, create_backup=False)

    assert success is True
    assert src.read_text() == CORRECTED_CODE
    assert "updated" in msg.lower()


def test_overwrite_file_creates_backup(tmp_path):
    src = tmp_path / "script.py"
    src.write_text(ORIGINAL_CODE)

    success, msg = overwrite_file(src, CORRECTED_CODE, create_backup=True)

    assert success is True
    backup = tmp_path / "script.py.bak"
    assert backup.exists()
    assert backup.read_text() == ORIGINAL_CODE  # backup has OLD content
    assert src.read_text() == CORRECTED_CODE    # original now has new content


def test_overwrite_file_no_backup_option(tmp_path):
    src = tmp_path / "app.py"
    src.write_text(ORIGINAL_CODE)

    overwrite_file(src, CORRECTED_CODE, create_backup=False)

    backup = tmp_path / "app.py.bak"
    assert not backup.exists()


def test_overwrite_file_bad_path_returns_failure(tmp_path):
    fake_path = tmp_path / "nonexistent" / "file.py"
    success, msg = overwrite_file(fake_path, CORRECTED_CODE)
    assert success is False
    assert "failed" in msg.lower()


# ── save_corrected_copy ───────────────────────────────────────────────────────

def test_save_corrected_copy_creates_file(tmp_path):
    src = tmp_path / "buggy.py"
    src.write_text(ORIGINAL_CODE)

    success, msg = save_corrected_copy(src, CORRECTED_CODE)

    corrected = tmp_path / "buggy_corrected.py"
    assert success is True
    assert corrected.exists()
    assert corrected.read_text() == CORRECTED_CODE


def test_save_corrected_copy_does_not_touch_original(tmp_path):
    src = tmp_path / "main.js"
    src.write_text(ORIGINAL_CODE)

    save_corrected_copy(src, CORRECTED_CODE)

    assert src.read_text() == ORIGINAL_CODE


def test_save_corrected_copy_preserves_extension(tmp_path):
    src = tmp_path / "App.java"
    src.write_text(ORIGINAL_CODE)

    save_corrected_copy(src, CORRECTED_CODE)

    corrected = tmp_path / "App_corrected.java"
    assert corrected.exists()


def test_save_corrected_copy_bad_dir_returns_failure(tmp_path):
    fake_path = tmp_path / "no_such_dir" / "code.py"
    success, msg = save_corrected_copy(fake_path, CORRECTED_CODE)
    assert success is False
    assert "failed" in msg.lower()
