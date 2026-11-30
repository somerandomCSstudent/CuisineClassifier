from __future__ import annotations

from collections.abc import Iterable, Mapping

from cuisine_assistant.domain.models import (
    ClassificationResult,
    Cuisine,
    CuisinePrediction,
    IngredientEvidence,
    LinkedIngredient,
)
from cuisine_assistant.domain.ports import (
    CuisineCatalog,
    CuisineClassifier,
    CuisineTypicalityRepository,
)


class TypicalityCuisineClassifier(CuisineClassifier):
    """Ranks cuisines by weighted typicality and coverage of linked ingredients."""

    DEFAULT_EXCLUDED_INGREDIENTS = frozenset(
        {
            "fried",
            "stir_fried",
            "boiled",
            "steamed",
            "roasted",
            "baked",
            "grilled",
            "raw",
            "cooked",
        }
    )
    DEFAULT_UBIQUITOUS_MULTIPLIERS = {
        "garlic": 0.5,
        "onion": 0.5,
        "onions": 0.5,
        "salt": 0.3,
        "pepper": 0.4,
        "water": 0.1,
    }

    def __init__(
        self,
        cuisine_catalog: CuisineCatalog,
        typicality_repository: CuisineTypicalityRepository,
        *,
        maximum_predictions: int = 3,
        minimum_score: float = 0.0,
        excluded_ingredients: Iterable[str] | None = None,
        ubiquitous_multipliers: Mapping[str, float] | None = None,
    ) -> None:
        if maximum_predictions < 1:
            raise ValueError("maximum_predictions must be at least 1")
        if not 0.0 <= minimum_score <= 1.0:
            raise ValueError("minimum_score must be between 0.0 and 1.0")

        self._cuisine_catalog = cuisine_catalog
        self._typicality_repository = typicality_repository
        self._maximum_predictions = maximum_predictions
        self._minimum_score = minimum_score
        excluded = (
            self.DEFAULT_EXCLUDED_INGREDIENTS
            if excluded_ingredients is None
            else excluded_ingredients
        )
        self._excluded_ingredients = frozenset(
            self._normalize_identifier(item)
            for item in excluded
            if item and item.strip()
        )
        configured_multipliers = (
            self.DEFAULT_UBIQUITOUS_MULTIPLIERS
            if ubiquitous_multipliers is None
            else ubiquitous_multipliers
        )
        self._ubiquitous_multipliers = {
            self._normalize_identifier(key): float(value)
            for key, value in configured_multipliers.items()
            if key and key.strip()
        }

        for ingredient_id, multiplier in (
            self._ubiquitous_multipliers.items()
        ):
            if not 0.0 <= multiplier <= 1.0:
                raise ValueError(
                    "ubiquitous ingredient multipliers must be between "
                    f"0.0 and 1.0: {ingredient_id}={multiplier}"
                )

    def classify(
        self,
        linked_ingredients: Iterable[LinkedIngredient],
    ) -> ClassificationResult:
        """Returns ranked cuisine predictions for linked catalog ingredients."""
        items = tuple(linked_ingredients)
        scored_ingredients = self._unique_catalog_ingredients(items)
        unmatched = self._unmatched_surface_forms(items)

        if not scored_ingredients:
            return ClassificationResult(
                unmatched_ingredients=unmatched
            )

        candidates: list[
            tuple[
                Cuisine,
                float,
                tuple[IngredientEvidence, ...],
            ]
        ] = []

        for cuisine in self._cuisine_catalog.list_all():
            score, evidence = self._score_cuisine(
                cuisine,
                scored_ingredients,
            )

            if score > self._minimum_score:
                candidates.append(
                    (cuisine, score, evidence)
                )

        candidates.sort(
            key=lambda item: (
                -item[1],
                item[0].cuisine_id,
            )
        )
        selected = candidates[: self._maximum_predictions]
        predictions = tuple(
            CuisinePrediction(
                cuisine=cuisine,
                score=min(max(score, 0.0), 1.0),
                rank=rank,
                evidence=evidence,
            )
            for rank, (cuisine, score, evidence) in enumerate(
                selected,
                start=1,
            )
        )
        return ClassificationResult(
            predictions=predictions,
            unmatched_ingredients=unmatched,
        )

    def _score_cuisine(
        self,
        cuisine: Cuisine,
        ingredients,
    ) -> tuple[
        float,
        tuple[IngredientEvidence, ...],
    ]:
        evidence: list[IngredientEvidence] = []
        total_weight = 0.0

        for ingredient in ingredients:
            raw_weight = self._typicality_repository.get_weight(
                cuisine.cuisine_id,
                ingredient.ingredient_id,
            )

            if raw_weight <= 0.0:
                continue

            normalized_id = self._normalize_identifier(
                ingredient.ingredient_id
            )
            normalized_name = self._normalize_identifier(
                ingredient.canonical_name
            )
            multiplier = self._ubiquitous_multipliers.get(
                normalized_id,
                self._ubiquitous_multipliers.get(
                    normalized_name,
                    1.0,
                ),
            )
            effective_weight = min(
                max(raw_weight * multiplier, 0.0),
                1.0,
            )
            total_weight += effective_weight
            evidence.append(
                IngredientEvidence(
                    ingredient_id=ingredient.ingredient_id,
                    ingredient_ontology_id=(
                        ingredient.ontology_id
                    ),
                    weight=effective_weight,
                    explanation=(
                        f"{ingredient.canonical_name} contributes "
                        f"{effective_weight:.2f} to {cuisine.name}."
                    ),
                )
            )

        if not evidence:
            return 0.0, ()

        average_weight = total_weight / len(ingredients)
        coverage = len(evidence) / len(ingredients)
        score = average_weight * (0.5 + 0.5 * coverage)
        evidence.sort(
            key=lambda item: (
                -item.weight,
                item.ingredient_id,
            )
        )
        return score, tuple(evidence)

    def _unique_catalog_ingredients(
        self,
        linked_ingredients: tuple[LinkedIngredient, ...],
    ):
        unique = {}

        for item in linked_ingredients:
            if item.ingredient is None:
                continue

            normalized_id = self._normalize_identifier(
                item.ingredient.ingredient_id
            )
            normalized_name = self._normalize_identifier(
                item.ingredient.canonical_name
            )

            if (
                normalized_id in self._excluded_ingredients
                or normalized_name in self._excluded_ingredients
            ):
                continue

            unique.setdefault(
                item.ingredient.ingredient_id,
                item.ingredient,
            )

        return tuple(unique.values())

    @staticmethod
    def _normalize_identifier(value: str) -> str:
        """Returns one stable underscore-separated lookup identifier."""
        return (
            value.strip()
            .casefold()
            .replace("-", "_")
            .replace(" ", "_")
        )

    @staticmethod
    def _unmatched_surface_forms(
        linked_ingredients: tuple[LinkedIngredient, ...],
    ) -> tuple[str, ...]:
        return tuple(
            item.extracted.surface_form
            for item in linked_ingredients
            if item.ingredient is None
        )
