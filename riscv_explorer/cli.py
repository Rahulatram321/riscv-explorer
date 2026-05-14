"""Click-based command-line interface for RISC-V extension analysis."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Set

import click

from .coverage import build_coverage_report, flatten_catalog_extensions, render_coverage_markdown
from .graph import build_overlap_graph, compute_graph_stats, render_ascii_graph, save_graph_png
from .manual_scanner import ISAManualScanner
from .normalizer import ExtensionNormalizer
from .parser import (
    load_instruction_dict,
    parse_instruction_records,
    render_tier1_report,
    run_tier1_analysis,
)
from .reconciler import ReconciliationEngine
from .report import render_tier2_console, write_json_file, write_text_file


LOGGER = logging.getLogger(__name__)


def _configure_logging(level: str) -> None:
    """Configures global logging.

    Args:
        level: Logging level string.
    """
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def _collect_catalog_metadata(extensions_path: str | Path) -> Dict[str, Any]:
    """Extracts extension IDs and discontinued flags from catalog.

    Args:
        extensions_path: Catalog JSON path.

    Returns:
        Metadata dictionary.
    """
    normalizer = ExtensionNormalizer()
    ids: Set[str] = set()
    discontinued: Set[str] = set()
    for _, ext in flatten_catalog_extensions(extensions_path):
        ext_id = str(ext.get("id", "")).strip()
        if not ext_id:
            continue
        canonical = normalizer.canonicalize(ext_id)
        ids.update(canonical)
        if bool(ext.get("discontinued", 0)):
            discontinued.update(canonical)
    return {
        "normalized_ids": ids,
        "discontinued": discontinued,
    }


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option("--instr-dict", "instr_dict_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=True, help="Path to instr_dict.json.")
@click.option("--isa-manual", "isa_manual_path", type=click.Path(exists=True, file_okay=False, path_type=Path), required=False, help="Path to riscv-isa-manual/src directory.")
@click.option("--extensions", "extensions_path", type=click.Path(exists=True, dir_okay=False, path_type=Path), required=False, help="Path to riscv_extensions.json.")
@click.option("--tier1", is_flag=True, help="Run Tier-1 instruction parsing only.")
@click.option("--tier2", is_flag=True, help="Run Tier-2 manual cross-reference only.")
@click.option("--full-analysis", is_flag=True, help="Run Tier-1 + Tier-2 + Tier-3 analyses.")
@click.option("--graph-output", type=click.Path(dir_okay=False, path_type=Path), default=None, help="Output PNG for overlap graph.")
@click.option("--report", "report_output", type=click.Path(dir_okay=False, path_type=Path), default=None, help="Output Markdown report path.")
@click.option("--json-output", type=click.Path(dir_okay=False, path_type=Path), default=None, help="Output JSON report path.")
@click.option("--log-level", default="INFO", show_default=True, type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False))
def main(
    instr_dict_path: Path,
    isa_manual_path: Path | None,
    extensions_path: Path | None,
    tier1: bool,
    tier2: bool,
    full_analysis: bool,
    graph_output: Path | None,
    report_output: Path | None,
    json_output: Path | None,
    log_level: str,
) -> None:
    """Runs RISC-V extension analysis from CLI.

    Args:
        instr_dict_path: Path to instruction dictionary.
        isa_manual_path: Optional path to ISA manual source.
        extensions_path: Optional path to catalog JSON.
        tier1: Whether to run Tier-1 only.
        tier2: Whether to run Tier-2 only.
        full_analysis: Whether to run all tiers.
        graph_output: Optional graph PNG output path.
        report_output: Optional markdown output path.
        json_output: Optional JSON output path.
        log_level: Logging level.
    """
    _configure_logging(log_level)

    if not any([tier1, tier2, full_analysis]):
        raise click.UsageError("Specify at least one of --tier1, --tier2, or --full-analysis.")

    payload: Dict[str, Any] = {}

    if tier1 or full_analysis:
        tier1_result = run_tier1_analysis(instr_dict_path)
        click.echo(render_tier1_report(tier1_result))
        payload["tier1"] = {
            "grouped_counts": {tag: len(records) for tag, records in tier1_result.grouped.items()},
            "multi_extension_instructions": [
                {"instruction": rec.display_mnemonic, "extension_tags": rec.extension_tags}
                for rec in tier1_result.multi_extension
            ],
        }

    if tier2 or full_analysis:
        if isa_manual_path is None:
            raise click.UsageError("--isa-manual is required for Tier-2 analysis.")

        scanner = ISAManualScanner()
        scan = scanner.scan(isa_manual_path)
        instr_dict = load_instruction_dict(instr_dict_path)
        records = parse_instruction_records(instr_dict)
        source_tags = sorted({tag for rec in records for tag in rec.extension_tags})

        catalog_meta = {"discontinued": set(), "normalized_ids": set()}
        if extensions_path is not None:
            catalog_meta = _collect_catalog_metadata(extensions_path)

        engine = ReconciliationEngine()
        report = engine.cross_reference(
            source_extensions=source_tags,
            manual_extensions=scan.normalized_extensions,
            discontinued=set(catalog_meta["discontinued"]),
        )

        click.echo("")
        click.echo(render_tier2_console(report))

        payload["tier2"] = report.to_dict()
        payload["tier2"]["manual_profiles"] = sorted(scan.profiles)

        if extensions_path is not None:
            mappings = engine.map_opcode_to_catalog(source_tags, sorted(catalog_meta["normalized_ids"]))
            payload["tier2"]["catalog_mapping"] = [
                {
                    "opcode_tag": item.opcode_tag,
                    "catalog_id": item.catalog_id,
                    "confidence": item.confidence,
                    "reason": item.reason,
                }
                for item in mappings
            ]

    if full_analysis:
        if extensions_path is None:
            raise click.UsageError("--extensions is required for --full-analysis.")

        coverage = build_coverage_report(instr_dict_path, extensions_path)
        markdown = render_coverage_markdown(coverage)
        payload["coverage"] = {
            "summary": coverage.summary,
            "groups": [group.__dict__ for group in coverage.groups],
        }

        click.echo("")
        click.echo("Coverage summary:")
        click.echo(json.dumps(coverage.summary, indent=2))

        instr_dict = load_instruction_dict(instr_dict_path)
        records = parse_instruction_records(instr_dict)
        graph = build_overlap_graph(records)
        stats = compute_graph_stats(graph)
        payload["graph"] = {
            "stats": stats.__dict__,
            "ascii": render_ascii_graph(graph),
        }
        click.echo("")
        click.echo(payload["graph"]["ascii"])
        click.echo("")
        click.echo(f"Graph stats: {json.dumps(stats.__dict__, indent=2)}")

        if graph_output is not None:
            output_path = save_graph_png(graph, graph_output)
            click.echo(f"Graph PNG saved: {output_path}")

        if report_output is not None:
            report_path = write_text_file(markdown, report_output)
            click.echo(f"Coverage report saved: {report_path}")

    if json_output is not None:
        output_path = write_json_file(payload, json_output)
        click.echo(f"JSON results saved: {output_path}")
