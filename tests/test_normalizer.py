"""Tests for extension normalization behavior."""

from __future__ import annotations

import pytest

from riscv_explorer.normalizer import ExtensionNormalizer, to_display_case


def test_normalize_opcode_prefix_and_width() -> None:
    """Checks opcode prefix stripping and width extraction."""
    norm = ExtensionNormalizer().normalize("rv64_zba")
    assert norm.normalized == "zba"
    assert norm.width == 64
    assert norm.tokens == ["zba"]


def test_normalize_width_variants() -> None:
    """Covers width extraction for rv32 and rv128 prefixes."""
    n32 = ExtensionNormalizer().normalize("rv32_zbb")
    n128 = ExtensionNormalizer().normalize("rv128_zbb")
    assert n32.width == 32
    assert n128.width == 128


def test_alias_expansion_for_g() -> None:
    """Verifies G alias expansion rules."""
    normalizer = ExtensionNormalizer()
    expanded = normalizer.canonicalize("G")
    assert {"i", "m", "a", "f", "d", "zicsr", "zifencei"} <= expanded


def test_implied_expansion_chain() -> None:
    """Verifies transitive implication expansion."""
    normalizer = ExtensionNormalizer()
    expanded = normalizer.canonicalize("D", include_implied=True)
    assert "d" in expanded
    assert "f" in expanded
    assert "zicsr" in expanded


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("zba", "Zba"),
        ("a", "A"),
        ("smstateen", "Smstateen"),
        ("xcustom", "Xcustom"),
        ("abc", "ABC"),
    ],
)
def test_display_case(value: str, expected: str) -> None:
    """Checks canonical display formatting."""
    assert to_display_case(value) == expected


def test_empty_normalization_raises() -> None:
    """Ensures empty tokens are rejected."""
    with pytest.raises(ValueError):
        ExtensionNormalizer().normalize("   ")
