"""Tests for ISA manual AsciiDoc scanner."""

from __future__ import annotations

from pathlib import Path
import shutil
import uuid

import pytest

from riscv_explorer.manual_scanner import ISAManualScanner, ManualMention


def _fixture_dir() -> Path:
    """Gets sample AsciiDoc fixture directory.

    Returns:
        Directory path.
    """
    return Path(__file__).parent / "fixtures" / "sample_asciidoc"


def _runtime_dir() -> Path:
    """Creates writable runtime directory under tests."""
    root = Path(__file__).parent / "runtime_artifacts"
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"run_{uuid.uuid4().hex}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_scan_extracts_extensions_and_profiles() -> None:
    """Verifies extension/profile extraction from sample docs."""
    scanner = ISAManualScanner()
    result = scanner.scan(_fixture_dir())
    assert "zba" in result.normalized_extensions
    assert "zve32x" in result.normalized_extensions
    assert "sstc" in result.normalized_extensions
    assert "RVA23" in result.profiles
    assert "RVA22" in result.profiles
    assert len(result.mentions) > 0


def test_scan_missing_directory_raises() -> None:
    """Ensures clear error on missing manual path."""
    scanner = ISAManualScanner()
    missing = _fixture_dir() / "does-not-exist"
    try:
        scanner.scan(missing)
        assert False, "Expected FileNotFoundError"
    except FileNotFoundError:
        assert True


def test_is_extension_like_filters_noise() -> None:
    """Checks extension-like token classifier."""
    assert ISAManualScanner._is_extension_like("Zba")
    assert ISAManualScanner._is_extension_like("Sstc")
    assert ISAManualScanner._is_extension_like("V")
    assert ISAManualScanner._is_extension_like("Xcustom")
    assert ISAManualScanner._is_extension_like("Hsv")
    assert not ISAManualScanner._is_extension_like("")
    assert not ISAManualScanner._is_extension_like("Vector")
    assert not ISAManualScanner._is_extension_like("missing_file")


def test_scan_not_directory_raises() -> None:
    """Ensures directory validation catches file paths."""
    scanner = ISAManualScanner()
    file_path = _fixture_dir() / "zba.adoc"
    with pytest.raises(NotADirectoryError):
        scanner.scan(file_path)


def test_scan_handles_failed_reads_and_bad_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verifies scanner tolerates read failures and bad mention tokens."""
    scanner = ISAManualScanner()
    runtime = _runtime_dir()
    try:
        (runtime / "ok.adoc").write_text('== "Zicsr" Extension\n', encoding="utf-8")
        (runtime / "broken.adoc").write_text('== "Sstc" Extension\n', encoding="utf-8")

        original_read_text = Path.read_text

        def _patched_read_text(path_obj: Path, *args: object, **kwargs: object) -> str:
            if path_obj.name == "broken.adoc":
                raise OSError("forced read failure")
            return original_read_text(path_obj, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", _patched_read_text)

        def _patched_extract(_file: Path, _lines: list[str]) -> list[ManualMention]:
            return [
                ManualMention(token="Zicsr", file="ok.adoc", line_number=1, category="chapter_header", weight=1.0),
                ManualMention(token="", file="ok.adoc", line_number=2, category="section_header", weight=0.9),
            ]

        monkeypatch.setattr(scanner, "_extract_matches", _patched_extract)
        result = scanner.scan(runtime)
        assert "zicsr" in result.normalized_extensions
    finally:
        shutil.rmtree(runtime, ignore_errors=True)
