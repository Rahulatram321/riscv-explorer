"""Tests module-level CLI entrypoint."""

from __future__ import annotations

import os
from pathlib import Path
import runpy
import subprocess
import sys

import pytest


def test_python_module_help_runs() -> None:
    """Ensures `python -m riscv_explorer --help` works."""
    project_root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["TMP"] = "C:\\tmp"
    env["TEMP"] = "C:\\tmp"
    completed = subprocess.run(
        [sys.executable, "-m", "riscv_explorer", "--help"],
        cwd=project_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    assert "--instr-dict" in completed.stdout


def test_module_entrypoint_calls_cli_main(monkeypatch: pytest.MonkeyPatch) -> None:
    """Executes __main__ path directly for coverage."""
    called = {"value": False}

    def _fake_main() -> None:
        called["value"] = True

    monkeypatch.setattr("riscv_explorer.cli.main", _fake_main)
    runpy.run_module("riscv_explorer.__main__", run_name="__main__")
    assert called["value"]
