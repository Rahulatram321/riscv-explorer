"""Tests for extension overlap graph generation."""

from __future__ import annotations

from pathlib import Path
import shutil
import uuid

import networkx as nx
import pytest

import riscv_explorer.graph as graph_module
from riscv_explorer.graph import build_overlap_graph, compute_graph_stats, render_ascii_graph, save_graph_png
from riscv_explorer.parser import InstructionRecord, load_instruction_dict, parse_instruction_records


def _fixture_instr_path() -> Path:
    """Returns sample instruction fixture path.

    Returns:
        Full path.
    """
    return Path(__file__).parent / "fixtures" / "sample_instr_dict.json"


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


def test_graph_construction_and_stats() -> None:
    """Verifies graph nodes, edges, and computed statistics."""
    records = parse_instruction_records(load_instruction_dict(_fixture_instr_path()))
    graph = build_overlap_graph(records)
    stats = compute_graph_stats(graph)
    assert stats.nodes > 0
    assert stats.edges > 0
    assert stats.communities > 0

    ascii_view = render_ascii_graph(graph)
    assert "EXTENSION OVERLAP GRAPH" in ascii_view
    assert "Zba" in ascii_view or "ZMMUL" in ascii_view.upper()


def test_graph_png_output() -> None:
    """Ensures PNG output is generated successfully."""
    records = parse_instruction_records(load_instruction_dict(_fixture_instr_path()))
    graph = build_overlap_graph(records)
    runtime = _runtime_dir()
    try:
        output = save_graph_png(graph, runtime / "graph.png")
        assert output.exists()
        assert output.suffix.lower() == ".png"
    finally:
        shutil.rmtree(runtime, ignore_errors=True)


def test_graph_edge_weight_increments_on_repeated_overlap() -> None:
    """Ensures duplicate pair overlaps increase edge weight."""
    records = [
        InstructionRecord("a", "A", None, None, None, ["rv_zba", "rv_zbb"]),
        InstructionRecord("b", "B", None, None, None, ["rv_zba", "rv_zbb"]),
    ]
    graph = build_overlap_graph(records)
    assert graph["zba"]["zbb"]["weight"] == 2


def test_compute_graph_stats_for_singleton_graph() -> None:
    """Covers zero-density branch for single-node graphs."""
    graph = nx.Graph()
    graph.add_node("zba")
    stats = compute_graph_stats(graph)
    assert stats.nodes == 1
    assert stats.density == 0.0
    assert stats.average_clustering == 0.0


def test_graph_dependency_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    """Covers runtime errors when optional deps are unavailable."""
    monkeypatch.setattr(graph_module, "nx", None)
    with pytest.raises(RuntimeError):
        graph_module.build_overlap_graph([])


def test_save_graph_png_requires_matplotlib(monkeypatch: pytest.MonkeyPatch) -> None:
    """Covers PNG failure path when matplotlib is absent."""
    records = [InstructionRecord("a", "A", None, None, None, ["rv_zba"])]
    graph = build_overlap_graph(records)
    monkeypatch.setattr(graph_module, "plt", None)
    with pytest.raises(RuntimeError):
        graph_module.save_graph_png(graph, Path("dummy.png"))
