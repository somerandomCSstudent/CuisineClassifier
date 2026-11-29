from __future__ import annotations

from collections.abc import Iterable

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
            "stir-fried",
            "boiled",
            "steamed",
            "roasted",
            "baked",
            "grilled",
            "raw",
            "cooked",
        }
    )
    DEFAULT_UBIQUITOUS_PENALTY_WEIGHTS = {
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
        ubiquitous_multipliers: dict[str, float] | None = None,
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
            item.strip().lower().replace("-", "_")
            for item in excluded
            if item and item.strip()
        )
        self._ubiquitous_multipliers = (
            dict(self.DEFAULT_UBIQUITOUS_PENALTY_WEIGHTS)
            if ubiquitous_multipliers is None
            else {
                key.strip().lower().replace("-", "_"): float(val)
                for key, val in ubiquitous_multipliers.items()
            }
        )

    def classify(
        self,
        linked_ingredients: Iterable[LinkedIngredient],
    ) -> ClassificationResult:
        items = tuple(linked_ingredients)
        scored_ingredients = self._unique_catalog_ingredients(items)
        unmatched = self._unmatched_surface_forms(items)
        if not scored_ingredients:
            return ClassificationResult(unmatched_ingredients=unmatched)

        candidates: list[tuple[Cuisine, float, tuple[IngredientEvidence, ...]]] = []
        for cuisine in self._cuisine_catalog.list_all():
            score, evidence = self._score_cuisine(cuisine, scored_ingredients)
            if score > self._minimum_score:
                candidates.append((cuisine, score, evidence))

        candidates.sort(key=lambda item: (-item[1], item[0].cuisine_id))
        selected = candidates[: self._maximum_predictions]
        predictions = tuple(
            CuisinePrediction(
                cuisine=cuisine,
                score=min(max(score, 0.0), 1.0),
                rank=rank,
                evidence=evidence,
            )
            for rank, (cuisine, score, evidence) in enumerate(selected, start=1)
        )
        return ClassificationResult(
            predictions=predictions,
            unmatched_ingredients=unmatched,
        )

    def _score_cuisine(
        self,
        cuisine: Cuisine,
        ingredients,
    ) -> tuple[float, tuple[IngredientEvidence, ...]]:
        evidence: list[IngredientEvidence] = []
        total_weight = 0.0

        for ingredient in ingredients:
            raw_weight = self._typicality_repository.get_weight(
                cuisine.cuisine_id,
                ingredient.ingredient_id,
            )
            if raw_weight <= 0.0:
                continue

            norm_id = ingredient.ingredient_id.strip().lower().replace("-", "_")
            norm_name = ingredient.canonical_name.strip().lower().replace("-", "_")
            multiplier = self._ubiquitous_multipliers.get(
                norm_id,
                self._ubiquitous_multipliers.get(norm_name, 1.0),
            )
            effective_weight = min(max(raw_weight * multiplier, 0.0), 1.0)
            total_weight += effective_weight
            evidence.append(
                IngredientEvidence(
                    ingredient_id=ingredient.ingredient_id,
                    ingredient_ontology_id=ingredient.ontology_id,
                    weight=effective_weight,
                    explanation=(
                        f"{ingredient.canonical_name} contributes {effective_weight:.2f} "
                        f"to {cuisine.name}."
                    ),
                )
            )

        if not evidence:
            return 0.0, ()

        avg_weight = total_weight / len(ingredients)
        coverage = len(evidence) / len(ingredients)
        score = avg_weight * (0.5 + 0.5 * coverage)
        evidence.sort(key=lambda item: (-item.weight, item.ingredient_id))
        return score, tuple(evidence)

    def _unique_catalog_ingredients(
        self,
        linked_ingredients: tuple[LinkedIngredient, ...],
    ):
        unique = {}
        for item in linked_ingredients:
            if item.ingredient is None:
                continue
            norm_id = item.ingredient.ingredient_id.strip().lower().replace("-", "_")
            norm_name = item.ingredient.canonical_name.strip().lower().replace("-", "_")
            if norm_id in self._excluded_ingredients or norm_name in self._excluded_ingredients:
                continue
            unique.setdefault(item.ingredient.ingredient_id, item.ingredient)
        return tuple(unique.values())

    @staticmethod
    def _unmatched_surface_forms(
        linked_ingredients: tuple[LinkedIngredient, ...],
    ) -> tuple[str, ...]:
        return tuple(
            item.extracted.surface_form
            for item in linked_ingredients
            if item.ingredient is None
        )