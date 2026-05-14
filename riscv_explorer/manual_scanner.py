"""Tier-2 scanner for extracting extension references from AsciiDoc sources."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
import re
from typing import Dict, Iterable, List, Set

from .normalizer import ExtensionNormalizer


LOGGER = logging.getLogger(__name__)

CHAPTER_EXTENSION_RE = re.compile(r'^==+\s+"?([A-Z][A-Za-z0-9_]*)"?\s+Extension\b', re.IGNORECASE)
SECTION_RE = re.compile(r'^===+\s+"?([A-Z][A-Za-z0-9_]*)"?', re.IGNORECASE)
DEPENDENCY_RE = re.compile(r"\bdepends?\s+(?:upon|on)\s+(?:the\s+)?([A-Z][A-Za-z0-9_]*)", re.IGNORECASE)
INCLUDE_RE = re.compile(r"include::([a-z0-9_]+)\.adoc\[\]", re.IGNORECASE)
PROFILE_RE = re.compile(r"\bRVA(?:20|22|23|B23)\b", re.IGNORECASE)
SINGLE_LETTER_EXTENSIONS = {"i", "m", "a", "f", "d", "q", "c", "v", "h", "s", "u"}


@dataclass(frozen=True)
class ManualMention:
    """Represents one extension/profile mention in the manual."""

    token: str
    file: str
    line_number: int
    category: str
    weight: float


@dataclass(frozen=True)
class ManualScanResult:
    """Container for manual scan outputs."""

    mentions: List[ManualMention]
    normalized_extensions: Set[str]
    profiles: Set[str]


class ISAManualScanner:
    """Scans RISC-V ISA manual AsciiDoc files for extension signals."""

    def __init__(self, normalizer: ExtensionNormalizer | None = None) -> None:
        """Initializes the scanner.

        Args:
            normalizer: Optional extension normalizer. Created when omitted.
        """
        self._normalizer = normalizer or ExtensionNormalizer()

    @staticmethod
    def _is_extension_like(token: str) -> bool:
        """Checks whether a token looks like an extension name.

        Args:
            token: Raw captured token.

        Returns:
            True when token matches expected extension naming families.
        """
        value = token.strip().lower().strip('"')
        if not value:
            return False
        if value in SINGLE_LETTER_EXTENSIONS:
            return True
        if value.startswith("z") and len(value) > 1:
            return True
        if value.startswith("x") and len(value) > 1:
            return True
        if value.startswith(("sm", "ss", "sv", "sh", "sd")) and len(value) > 2:
            return True
        if value.startswith("h") and len(value) > 1 and value[1] in {"v", "s", "m", "d"}:
            return True
        return False

    def _extract_matches(self, file_path: Path, lines: Iterable[str]) -> List[ManualMention]:
        """Extracts mention records from file lines.

        Args:
            file_path: Source file path.
            lines: File content lines.

        Returns:
            Mention list.
        """
        mentions: List[ManualMention] = []
        for idx, line in enumerate(lines, start=1):
            for regex, category, weight in [
                (CHAPTER_EXTENSION_RE, "chapter_header", 1.0),
                (SECTION_RE, "section_header", 0.9),
                (DEPENDENCY_RE, "dependency_text", 0.8),
                (INCLUDE_RE, "include_directive", 0.85),
            ]:
                match = regex.search(line)
                if match:
                    token = match.group(1)
                    if self._is_extension_like(token):
                        mentions.append(
                            ManualMention(
                                token=token,
                                file=str(file_path),
                                line_number=idx,
                                category=category,
                                weight=weight,
                            )
                        )

            for profile_match in PROFILE_RE.finditer(line):
                token = profile_match.group(0).upper()
                mentions.append(
                    ManualMention(
                        token=token,
                        file=str(file_path),
                        line_number=idx,
                        category="profile_mention",
                        weight=0.7,
                    )
                )
        return mentions

    def scan(self, manual_src_dir: str | Path) -> ManualScanResult:
        """Scans a manual source directory recursively.

        Args:
            manual_src_dir: Path to ``riscv-isa-manual/src``.

        Returns:
            Structured scan result.

        Raises:
            FileNotFoundError: If directory does not exist.
            NotADirectoryError: If path is not a directory.
        """
        root = Path(manual_src_dir)
        if not root.exists():
            raise FileNotFoundError(f"ISA manual source directory not found: {root}")
        if not root.is_dir():
            raise NotADirectoryError(f"ISA manual source path is not a directory: {root}")

        mentions: List[ManualMention] = []
        failures: Dict[str, str] = {}
        for file_path in sorted(root.rglob("*.adoc")):
            try:
                content = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
                mentions.extend(self._extract_matches(file_path, content))
            except OSError as exc:
                failures[str(file_path)] = str(exc)
                LOGGER.warning("Failed to scan %s: %s", file_path, exc)

        normalized_extensions: Set[str] = set()
        profiles: Set[str] = set()
        for mention in mentions:
            if mention.category == "profile_mention":
                profiles.add(mention.token.upper())
                continue
            try:
                normalized_extensions.update(self._normalizer.canonicalize(mention.token))
            except ValueError:
                LOGGER.debug("Skipping empty mention token from %s:%d", mention.file, mention.line_number)

        if failures:
            LOGGER.warning("Manual scan completed with %d file read warnings.", len(failures))
        return ManualScanResult(
            mentions=mentions,
            normalized_extensions=normalized_extensions,
            profiles=profiles,
        )
