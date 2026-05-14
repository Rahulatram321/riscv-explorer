"""Normalization utilities for RISC-V extension names and tags.

This module centralizes naming normalization across:
- riscv-opcodes tags (for example: ``rv64_zba``)
- ISA-manual mentions (for example: ``Zba``)
- landscape catalog IDs (for example: ``Zba``)

The implementation is intentionally conservative: it normalizes known patterns,
expands well-defined aliases (notably ``G``), and preserves unknown tokens so
they can still be surfaced in reports.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Dict, List, Optional, Sequence, Set


OPCODE_PREFIX_RE = re.compile(r"^rv(?:32|64|128)?_", re.IGNORECASE)
TOKEN_SPLIT_RE = re.compile(r"[_\s,;/+]+")


@dataclass(frozen=True)
class NormalizedTag:
    """Represents normalized metadata for an extension tag.

    Attributes:
        original: Original extension string.
        normalized: Main normalized token (lowercase).
        width: Optional ISA width extracted from prefix (32, 64, 128).
        tokens: Normalized tokens extracted from composite forms.
    """

    original: str
    normalized: str
    width: Optional[int]
    tokens: List[str]


class ExtensionNormalizer:
    """Normalizer for RISC-V extension names across data sources."""

    def __init__(self) -> None:
        """Initializes normalizer with built-in alias/expansion rules."""
        self._aliases: Dict[str, List[str]] = {
            "g": ["i", "m", "a", "f", "d", "zicsr", "zifencei"],
            "cmo": ["zicbom", "zicboz", "zicbop"],
        }
        self._implied: Dict[str, List[str]] = {
            "m": ["zmmul"],
            "f": ["zicsr"],
            "d": ["f"],
            "v": ["d"],
        }

    @staticmethod
    def _extract_width(raw: str) -> Optional[int]:
        """Extracts ISA width prefix from an opcode-style tag.

        Args:
            raw: Input extension text.

        Returns:
            ISA width if present, otherwise ``None``.
        """
        lowered = raw.strip().lower()
        if lowered.startswith("rv32_"):
            return 32
        if lowered.startswith("rv64_"):
            return 64
        if lowered.startswith("rv128_"):
            return 128
        return None

    def normalize_token(self, token: str) -> str:
        """Normalizes a single extension token to lowercase canonical text.

        Args:
            token: Raw token text.

        Returns:
            Lowercase normalized token without ``rv*`` prefixes.
        """
        cleaned = OPCODE_PREFIX_RE.sub("", token.strip().lower())
        return cleaned.strip("_")

    def split_tokens(self, text: str) -> List[str]:
        """Splits possibly composite extension strings into normalized tokens.

        Args:
            text: Composite extension string.

        Returns:
            List of normalized tokens, preserving order and uniqueness.
        """
        normalized = self.normalize_token(text)
        parts = [p for p in TOKEN_SPLIT_RE.split(normalized) if p]
        dedup: List[str] = []
        seen: Set[str] = set()
        for part in parts:
            if part not in seen:
                dedup.append(part)
                seen.add(part)
        return dedup

    def normalize(self, raw: str) -> NormalizedTag:
        """Normalizes raw extension text into structured metadata.

        Args:
            raw: Raw extension value from input data.

        Returns:
            A ``NormalizedTag`` descriptor.

        Raises:
            ValueError: If ``raw`` is empty after trimming.
        """
        stripped = raw.strip()
        if not stripped:
            raise ValueError("Extension name cannot be empty.")

        width = self._extract_width(stripped)
        tokens = self.split_tokens(stripped)
        main = tokens[0] if tokens else self.normalize_token(stripped)
        return NormalizedTag(original=raw, normalized=main, width=width, tokens=tokens)

    def expand_aliases(self, normalized: str) -> List[str]:
        """Expands known alias extensions into constituent extensions.

        Args:
            normalized: Normalized token.

        Returns:
            Expanded token list, or ``[normalized]`` when no alias applies.
        """
        key = normalized.lower()
        return list(self._aliases.get(key, [key]))

    def expand_implications(self, normalized_tokens: Sequence[str]) -> Set[str]:
        """Expands implied extension relationships recursively.

        Example: ``D`` implies ``F``, and ``F`` implies ``Zicsr``.

        Args:
            normalized_tokens: Base normalized extensions.

        Returns:
            Expanded set including all implied extensions.
        """
        expanded: Set[str] = {t.lower() for t in normalized_tokens}
        queue: List[str] = list(expanded)
        while queue:
            current = queue.pop(0)
            for implied in self._implied.get(current, []):
                implied_l = implied.lower()
                if implied_l not in expanded:
                    expanded.add(implied_l)
                    queue.append(implied_l)
        return expanded

    def canonicalize(self, raw: str, include_implied: bool = False) -> Set[str]:
        """Canonicalizes extension text into normalized token set.

        Args:
            raw: Raw extension text.
            include_implied: Whether to include implied extension closures.

        Returns:
            Canonical normalized tokens.
        """
        normalized = self.normalize(raw)
        base_tokens: List[str] = []
        for token in normalized.tokens or [normalized.normalized]:
            base_tokens.extend(self.expand_aliases(token))

        dedup = set(base_tokens)
        if include_implied:
            return self.expand_implications(list(dedup))
        return dedup


def to_display_case(normalized: str) -> str:
    """Converts normalized token to display case.

    Args:
        normalized: Lowercase normalized extension token.

    Returns:
        Display-oriented extension string.
    """
    token = normalized.strip()
    if len(token) == 1:
        return token.upper()
    if token.startswith(("z", "s", "h", "m", "x")) and len(token) > 1:
        return token[0].upper() + token[1:]
    return token.upper()
