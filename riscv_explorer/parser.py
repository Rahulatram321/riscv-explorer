"""Tier-1 instruction dictionary parsing and aggregation.

This module loads ``instr_dict.json`` and builds extension-centric views:
- Instructions grouped by extension tags
- Multi-extension instruction detection
- Human-readable summary table generation
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class InstructionRecord:
    """Represents a normalized instruction entry.

    Attributes:
        key: Raw instruction key from ``instr_dict.json``.
        display_mnemonic: Display mnemonic (uppercase with dot separators).
        encoding: Optional 32-bit encoding pattern.
        match: Optional match value (hex).
        mask: Optional mask value (hex).
        extension_tags: Extension tags assigned by source data.
    """

    key: str
    display_mnemonic: str
    encoding: str | None
    match: str | None
    mask: str | None
    extension_tags: List[str]


@dataclass(frozen=True)
class Tier1Result:
    """Container for Tier-1 parser outputs.

    Attributes:
        grouped: Map from extension tag to instruction records.
        multi_extension: Records belonging to multiple extension tags.
    """

    grouped: Dict[str, List[InstructionRecord]]
    multi_extension: List[InstructionRecord]


def normalize_mnemonic_for_display(mnemonic_key: str) -> str:
    """Converts instruction key naming to display mnemonic format.

    Example: ``sc_w`` -> ``SC.W``, ``add.uw`` -> ``ADD.UW``.

    Args:
        mnemonic_key: Key from ``instr_dict.json``.

    Returns:
        Display-ready mnemonic.
    """
    stripped = mnemonic_key.strip()
    if "." in stripped:
        return stripped.upper()
    return stripped.replace("_", ".").upper()


def _validate_instruction_payload(key: str, payload: Any) -> Dict[str, Any]:
    """Validates and normalizes instruction payload.

    Args:
        key: Instruction key.
        payload: JSON payload value.

    Returns:
        Normalized payload dictionary.

    Raises:
        ValueError: If instruction payload is malformed.
    """
    if not isinstance(payload, dict):
        raise ValueError(f"Instruction '{key}' must map to an object.")

    ext = payload.get("extension", [])
    if ext is None:
        ext = []
    if not isinstance(ext, list):
        raise ValueError(f"Instruction '{key}' has non-list extension field.")

    ext_list = [str(item).strip() for item in ext if str(item).strip()]
    return {
        "encoding": payload.get("encoding"),
        "match": payload.get("match"),
        "mask": payload.get("mask"),
        "extension": ext_list,
    }


def load_instruction_dict(instr_dict_path: str | Path) -> Dict[str, Dict[str, Any]]:
    """Loads and validates ``instr_dict.json``.

    Args:
        instr_dict_path: Path to instruction dictionary JSON.

    Returns:
        Dictionary keyed by instruction mnemonic key.

    Raises:
        FileNotFoundError: If file does not exist.
        ValueError: If JSON shape is invalid.
        OSError: If file cannot be read.
    """
    path = Path(instr_dict_path)
    if not path.exists():
        raise FileNotFoundError(f"Instruction dictionary not found: {path}")

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in instruction dictionary: {path}") from exc
    except OSError as exc:
        raise OSError(f"Failed to read instruction dictionary: {path}") from exc

    if not isinstance(raw, dict):
        raise ValueError("Instruction dictionary root must be an object.")

    normalized: Dict[str, Dict[str, Any]] = {}
    for key, payload in raw.items():
        normalized[str(key)] = _validate_instruction_payload(str(key), payload)
    return normalized


def parse_instruction_records(instr_dict: Mapping[str, Mapping[str, Any]]) -> List[InstructionRecord]:
    """Parses raw instruction dictionary into typed records.

    Args:
        instr_dict: Validated instruction dictionary.

    Returns:
        List of parsed ``InstructionRecord`` items.
    """
    records: List[InstructionRecord] = []
    for key, payload in instr_dict.items():
        tags = [str(tag) for tag in payload.get("extension", [])]
        record = InstructionRecord(
            key=key,
            display_mnemonic=normalize_mnemonic_for_display(key),
            encoding=payload.get("encoding"),
            match=payload.get("match"),
            mask=payload.get("mask"),
            extension_tags=tags,
        )
        records.append(record)
    return records


def group_instructions_by_tag(records: Sequence[InstructionRecord]) -> Dict[str, List[InstructionRecord]]:
    """Groups instructions by extension tag.

    Args:
        records: Parsed instruction records.

    Returns:
        Extension tag to instruction list mapping.
    """
    grouped: Dict[str, List[InstructionRecord]] = {}
    for record in records:
        tags = record.extension_tags or ["__untagged__"]
        for tag in tags:
            grouped.setdefault(tag, []).append(record)

    for tag in grouped:
        grouped[tag].sort(key=lambda rec: rec.display_mnemonic)
    return dict(sorted(grouped.items(), key=lambda kv: kv[0]))


def find_multi_extension_instructions(records: Sequence[InstructionRecord]) -> List[InstructionRecord]:
    """Finds instructions that belong to more than one extension tag.

    Args:
        records: Parsed instruction records.

    Returns:
        Sorted list of multi-extension instructions.
    """
    output: List[InstructionRecord] = []
    for record in records:
        unique_tags = {tag.lower() for tag in record.extension_tags}
        if len(unique_tags) > 1:
            output.append(record)
    output.sort(key=lambda rec: rec.display_mnemonic)
    return output


def run_tier1_analysis(instr_dict_path: str | Path) -> Tier1Result:
    """Runs the complete Tier-1 parsing pipeline.

    Args:
        instr_dict_path: Path to instruction dictionary JSON.

    Returns:
        Tier-1 analysis result bundle.
    """
    LOGGER.info("Running Tier-1 analysis with instr_dict=%s", instr_dict_path)
    instr_dict = load_instruction_dict(instr_dict_path)
    records = parse_instruction_records(instr_dict)
    grouped = group_instructions_by_tag(records)
    multi_extension = find_multi_extension_instructions(records)
    return Tier1Result(grouped=grouped, multi_extension=multi_extension)


def render_tier1_report(result: Tier1Result) -> str:
    """Renders Tier-1 results into a terminal-friendly text report.

    Args:
        result: Tier-1 output.

    Returns:
        Formatted report text.
    """
    lines: List[str] = []
    lines.append("=" * 51)
    lines.append("TIER 1: INSTRUCTION SET PARSING SUMMARY")
    lines.append("=" * 51)
    lines.append("Extension Tag | Instructions | Example Mnemonic")
    for tag, records in result.grouped.items():
        example = records[0].display_mnemonic if records else "-"
        lines.append(f"{tag:<18}| {len(records):<12}| {example}")

    lines.append("")
    lines.append("=" * 51)
    lines.append("MULTI-EXTENSION INSTRUCTIONS")
    lines.append("=" * 51)
    lines.append("Instruction | Belongs To")
    if not result.multi_extension:
        lines.append("None        | -")
    else:
        for record in result.multi_extension:
            lines.append(f"{record.display_mnemonic:<11}| {', '.join(record.extension_tags)}")
    return "\n".join(lines)
