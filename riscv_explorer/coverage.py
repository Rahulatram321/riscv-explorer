"""Coverage and gap analysis for RISC-V extension instruction mapping."""

from __future__ import annotations

from dataclasses import dataclass
import json
import logging
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Set, Tuple

from .normalizer import ExtensionNormalizer
from .parser import InstructionRecord, parse_instruction_records, load_instruction_dict


LOGGER = logging.getLogger(__name__)

STATUS_FULLY_MAPPED = "FULLY_MAPPED"
STATUS_PARTIALLY_MAPPED = "PARTIALLY_MAPPED"
STATUS_UNMAPPED = "UNMAPPED"


@dataclass(frozen=True)
class CatalogExtension:
    """Represents one extension entry from landscape catalog."""

    group: str
    id: str
    name: str
    discontinued: bool
    instruction_count: int
    status: str
    expected_instruction_count: int


@dataclass(frozen=True)
class GroupCoverage:
    """Aggregated coverage metrics per extension group."""

    group: str
    total: int
    fully_mapped: int
    partially_mapped: int
    unmapped: int


@dataclass(frozen=True)
class CoverageReport:
    """Overall coverage report with extension and group metrics."""

    extensions: List[CatalogExtension]
    groups: List[GroupCoverage]

    @property
    def summary(self) -> Dict[str, int]:
        """Returns aggregate totals by status.

        Returns:
            Dictionary containing global coverage counts.
        """
        full = sum(1 for ext in self.extensions if ext.status == STATUS_FULLY_MAPPED)
        partial = sum(1 for ext in self.extensions if ext.status == STATUS_PARTIALLY_MAPPED)
        unmapped = sum(1 for ext in self.extensions if ext.status == STATUS_UNMAPPED)
        return {
            "total_extensions": len(self.extensions),
            "fully_mapped": full,
            "partially_mapped": partial,
            "unmapped": unmapped,
        }


def _load_catalog_raw(catalog_path: str | Path) -> Any:
    """Loads raw catalog JSON.

    Args:
        catalog_path: Path to landscape catalog.

    Returns:
        Raw parsed JSON value.

    Raises:
        FileNotFoundError: If file is absent.
        ValueError: If JSON is malformed.
        OSError: If file read fails.
    """
    path = Path(catalog_path)
    if not path.exists():
        raise FileNotFoundError(f"Catalog file not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in catalog file: {path}") from exc
    except OSError as exc:
        raise OSError(f"Failed to read catalog file: {path}") from exc


def flatten_catalog_extensions(catalog_path: str | Path) -> List[Tuple[str, Mapping[str, Any]]]:
    """Flattens catalog JSON into ``(group, extension)`` tuples.

    Supports both known landscape formats:
    - Dict format: ``{group: [extensions...]}``
    - List format: ``[{group: 'x', extensions: [...]}, ...]``

    Args:
        catalog_path: Path to catalog JSON.

    Returns:
        Flattened extension entries.

    Raises:
        ValueError: If structure is unsupported.
    """
    raw = _load_catalog_raw(catalog_path)
    flattened: List[Tuple[str, Mapping[str, Any]]] = []

    if isinstance(raw, dict):
        for group, ext_list in raw.items():
            if not isinstance(ext_list, list):
                continue
            for ext in ext_list:
                if isinstance(ext, dict):
                    flattened.append((str(group), ext))
        return flattened

    if isinstance(raw, list):
        for block in raw:
            if not isinstance(block, dict):
                continue
            group = str(block.get("group", "unknown"))
            ext_list = block.get("extensions", [])
            if not isinstance(ext_list, list):
                continue
            for ext in ext_list:
                if isinstance(ext, dict):
                    flattened.append((group, ext))
        return flattened

    raise ValueError("Unsupported catalog JSON structure.")


def _count_expected_by_extension(
    records: Sequence[InstructionRecord],
    normalizer: ExtensionNormalizer,
) -> Dict[str, Set[str]]:
    """Builds expected mnemonic membership by normalized extension.

    Args:
        records: Parsed instruction records.
        normalizer: Extension normalizer instance.

    Returns:
        Mapping from normalized extension token to mnemonic set.
    """
    expected: Dict[str, Set[str]] = {}
    for record in records:
        tags = record.extension_tags or []
        for tag in tags:
            canonical = normalizer.canonicalize(tag, include_implied=False)
            for token in canonical:
                expected.setdefault(token, set()).add(record.display_mnemonic)
    return expected


