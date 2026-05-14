"""Report rendering and persistence helpers for analysis outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List

from .reconciler import ReconciliationReport


def render_tier2_console(report: ReconciliationReport) -> str:
    """Renders reconciliation output for terminal display.

    Args:
        report: Reconciliation report.

    Returns:
        Human-readable report text.
    """
    lines: List[str] = []
    lines.append("=" * 51)
    lines.append("TIER 2: ISA MANUAL CROSS-REFERENCE")
    lines.append("=" * 51)
    lines.append(f"MATCHED EXTENSIONS ({len(report.matched)})")
    for item in report.matched:
        lines.append(
            f"{item.source} <-> {item.target} (confidence: {item.confidence:.3f}, reason: {item.reason})"
        )
    lines.append("")
    lines.append(f"IN JSON ONLY ({len(report.json_only)})")
    for item in report.json_only:
        lines.append(f"{item.item} (reason: {item.reason})")
    lines.append("")
    lines.append(f"IN MANUAL ONLY ({len(report.manual_only)})")
    for item in report.manual_only:
        lines.append(f"{item.item} (reason: {item.reason})")
    lines.append("")
    summary = report.to_dict()["summary"]
    lines.append(
        "SUMMARY: "
        f"{summary['matched']} matched, "
        f"{summary['json_only']} in JSON only, "
        f"{summary['manual_only']} in manual only"
    )
    return "\n".join(lines)


def write_json_file(payload: Dict[str, Any], output_path: str | Path) -> Path:
    """Writes structured payload to JSON file.

    Args:
        payload: JSON-serializable payload.
        output_path: Destination path.

    Returns:
        Resolved destination path.

    Raises:
        OSError: If write fails.
    """
    destination = Path(output_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return destination


def write_text_file(text: str, output_path: str | Path) -> Path:
    """Writes plain text to file.

    Args:
        text: Text content.
        output_path: Destination path.

    Returns:
        Resolved destination path.

    Raises:
        OSError: If write fails.
    """
    destination = Path(output_path).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
    return destination
