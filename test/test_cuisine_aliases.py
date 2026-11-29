from __future__ import annotations

from cuisine_assistant.importing.cuisine_aliases import (
    CuisineAliasGenerator,
)


def test_generates_searchable_forms_for_any_cuisine_label() -> None:
    """Verifies nationality aliases are derived without cuisine-specific code."""
    aliases = CuisineAliasGenerator().generate(
        "Swedish cuisine"
    )

    assert aliases == (
        "swedish cuisine",
        "swedish",
        "swedish food",
        "swedish dish",
        "swedish dishes",
    )


def test_supports_multiword_and_associated_cuisine_labels() -> None:
    """Verifies multiword labels and source aliases remain searchable."""
    aliases = CuisineAliasGenerator().generate(
        "Chinese Peruvian cuisine",
        additional_aliases=(
            "Chifa food",
            "Chinese-Peruvian",
        ),
    )

    assert "chinese peruvian" in aliases
    assert "chinese peruvian cuisine" in aliases
    assert "chifa" in aliases
    assert "chifa dishes" in aliases
    assert "chinese-peruvian" in aliases


def test_normalizes_case_whitespace_and_duplicate_aliases() -> None:
    """Verifies generated aliases are deterministic and duplicate-free."""
    aliases = CuisineAliasGenerator().generate(
        "  ITALIAN   CUISINE ",
        additional_aliases=(
            "Italian",
            "italian food",
            "ITALIAN",
        ),
    )

    assert aliases == (
        "italian cuisine",
        "italian",
        "italian food",
        "italian dish",
        "italian dishes",
    )


def test_ignores_empty_and_sentinel_aliases_supplied_by_caller() -> None:
    """Verifies empty source values cannot create invalid aliases."""
    aliases = CuisineAliasGenerator().generate(
        "Thai",
        additional_aliases=(
            "",
            "   ",
        ),
    )

    assert aliases == (
        "thai",
        "thai cuisine",
        "thai food",
        "thai dish",
        "thai dishes",
    )