def _classify_status(actual_count: int, expected_count: int) -> str:
    """Classifies coverage status from counts.

    Args:
        actual_count: Number of populated instructions in catalog.
        expected_count: Number of expected instructions from instruction dictionary.

    Returns:
        Coverage status string.
    """
    if actual_count <= 0:
        return STATUS_UNMAPPED
    if expected_count > 0 and actual_count < expected_count:
        return STATUS_PARTIALLY_MAPPED
    return STATUS_FULLY_MAPPED


def build_coverage_report(
    instr_dict_path: str | Path,
    catalog_path: str | Path,
    normalizer: ExtensionNormalizer | None = None,
) -> CoverageReport:
    """Builds coverage report across all catalog extensions.

    Args:
        instr_dict_path: Path to instruction dictionary.
        catalog_path: Path to extension catalog.
        normalizer: Optional extension normalizer.

    Returns:
        Computed coverage report.
    """
    normalizer = normalizer or ExtensionNormalizer()
    instr_dict = load_instruction_dict(instr_dict_path)
    records = parse_instruction_records(instr_dict)
    expected = _count_expected_by_extension(records, normalizer)

    extensions: List[CatalogExtension] = []
    for group, ext in flatten_catalog_extensions(catalog_path):
        ext_id = str(ext.get("id", "")).strip()
        if not ext_id:
            LOGGER.debug("Skipping extension with missing id in group=%s", group)
            continue
        normalized_ids = normalizer.canonicalize(ext_id)
        expected_count = 0
        for token in normalized_ids:
            expected_count = max(expected_count, len(expected.get(token, set())))
        instructions = ext.get("instructions", {})
        actual_count = len(instructions) if isinstance(instructions, dict) else 0
        status = _classify_status(actual_count, expected_count)
        extensions.append(
            CatalogExtension(
                group=group,
                id=ext_id,
                name=str(ext.get("name", ext_id)),
                discontinued=bool(ext.get("discontinued", 0)),
                instruction_count=actual_count,
                status=status,
                expected_instruction_count=expected_count,
            )
        )

    groups: List[GroupCoverage] = []
    grouped: Dict[str, List[CatalogExtension]] = {}
    for ext in extensions:
        grouped.setdefault(ext.group, []).append(ext)

    for group, members in sorted(grouped.items(), key=lambda kv: kv[0]):
        groups.append(
            GroupCoverage(
                group=group,
                total=len(members),
                fully_mapped=sum(1 for item in members if item.status == STATUS_FULLY_MAPPED),
                partially_mapped=sum(1 for item in members if item.status == STATUS_PARTIALLY_MAPPED),
                unmapped=sum(1 for item in members if item.status == STATUS_UNMAPPED),
            )
        )

    return CoverageReport(extensions=sorted(extensions, key=lambda item: (item.group, item.id)), groups=groups)


def render_coverage_markdown(report: CoverageReport) -> str:
    """Renders coverage report as Markdown.

    Args:
        report: Coverage report object.

    Returns:
        Markdown report text.
    """
    summary = report.summary
    lines: List[str] = [
        "# RISC-V Extension Coverage Report",
        "",
        "## Summary",
        "",
        f"- Total extensions: **{summary['total_extensions']}**",
        f"- Fully mapped: **{summary['fully_mapped']}**",
        f"- Partially mapped: **{summary['partially_mapped']}**",
        f"- Unmapped: **{summary['unmapped']}**",
        "",
        "## Coverage by Group",
        "",
        "| Group | Total | Fully Mapped | Partially Mapped | Unmapped |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]

    for group in report.groups:
        lines.append(
            f"| {group.group} | {group.total} | {group.fully_mapped} | {group.partially_mapped} | {group.unmapped} |"
        )

    lines.extend(
        [
            "",
            "## Unmapped Extensions",
            "",
            "| Group | Extension | Status | Populated Instructions | Expected from instr_dict |",
            "| --- | --- | --- | ---: | ---: |",
        ]
    )
    for ext in report.extensions:
        if ext.status == STATUS_UNMAPPED:
            lines.append(
                f"| {ext.group} | {ext.id} | {ext.status} | {ext.instruction_count} | {ext.expected_instruction_count} |"
            )

    return "\n".join(lines)
