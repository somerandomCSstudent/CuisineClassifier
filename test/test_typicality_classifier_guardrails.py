from __future__ import annotations

from collections.abc import Iterable

import pytest

from cuisine_assistant.classification import TypicalityCuisineClassifier
from cuisine_assistant.domain.models import (
    Cuisine,
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    LinkedIngredient,
    MatchMethod,
)
from cuisine_assistant.domain.ports import (
    CuisineCatalog,
    CuisineTypicalityRepository,
)


class InMemoryCuisineCatalog(CuisineCatalog):
    """Provides one deterministic cuisine for classifier guardrail tests."""

    def __init__(self) -> None:
        self._cuisine = Cuisine(
            cuisine_id="test",
            name="Test cuisine",
            ontology_id="TestCuisine",
            cuisine_group="TestCuisineGroup",
        )

    def get_by_id(self, cuisine_id: str) -> Cuisine | None:
        """Returns the configured cuisine by canonical identifier."""
        return self._cuisine if cuisine_id == "test" else None

    def get_by_ontology_id(
        self,
        ontology_id: str,
    ) -> Cuisine | None:
        """Returns the configured cuisine by ontology identifier."""
        return (
            self._cuisine
            if ontology_id == "TestCuisine"
            else None
        )

    def list_all(self) -> tuple[Cuisine, ...]:
        """Returns the immutable cuisine collection."""
        return (self._cuisine,)


class InMemoryTypicalityRepository(
    CuisineTypicalityRepository
):
    """Provides fixed ingredient weights for classifier guardrail tests."""

    def __init__(
        self,
        weights: dict[tuple[str, str], float],
    ) -> None:
        self._weights = weights

    def get_weight(
        self,
        cuisine_id: str,
        ingredient_id: str,
    ) -> float:
        """Returns one configured cuisine-ingredient weight."""
        return self._weights.get(
            (cuisine_id, ingredient_id),
            0.0,
        )

    def get_typical_ingredient_ids(
        self,
        cuisine_id: str,
    ) -> tuple[str, ...]:
        """Returns ingredient identifiers with positive configured weights."""
        return tuple(
            ingredient_id
            for (
                candidate_cuisine_id,
                ingredient_id,
            ), weight in self._weights.items()
            if candidate_cuisine_id == cuisine_id
            and weight > 0.0
        )


def linked(
    ingredient_id: str,
    canonical_name: str | None = None,
) -> LinkedIngredient:
    """Creates one linked ingredient fixture."""
    name = canonical_name or ingredient_id.replace("_", " ")
    extracted = ExtractedIngredient(
        surface_form=name,
        normalized_text=name,
        start_char=0,
        end_char=len(name),
        matched_ingredient_id=ingredient_id,
        match_method=MatchMethod.EXACT,
        match_score=1.0,
        candidate_ids=(ingredient_id,),
    )
    ingredient = Ingredient(
        ingredient_id=ingredient_id,
        canonical_name=name,
        category=IngredientCategory.OTHER,
        ontology_id="".join(
            part.title()
            for part in ingredient_id.split("_")
        ),
    )
    return LinkedIngredient(
        extracted,
        ingredient,
        None,
    )


@pytest.mark.parametrize(
    "multiplier",
    (-0.01, 1.01),
)
def test_rejects_out_of_range_ubiquitous_multiplier(
    multiplier: float,
) -> None:
    """Verifies ubiquitous ingredient multipliers remain within bounds."""
    with pytest.raises(
        ValueError,
        match="multipliers must be between",
    ):
        TypicalityCuisineClassifier(
            InMemoryCuisineCatalog(),
            InMemoryTypicalityRepository({}),
            ubiquitous_multipliers={
                "garlic": multiplier,
            },
        )


def test_downweights_ubiquitous_ingredient_evidence() -> None:
    """Verifies common ingredients contribute less than distinctive ones."""
    classifier = TypicalityCuisineClassifier(
        InMemoryCuisineCatalog(),
        InMemoryTypicalityRepository(
            {
                ("test", "garlic"): 1.0,
                ("test", "paprika"): 1.0,
            }
        ),
        ubiquitous_multipliers={
            "garlic": 0.5,
        },
    )

    result = classifier.classify(
        (
            linked("garlic"),
            linked("paprika"),
        )
    )

    assert result.best_prediction is not None
    weights = {
        item.ingredient_id: item.weight
        for item in result.best_prediction.evidence
    }
    assert weights == {
        "garlic": 0.5,
        "paprika": 1.0,
    }


def test_excludes_normalized_preparation_terms() -> None:
    """Verifies hyphenated cooking methods cannot influence classification."""
    classifier = TypicalityCuisineClassifier(
        InMemoryCuisineCatalog(),
        InMemoryTypicalityRepository(
            {
                ("test", "stir_fried"): 1.0,
                ("test", "chicken"): 0.8,
            }
        ),
    )

    result = classifier.classify(
        (
            linked("stir-fried", "stir fried"),
            linked("chicken"),
        )
    )

    assert result.best_prediction is not None
    assert tuple(
        item.ingredient_id
        for item in result.best_prediction.evidence
    ) == ("chicken",)
