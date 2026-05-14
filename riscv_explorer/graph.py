"""Extension overlap graph construction and visualization."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Sequence, Set, Tuple

from .normalizer import ExtensionNormalizer, to_display_case
from .parser import InstructionRecord


LOGGER = logging.getLogger(__name__)

try:
    import networkx as nx
except ImportError as exc:  # pragma: no cover
    nx = None  # type: ignore[assignment]
    _NETWORKX_IMPORT_ERROR = exc
else:
    _NETWORKX_IMPORT_ERROR = None

try:
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
except ImportError as exc:  # pragma: no cover
    plt = None  # type: ignore[assignment]
    _MATPLOTLIB_IMPORT_ERROR = exc
else:
    _MATPLOTLIB_IMPORT_ERROR = None


@dataclass(frozen=True)
class GraphStats:
    """Graph statistics summary."""

    nodes: int
    edges: int
    density: float
    average_clustering: float
    communities: int


def _assert_graph_dependencies() -> None:
    """Ensures graph dependencies are available.

    Raises:
        RuntimeError: If required optional dependencies are missing.
    """
    if nx is None:
        raise RuntimeError("networkx is required for graph operations.") from _NETWORKX_IMPORT_ERROR


def build_overlap_graph(
    records: Sequence[InstructionRecord],
    normalizer: ExtensionNormalizer | None = None,
):
    """Builds undirected extension overlap graph.

    Nodes are normalized extension tags. Edge weight equals number of shared
    instructions (instructions tagged with both endpoints).

    Args:
        records: Parsed instruction records.
        normalizer: Optional extension normalizer.

    Returns:
        ``networkx.Graph`` instance.

    Raises:
        RuntimeError: If ``networkx`` is unavailable.
    """
    _assert_graph_dependencies()
    normalizer = normalizer or ExtensionNormalizer()
    graph = nx.Graph()

    for record in records:
        normalized_tags: Set[str] = set()
        for raw_tag in record.extension_tags:
            normalized_tags.update(normalizer.canonicalize(raw_tag))

        for tag in normalized_tags:
            graph.add_node(tag, label=to_display_case(tag))

        sorted_tags = sorted(normalized_tags)
        for idx, source in enumerate(sorted_tags):
            for target in sorted_tags[idx + 1 :]:
                if graph.has_edge(source, target):
                    graph[source][target]["weight"] += 1
                else:
                    graph.add_edge(source, target, weight=1)
    return graph


def compute_graph_stats(graph) -> GraphStats:
    """Computes core graph statistics.

    Args:
        graph: Overlap graph.

    Returns:
        Graph statistics.
    """
    _assert_graph_dependencies()
    node_count = graph.number_of_nodes()
    edge_count = graph.number_of_edges()
    density = float(nx.density(graph)) if node_count > 1 else 0.0
    clustering = float(nx.average_clustering(graph, weight="weight")) if node_count > 1 else 0.0
    communities = len(list(nx.connected_components(graph))) if node_count > 0 else 0
    return GraphStats(
        nodes=node_count,
        edges=edge_count,
        density=round(density, 5),
        average_clustering=round(clustering, 5),
        communities=communities,
    )


def render_ascii_graph(graph, max_edges_per_node: int = 8) -> str:
    """Renders graph into ASCII summary.

    Args:
        graph: Overlap graph.
        max_edges_per_node: Maximum edges shown per node for readability.

    Returns:
        Multi-line ASCII text.
    """
    _assert_graph_dependencies()
    lines: List[str] = []
    lines.append("EXTENSION OVERLAP GRAPH")
    lines.append("=" * 28)
    for node in sorted(graph.nodes()):
        neighbors = sorted(
            [(nbr, graph[node][nbr].get("weight", 1)) for nbr in graph.neighbors(node)],
            key=lambda item: (-item[1], item[0]),
        )
        if not neighbors:
            lines.append(f"- {to_display_case(node)}: (no overlaps)")
            continue
        compact = ", ".join(f"{to_display_case(n)}[{w}]" for n, w in neighbors[:max_edges_per_node])
        lines.append(f"- {to_display_case(node)}: {compact}")
    return "\n".join(lines)


def save_graph_png(graph, output_path: str | Path) -> Path:
    """Saves graph visualization as PNG.

    Args:
        graph: Overlap graph.
        output_path: Destination PNG path.

    Returns:
        Resolved output path.

    Raises:
        RuntimeError: If matplotlib/networkx is unavailable.
        OSError: If output cannot be written.
    """
    _assert_graph_dependencies()
    if plt is None:
        raise RuntimeError("matplotlib is required for PNG output.") from _MATPLOTLIB_IMPORT_ERROR

    destination = Path(output_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    positions = nx.spring_layout(graph, seed=42, weight="weight")
    labels = {node: to_display_case(node) for node in graph.nodes()}
    edge_widths = [0.5 + (graph[u][v].get("weight", 1) * 0.2) for u, v in graph.edges()]

    plt.figure(figsize=(14, 10))
    nx.draw_networkx_nodes(graph, positions, node_size=650, node_color="#7aa2f7")
    nx.draw_networkx_edges(graph, positions, width=edge_widths, alpha=0.7, edge_color="#8892b0")
    nx.draw_networkx_labels(graph, positions, labels=labels, font_size=8)
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(destination, dpi=200)
    plt.close()
    return destination
