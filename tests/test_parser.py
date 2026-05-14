"""Tests for Tier-1 instruction parser."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import uuid

import pytest

import riscv_explorer.parser as parser_module
from riscv_explorer.parser import (
    find_multi_extension_instructions,
    group_instructions_by_tag,
    InstructionRecord,
    load_instruction_dict,
    normalize_mnemonic_for_display,
    parse_instruction_records,
    render_tier1_report,
    run_tier1_analysis,
)


def _fixture_path(name: str) -> Path:
    """Builds fixture path.

    Args:
        name: Fixture filename.

    Returns:
        Absolute fixture path.
    """
    return Path(__file__).parent / "fixtures" / name


def _runtime_dir() -> Path:
    """Creates writable runtime directory under tests."""
    root = Path(__file__).parent / "runtime_artifacts"
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"run_{uuid.uuid4().hex}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_load_instruction_dict_success() -> None:
    """Validates successful fixture loading."""
    data = load_instruction_dict(_fixture_path("sample_instr_dict.json"))
    assert "sh1add" in data
    assert data["mul"]["extension"] == ["rv_m", "rv_zmmul"]


def test_mnemonic_normalization() -> None:
    """Checks mnemonic display normalization rules."""
    assert normalize_mnemonic_for_display("sc_w") == "SC.W"
    assert normalize_mnemonic_for_display("add.uw") == "ADD.UW"


def test_grouping_and_multi_extension_detection() -> None:
    """Verifies grouping and multi-extension discovery."""
    records = parse_instruction_records(load_instruction_dict(_fixture_path("sample_instr_dict.json")))
    grouped = run_tier1_analysis(_fixture_path("sample_instr_dict.json")).grouped
    assert "rv_zba" in grouped
    assert "rv64_zba" in grouped
    assert "__untagged__" in grouped

    multi = find_multi_extension_instructions(records)
    names = {item.display_mnemonic for item in multi}
    assert "MUL" in names
    assert "CBO.CLEAN" in names


def test_render_tier1_report_contains_sections() -> None:
    """Ensures rendered report has expected sections and rows."""
    result = run_tier1_analysis(_fixture_path("sample_instr_dict.json"))
    output = render_tier1_report(result)
    assert "TIER 1: INSTRUCTION SET PARSING SUMMARY" in output
    assert "MULTI-EXTENSION INSTRUCTIONS" in output
    assert "rv_zicsr" in output


def test_render_tier1_report_empty_multi_extension_branch() -> None:
    """Covers report branch when no multi-extension instructions exist."""
    record = InstructionRecord(
        key="foo",
        display_mnemonic="FOO",
        encoding=None,
        match=None,
        mask=None,
        extension_tags=["rv_zfoo"],
    )
    result = parser_module.Tier1Result(grouped=group_instructions_by_tag([record]), multi_extension=[])
    output = render_tier1_report(result)
    assert "None        | -" in output


def test_load_instruction_dict_error_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    """Validates malformed input and IO failure handling."""
    runtime = _runtime_dir()
    try:
        missing = runtime / "missing.json"
        with pytest.raises(FileNotFoundError):
            load_instruction_dict(missing)

        invalid_json = runtime / "invalid.json"
        invalid_json.write_text("{", encoding="utf-8")
        with pytest.raises(ValueError):
            load_instruction_dict(invalid_json)

        bad_root = runtime / "bad_root.json"
        bad_root.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
        with pytest.raises(ValueError):
            load_instruction_dict(bad_root)

        non_dict_payload = runtime / "non_dict_payload.json"
        non_dict_payload.write_text(json.dumps({"bad": 3}), encoding="utf-8")
        with pytest.raises(ValueError):
            load_instruction_dict(non_dict_payload)

        ext_not_list = runtime / "ext_not_list.json"
        ext_not_list.write_text(json.dumps({"bad": {"extension": "rv_zba"}}), encoding="utf-8")
        with pytest.raises(ValueError):
            load_instruction_dict(ext_not_list)

        ext_none = runtime / "ext_none.json"
        ext_none.write_text(json.dumps({"ok": {"extension": None}}), encoding="utf-8")
        loaded = load_instruction_dict(ext_none)
        assert loaded["ok"]["extension"] == []

        instr_path = runtime / "io_fail.json"
        instr_path.write_text(json.dumps({"ok": {"extension": []}}), encoding="utf-8")

        def _boom_read_text(*_args: object, **_kwargs: object) -> str:
            raise OSError("forced read error")

        monkeypatch.setattr(Path, "read_text", _boom_read_text)
        with pytest.raises(OSError):
            load_instruction_dict(instr_path)
    finally:
        shutil.rmtree(runtime, ignore_errors=True)
