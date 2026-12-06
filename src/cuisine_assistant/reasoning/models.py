from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SemanticRule:
    """Defines one positive semantic rule that infers a dish RDF type."""

    rule_id: str
    name: str
    ingredient_type_id: str
    inferred_dish_type_id: str
    expression: str
    description: str

    def __post_init__(self) -> None:
        for field_name in (
            "rule_id",
            "name",
            "ingredient_type_id",
            "inferred_dish_type_id",
            "expression",
            "description",
        ):
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(f"{field_name} must not be empty")


@dataclass(frozen=True)
class InferredFact:
    """Records one materialized RDF type assertion and its supporting facts."""

    fact_id: str
    rule_id: str
    subject_id: str
    predicate: str
    object_id: str
    supporting_facts: tuple[str, ...]

    def __post_init__(self) -> None:
        for field_name in (
            "fact_id",
            "rule_id",
            "subject_id",
            "predicate",
            "object_id",
        ):
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(f"{field_name} must not be empty")
        if not self.supporting_facts:
            raise ValueError("supporting_facts must not be empty")
        if any(not fact.strip() for fact in self.supporting_facts):
            raise ValueError("supporting facts must not be blank")


@dataclass(frozen=True)
class ReasoningResult:
    """Summarizes asserted and newly inferred RDF statements."""

    strategy: str
    asserted_triple_count: int
    inferred_triple_count: int
    materialized_triple_count: int
    inferred_facts: tuple[InferredFact, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.strategy or not self.strategy.strip():
            raise ValueError("strategy must not be empty")
        for field_name in (
            "asserted_triple_count",
            "inferred_triple_count",
            "materialized_triple_count",
        ):
            if getattr(self, field_name) < 0:
                raise ValueError(f"{field_name} must not be negative")
        if self.inferred_triple_count != len(self.inferred_facts):
            raise ValueError(
                "inferred_triple_count must equal the number of inferred facts"
            )


@dataclass(frozen=True)
class SemanticInferenceExplanation:
    """Contains asserted and inferred facts for one dish entity."""

    dish_id: str
    dish_name: str
    asserted_facts: tuple[str, ...]
    ingredient_categories: tuple[str, ...]
    inferred_facts: tuple[InferredFact, ...]
    local_source_path: str | None = None

    def __post_init__(self) -> None:
        if not self.dish_id or not self.dish_id.strip():
            raise ValueError("dish_id must not be empty")
        if not self.dish_name or not self.dish_name.strip():
            raise ValueError("dish_name must not be empty")
