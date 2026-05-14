"""Tests for reconciliation engine behavior."""

from __future__ import annotations

from riscv_explorer.reconciler import ReconciliationEngine, levenshtein_distance


def test_levenshtein_distance_basic() -> None:
    """Validates basic edit-distance implementation."""
    assert levenshtein_distance("zba", "zba") == 0
    assert levenshtein_distance("zba", "zbb") == 1
    assert levenshtein_distance("zicsr", "zifencei") > 1
    assert levenshtein_distance("", "zba") == 3
    assert levenshtein_distance("zba", "") == 3


def test_cross_reference_matches_and_unmatched() -> None:
    """Checks normalized, fuzzy, and unmatched reporting."""
    engine = ReconciliationEngine()
    source = {"rv_zba", "rv_zicsr", "rv_xfoo", "rv_svinval_h"}
    manual = {"zba", "zicsr", "svinval", "sstc"}
    report = engine.cross_reference(source, manual, discontinued={"xold"})

    matched_sources = {item.source for item in report.matched}
    assert "rv_zba" in matched_sources
    assert "rv_zicsr" in matched_sources
    assert "rv_svinval_h" in matched_sources

    json_only = {item.item: item.reason for item in report.json_only}
    assert "rv_xfoo" in json_only
    assert "vendor" in json_only["rv_xfoo"]

    assert isinstance(report.to_dict(), dict)


def test_map_opcode_to_catalog() -> None:
    """Verifies opcode-to-catalog mapping output."""
    engine = ReconciliationEngine()
    mappings = engine.map_opcode_to_catalog(
        opcode_tags={"rv_zba", "rv64_zbb", "rv_unknown"},
        catalog_ids={"Zba", "Zbb", "Sstc"},
    )
    by_tag = {item.opcode_tag: item for item in mappings}
    assert by_tag["rv_zba"].catalog_id == "Zba"
    assert by_tag["rv64_zbb"].catalog_id == "Zbb"
    assert by_tag["rv_unknown"].catalog_id is None or by_tag["rv_unknown"].confidence <= 0.9


def test_reconciler_fuzzy_and_discontinued_paths() -> None:
    """Covers fuzzy matching and discontinued unmatched reasons."""
    engine = ReconciliationEngine()
    report = engine.cross_reference(
        source_extensions={"rv_zbp", "rv_old"},
        manual_extensions={"zba"},
        discontinued={"old"},
    )
    matched_sources = {item.source for item in report.matched}
    assert "rv_zbp" in matched_sources
    reason_by_item = {item.item: item.reason for item in report.json_only}
    assert reason_by_item["rv_old"] == "discontinued extension"

    mappings = engine.map_opcode_to_catalog(
        opcode_tags={"rv_zbp"},
        catalog_ids={"Zba"},
    )
    assert mappings[0].reason == "fuzzy match"
