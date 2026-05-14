"""Tests for CLI entrypoints and integration flow."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import uuid

from click.testing import CliRunner

from riscv_explorer.cli import _collect_catalog_metadata, main


def _fixture_instr_path() -> Path:
    """Returns instruction fixture path.

    Returns:
        Path to sample instruction fixture.
    """
    return Path(__file__).parent / "fixtures" / "sample_instr_dict.json"


def _fixture_manual_dir() -> Path:
    """Returns manual fixture directory.

    Returns:
        Path to sample manual directory.
    """
    return Path(__file__).parent / "fixtures" / "sample_asciidoc"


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


def test_cli_tier1_runs_successfully() -> None:
    """Checks Tier-1 execution path."""
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["--instr-dict", str(_fixture_instr_path()), "--tier1"],
        env={"TMP": "C:\\tmp", "TEMP": "C:\\tmp"},
    )
    assert result.exit_code == 0
    assert "TIER 1: INSTRUCTION SET PARSING SUMMARY" in result.output


def test_cli_tier2_requires_manual() -> None:
    """Ensures Tier-2 validates required ISA manual path."""
    runner = CliRunner()
    result = runner.invoke(main, ["--instr-dict", str(_fixture_instr_path()), "--tier2"])
    assert result.exit_code != 0
    assert "--isa-manual is required" in result.output


def test_cli_full_analysis_outputs_files() -> None:
    """Runs full analysis and checks generated artifacts."""
    runtime = _runtime_dir()
    try:
        catalog = {
            "z_bit": [{"id": "Zba", "name": "Zba", "instructions": {"SH1ADD": {}}}],
            "z_system": [{"id": "Zicsr", "name": "Zicsr", "instructions": {"CSRRW": {}}}],
        }
        catalog_path = runtime / "catalog.json"
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")

        graph_path = runtime / "graph.png"
        report_path = runtime / "coverage.md"
        json_path = runtime / "results.json"

        runner = CliRunner()
        result = runner.invoke(
            main,
            [
                "--instr-dict",
                str(_fixture_instr_path()),
                "--isa-manual",
                str(_fixture_manual_dir()),
                "--extensions",
                str(catalog_path),
                "--full-analysis",
                "--graph-output",
                str(graph_path),
                "--report",
                str(report_path),
                "--json-output",
                str(json_path),
            ],
            env={"TMP": "C:\\tmp", "TEMP": "C:\\tmp"},
        )
        assert result.exit_code == 0
        assert graph_path.exists()
        assert report_path.exists()
        assert json_path.exists()
    finally:
        shutil.rmtree(runtime, ignore_errors=True)


def test_cli_requires_at_least_one_tier_flag() -> None:
    """Ensures command fails when no tier/full-analysis option is selected."""
    runner = CliRunner()
    result = runner.invoke(main, ["--instr-dict", str(_fixture_instr_path())])
    assert result.exit_code != 0
    assert "Specify at least one of --tier1, --tier2, or --full-analysis." in result.output


def test_cli_full_analysis_requires_extensions_when_tier2_enabled() -> None:
    """Checks --full-analysis validation for missing --extensions."""
    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "--instr-dict",
            str(_fixture_instr_path()),
            "--isa-manual",
            str(_fixture_manual_dir()),
            "--full-analysis",
        ],
        env={"TMP": "C:\\tmp", "TEMP": "C:\\tmp"},
    )
    assert result.exit_code != 0
    assert "--extensions is required for --full-analysis." in result.output


def test_collect_catalog_metadata_filters_and_tracks_discontinued() -> None:
    """Covers metadata collection paths for empty IDs and discontinued flags."""
    runtime = _runtime_dir()
    try:
        catalog = {
            "z_system": [
                {"id": "", "name": "Skip Me"},
                {"id": "Zicsr", "name": "Zicsr", "discontinued": 1},
            ]
        }
        catalog_path = runtime / "catalog.json"
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        meta = _collect_catalog_metadata(catalog_path)
        assert "zicsr" in meta["normalized_ids"]
        assert "zicsr" in meta["discontinued"]
    finally:
        shutil.rmtree(runtime, ignore_errors=True)
