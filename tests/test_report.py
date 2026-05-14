"""Tests for reporting utility helpers."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import uuid

from riscv_explorer.reconciler import MatchRecord, ReconciliationReport, UnmatchedRecord
from riscv_explorer.report import render_tier2_console, write_json_file, write_text_file


def _sample_reconciliation_report() -> ReconciliationReport:
    """Builds a minimal reconciliation report.

    Returns:
        Sample report object.
    """
    return ReconciliationReport(
        matched=[MatchRecord(source="rv_zba", target="Zba", confidence=0.95, reason="normalized match")],
        json_only=[UnmatchedRecord(item="rv_xfoo", reason="custom/vendor extension")],
        manual_only=[UnmatchedRecord(item="Ztso", reason="manual reference without source tag match")],
        total_source=2,
        total_manual=2,
    )


def test_render_tier2_console_sections() -> None:
    """Ensures tier2 renderer contains expected headings."""
    text = render_tier2_console(_sample_reconciliation_report())
    assert "TIER 2: ISA MANUAL CROSS-REFERENCE" in text
    assert "MATCHED EXTENSIONS" in text
    assert "IN JSON ONLY" in text


def _runtime_dir() -> Path:
    """Creates writable runtime directory under tests.

    Returns:
        Runtime directory.
    """
    root = Path(__file__).parent / "runtime_artifacts"
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"run_{uuid.uuid4().hex}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_write_json_and_text() -> None:
    """Validates file write helpers."""
    payload = {"a": 1, "b": [1, 2, 3]}
    runtime = _runtime_dir()
    try:
        json_path = write_json_file(payload, runtime / "out.json")
        text_path = write_text_file("hello", runtime / "out.txt")

        assert json_path.exists()
        assert text_path.exists()
        loaded = json.loads(json_path.read_text(encoding="utf-8"))
        assert loaded["a"] == 1
        assert text_path.read_text(encoding="utf-8") == "hello"
    finally:
        shutil.rmtree(runtime, ignore_errors=True)
