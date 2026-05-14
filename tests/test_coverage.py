"""Tests for coverage and gap analysis."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import uuid

import pytest

from riscv_explorer.coverage import (
    STATUS_FULLY_MAPPED,
    STATUS_PARTIALLY_MAPPED,
    STATUS_UNMAPPED,
    build_coverage_report,
    flatten_catalog_extensions,
    render_coverage_markdown,
)


def _fixture_path(name: str) -> Path:
    """Returns fixture path.

    Args:
        name: Fixture filename.

    Returns:
        Full path.
    """
    return Path(__file__).parent / "fixtures" / name


def _runtime_dir() -> Path:
    """Creates writable runtime directory under tests.

    Returns:
        Runtime directory path.
    """
    root = Path(__file__).parent / "runtime_artifacts"
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"run_{uuid.uuid4().hex}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_flatten_catalog_supports_dict_and_list() -> None:
    """Validates catalog flattening for both known structures."""
    dict_catalog = {
        "z_bit": [{"id": "Zba", "name": "Zba", "instructions": {"SH1ADD": {}}}],
    }
    list_catalog = [
        {"group": "z_bit", "extensions": [{"id": "Zbb", "name": "Zbb", "instructions": {}}]},
    ]
    runtime = _runtime_dir()
    try:
        dict_path = runtime / "dict_catalog.json"
        list_path = runtime / "list_catalog.json"
        dict_path.write_text(json.dumps(dict_catalog), encoding="utf-8")
        list_path.write_text(json.dumps(list_catalog), encoding="utf-8")

        dict_flat = flatten_catalog_extensions(dict_path)
        list_flat = flatten_catalog_extensions(list_path)
        assert dict_flat[0][0] == "z_bit"
        assert list_flat[0][1]["id"] == "Zbb"
    finally:
        shutil.rmtree(runtime, ignore_errors=True)


def test_build_coverage_report_and_markdown() -> None:
    """Checks status classification and markdown rendering."""
    catalog = {
        "z_bit": [
            {"id": "Zba", "name": "Zba", "instructions": {"SH1ADD": {}}},
            {"id": "Zbb", "name": "Zbb", "instructions": {}},
        ],
        "z_system": [
            {"id": "Zicsr", "name": "Zicsr", "instructions": {"CSRRW": {}}},
        ],
    }
    runtime = _runtime_dir()
    try:
        catalog_path = runtime / "catalog.json"
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")

        report = build_coverage_report(_fixture_path("sample_instr_dict.json"), catalog_path)
        status_by_id = {item.id: item.status for item in report.extensions}
        assert status_by_id["Zba"] in {STATUS_FULLY_MAPPED, STATUS_PARTIALLY_MAPPED}
        assert status_by_id["Zbb"] == STATUS_UNMAPPED
        assert status_by_id["Zicsr"] in {STATUS_FULLY_MAPPED, STATUS_PARTIALLY_MAPPED}

        markdown = render_coverage_markdown(report)
        assert "RISC-V Extension Coverage Report" in markdown
        assert "| Group | Total | Fully Mapped |" in markdown
    finally:
        shutil.rmtree(runtime, ignore_errors=True)


def test_flatten_and_load_catalog_error_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exercises unsupported shapes and read/parse failures."""
    runtime = _runtime_dir()
    try:
        missing = runtime / "missing.json"
        with pytest.raises(FileNotFoundError):
            flatten_catalog_extensions(missing)

        invalid = runtime / "invalid.json"
        invalid.write_text("{", encoding="utf-8")
        with pytest.raises(ValueError):
            flatten_catalog_extensions(invalid)

        bad_shape = runtime / "bad_shape.json"
        bad_shape.write_text(json.dumps("oops"), encoding="utf-8")
        with pytest.raises(ValueError):
            flatten_catalog_extensions(bad_shape)

        mixed_dict = runtime / "mixed_dict.json"
        mixed_dict.write_text(
            json.dumps({"z_bit": [{"id": "Zba"}], "ignored": "not-a-list"}),
            encoding="utf-8",
        )
        flattened = flatten_catalog_extensions(mixed_dict)
        assert flattened[0][0] == "z_bit"

        mixed_list = runtime / "mixed_list.json"
        mixed_list.write_text(
            json.dumps(
                [
                    {"group": "z_sys", "extensions": [{"id": "Zicsr"}]},
                    {"group": "bad", "extensions": "nope"},
                    "not-an-object",
                ]
            ),
            encoding="utf-8",
        )
        flattened_list = flatten_catalog_extensions(mixed_list)
        assert flattened_list[0][0] == "z_sys"

        io_fail = runtime / "io_fail.json"
        io_fail.write_text(json.dumps({"z_bit": []}), encoding="utf-8")

        def _boom_read_text(*_args: object, **_kwargs: object) -> str:
            raise OSError("forced read failure")

        monkeypatch.setattr(Path, "read_text", _boom_read_text)
        with pytest.raises(OSError):
            flatten_catalog_extensions(io_fail)
    finally:
        shutil.rmtree(runtime, ignore_errors=True)


def test_build_coverage_skips_missing_ids_and_non_dict_instructions() -> None:
    """Covers extension skip and instruction-type fallback branches."""
    runtime = _runtime_dir()
    try:
        catalog = {
            "z_bit": [
                {"id": "", "name": "Missing ID", "instructions": {"A": {}}},
                {"id": "Zba", "name": "Zba", "instructions": []},
            ],
        }
        catalog_path = runtime / "catalog.json"
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")

        report = build_coverage_report(_fixture_path("sample_instr_dict.json"), catalog_path)
        by_id = {ext.id: ext for ext in report.extensions}
        assert "Zba" in by_id
        assert by_id["Zba"].instruction_count == 0
        assert by_id["Zba"].status == STATUS_UNMAPPED
    finally:
        shutil.rmtree(runtime, ignore_errors=True)
