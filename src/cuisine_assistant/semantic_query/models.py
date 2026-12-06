from __future__ import annotations
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SemanticDishQuery:
    """Contains graph constraints extracted from a natural-language request."""

    cuisine_ontology_id: str | None = None
    required_ingredient_ontology_ids: tuple[str, ...] = field(default_factory=tuple)
    required_ingredient_category_ids: tuple[str, ...] = field(default_factory=tuple)
    required_dish_type_ids: tuple[str, ...] = field(default_factory=tuple)
