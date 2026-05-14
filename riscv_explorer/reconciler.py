"""Tier-2 reconciliation engine for extension tag cross-referencing."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .normalizer import ExtensionNormalizer, to_display_case


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class MatchRecord:
    """Represents one matched extension pair."""

    source: str
    target: str
    confidence: float
    reason: str


@dataclass(frozen=True)
class UnmatchedRecord:
    """Represents one unmatched extension with explanation."""

    item: str
    reason: str


@dataclass(frozen=True)
class TagMapping:
    """Represents opcode-to-catalog mapping output."""

    opcode_tag: str
    catalog_id: str | None
    confidence: float
    reason: str


@dataclass(frozen=True)
class ReconciliationReport:
    """Container for reconciliation output."""

    matched: List[MatchRecord]
    json_only: List[UnmatchedRecord]
    manual_only: List[UnmatchedRecord]
    total_source: int
    total_manual: int

    def to_dict(self) -> Dict[str, object]:
        """Converts report into JSON-serializable dictionary.

        Returns:
            Dictionary representation of report contents.
        """
        return {
            "summary": {
                "matched": len(self.matched),
                "json_only": len(self.json_only),
                "manual_only": len(self.manual_only),
                "total_source": self.total_source,
                "total_manual": self.total_manual,
            },
            "matched": [
                {
                    "source": record.source,
                    "target": record.target,
                    "confidence": record.confidence,
                    "reason": record.reason,
                }
                for record in self.matched
            ],
            "json_only": [{"item": record.item, "reason": record.reason} for record in self.json_only],
            "manual_only": [{"item": record.item, "reason": record.reason} for record in self.manual_only],
        }


def levenshtein_distance(a: str, b: str) -> int:
    """Computes Levenshtein distance between two strings.

    Args:
        a: String A.
        b: String B.

    Returns:
        Edit distance.
    """
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _fuzzy_confidence(source: str, candidate: str) -> float:
    """Computes fuzzy confidence score in [0.0, 1.0].

    Args:
        source: Source string.
        candidate: Candidate string.

    Returns:
        Confidence value.
    """
    distance = levenshtein_distance(source, candidate)
    denominator = max(len(source), len(candidate), 1)
    similarity = 1.0 - (distance / denominator)
    if similarity < 0.6:
        return 0.0
    return min(0.9, 0.7 + (0.2 * similarity))


class ReconciliationEngine:
    """Cross-references and reconciles extension names across datasets."""

    def __init__(self, normalizer: ExtensionNormalizer | None = None) -> None:
        """Initializes reconciliation engine.

        Args:
            normalizer: Optional custom normalizer implementation.
        """
        self._normalizer = normalizer or ExtensionNormalizer()

    def map_opcode_to_catalog(
        self,
        opcode_tags: Iterable[str],
        catalog_ids: Iterable[str],
    ) -> List[TagMapping]:
        """Maps opcode tags to catalog extension IDs with confidence.

        Args:
            opcode_tags: Extension tags from instruction dictionary.
            catalog_ids: Catalog extension IDs from landscape data.

        Returns:
            Mapping list for each opcode tag.
        """
        catalog_map: Dict[str, str] = {}
        for cid in catalog_ids:
            for token in self._normalizer.canonicalize(cid):
                catalog_map[token] = cid

        output: List[TagMapping] = []
        for tag in sorted(set(opcode_tags)):
            canonical = sorted(self._normalizer.canonicalize(tag))
            mapped_id: str | None = None
            confidence = 0.0
            reason = "no match found"

            for token in canonical:
                if token in catalog_map:
                    mapped_id = catalog_map[token]
                    confidence = 0.95
                    reason = "normalized match"
                    break

            if mapped_id is None:
                best_candidate: Tuple[str, float] | None = None
                for token in canonical:
                    for norm_cid, cid in catalog_map.items():
                        fuzzy = _fuzzy_confidence(token, norm_cid)
                        if fuzzy > 0 and (best_candidate is None or fuzzy > best_candidate[1]):
                            best_candidate = (cid, fuzzy)
                if best_candidate is not None:
                    mapped_id = best_candidate[0]
                    confidence = best_candidate[1]
                    reason = "fuzzy match"

            output.append(TagMapping(opcode_tag=tag, catalog_id=mapped_id, confidence=confidence, reason=reason))
        return output

    def cross_reference(
        self,
        source_extensions: Iterable[str],
        manual_extensions: Iterable[str],
        discontinued: Optional[Set[str]] = None,
    ) -> ReconciliationReport:
        """Cross-references source extension tags against manual mentions.

        Args:
            source_extensions: Source extension tags (for example from JSON).
            manual_extensions: Normalized extension tokens from ISA manual.
            discontinued: Optional normalized discontinued-extension set.

        Returns:
            Reconciliation report with matches and unmatched sets.
        """
        discontinued = discontinued or set()
        manual_norm: Set[str] = {token.lower() for token in manual_extensions}
        matched: List[MatchRecord] = []
        json_only: List[UnmatchedRecord] = []
        matched_manual: Set[str] = set()

        for source in sorted(set(source_extensions)):
            canonical = sorted(self._normalizer.canonicalize(source))
            exact_hit = next((token for token in canonical if token in manual_norm), None)
            if exact_hit:
                matched.append(
                    MatchRecord(
                        source=source,
                        target=to_display_case(exact_hit),
                        confidence=0.95,
                        reason="normalized match",
                    )
                )
                matched_manual.add(exact_hit)
                continue

            best_match: Tuple[str, float] | None = None
            for token in canonical:
                for manual_token in manual_norm:
                    fuzzy = _fuzzy_confidence(token, manual_token)
                    if fuzzy > 0 and (best_match is None or fuzzy > best_match[1]):
                        best_match = (manual_token, fuzzy)

            if best_match is not None:
                matched.append(
                    MatchRecord(
                        source=source,
                        target=to_display_case(best_match[0]),
                        confidence=round(best_match[1], 3),
                        reason="fuzzy match",
                    )
                )
                matched_manual.add(best_match[0])
            else:
                normalized = canonical[0] if canonical else source.lower()
                if normalized.startswith("x"):
                    reason = "custom/vendor extension"
                elif normalized in discontinued:
                    reason = "discontinued extension"
                else:
                    reason = "not found in scanned ISA manual references"
                json_only.append(UnmatchedRecord(item=source, reason=reason))

        manual_only: List[UnmatchedRecord] = []
        for token in sorted(manual_norm - matched_manual):
            manual_only.append(
                UnmatchedRecord(
                    item=to_display_case(token),
                    reason="manual reference without source tag match",
                )
            )

        return ReconciliationReport(
            matched=matched,
            json_only=json_only,
            manual_only=manual_only,
            total_source=len(set(source_extensions)),
            total_manual=len(manual_norm),
        )
