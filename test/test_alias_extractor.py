from __future__ import annotations

from collections.abc import Iterable
from types import SimpleNamespace

import pytest

from cuisine_assistant.domain.ports import EntitySearch
from cuisine_assistant.nlp.alias_extractor import (
    AliasIngredientExtractor,
)
from cuisine_assistant.nlp.normalizer import (
    EnglishTextNormalizer,
)


class InMemorySearch(EntitySearch):
    """Provides aliases including preparation terms for extractor tests."""

    def __init__(self) -> None:
        self._values = {
            "fried": "fried",
            "stir fried": "stir_fried",
            "boiled": "boiled",
            "steamed": "steamed",
            "roasted": "roasted",
            "baked": "baked",
            "grilled": "grilled",
            "chicken": "chicken",
            "potato": "potato",
            "fish": "fish",
            "meat": "meat",
        }

    def known_terms(self) -> Iterable[str]:
        """Returns all deterministic aliases."""
        return tuple(self._values)

    def find(self, normalized_text: str):
        """Returns one lightweight exact-match candidate when known."""
        entity_id = self._values.get(normalized_text)

        if entity_id is None:
            return ()

        return (
            SimpleNamespace(
                entity_id=entity_id,
                method="exact",
                score=1.0,
            ),
        )


def create_extractor() -> AliasIngredientExtractor:
    """Creates the alias extractor with deterministic adapters."""
    return AliasIngredientExtractor(
        EnglishTextNormalizer(),
        InMemorySearch(),
    )


@pytest.mark.parametrize(
    ("text", "expected_ingredient_id"),
    (
        ("fried chicken", "chicken"),
        ("boiled potato", "potato"),
        ("steamed fish", "fish"),
        ("grilled meat", "meat"),
    ),
)
def test_excludes_preparation_terms_but_keeps_ingredients(
    text: str,
    expected_ingredient_id: str,
) -> None:
    """Verifies cooking methods cannot become ingredient entities."""
    results = create_extractor().extract(text)

    assert tuple(
        item.matched_ingredient_id
        for item in results
    ) == (expected_ingredient_id,)


def test_excludes_hyphenated_stir_fried_alias() -> None:
    """Verifies normalized hyphenated preparation aliases are excluded."""
    results = create_extractor().extract(
        "stir-fried chicken"
    )

    assert tuple(
        item.matched_ingredient_id
        for item in results
    ) == ("chicken",)
