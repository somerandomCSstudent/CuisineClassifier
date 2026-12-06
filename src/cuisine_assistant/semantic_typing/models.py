from __future__ import annotations
from dataclasses import dataclass
from enum import StrEnum


class IngredientTypingMatchMode(StrEnum):
    """Defines deterministic ingredient typing match modes."""

    EXACT = "exact"
    TOKEN = "token"
    SUFFIX = "suffix"
    ABSTAIN = "abstain"


@dataclass(frozen=True)
class IngredientTypingRule:
    """Defines one externally configured ingredient typing rule."""

    rule_id: str
    pattern: str
    match_mode: IngredientTypingMatchMode
    category_id: str | None
    confidence: float
    priority: int
    enabled: bool = True


@dataclass(frozen=True)
class IngredientTypeResolution:
    """Describes one explainable ingredient semantic type decision."""

    ingredient_id: str
    category_id: str | None
    confidence: float
    rule_id: str | None
    evidence: str
