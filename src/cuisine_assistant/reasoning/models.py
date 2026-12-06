from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum


class SemanticAtomType(StrEnum):
    """Defines supported positive semantic rule atom types."""

    CLASS = "class"
    OBJECT_PROPERTY = "object_property"


@dataclass(frozen=True)
class SemanticAtom:
    """Represents one class or object-property atom."""

    atom_type: SemanticAtomType
    predicate_id: str
    arguments: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.predicate_id.strip():
            raise ValueError("predicate_id must not be empty")
        expected = 1 if self.atom_type is SemanticAtomType.CLASS else 2
        if len(self.arguments) != expected:
            raise ValueError("Invalid semantic atom argument count")
        if any(not value.strip() for value in self.arguments):
            raise ValueError("atom arguments must not be blank")


@dataclass(frozen=True)
class SemanticRule:
    """Defines one positive DL-safe graph inference rule."""

    rule_id: str
    name: str
    body: tuple[SemanticAtom, ...]
    head: tuple[SemanticAtom, ...]
    description: str
    enabled: bool = True

    def __post_init__(self) -> None:
        if not self.rule_id.strip() or not self.name.strip():
            raise ValueError("rule_id and name must not be empty")
        if not self.body or not self.head:
            raise ValueError("rule body and head must not be empty")
        body_vars = {
            a for atom in self.body for a in atom.arguments if a.startswith("?")
        }
        head_vars = {
            a for atom in self.head for a in atom.arguments if a.startswith("?")
        }
        if head_vars - body_vars:
            raise ValueError("Every head variable must be bound in the rule body")


@dataclass(frozen=True)
class InferredFact:
    """Records one materialized RDF statement and its support."""

    fact_id: str
    rule_id: str
    subject_id: str
    predicate: str
    object_id: str
    supporting_facts: tuple[str, ...]

    def __post_init__(self) -> None:
        if any(
            not getattr(self, n).strip()
            for n in ("fact_id", "rule_id", "subject_id", "predicate", "object_id")
        ):
            raise ValueError("inferred fact fields must not be empty")
        if not self.supporting_facts:
            raise ValueError("supporting_facts must not be empty")


@dataclass(frozen=True)
class ReasoningResult:
    """Summarizes asserted and newly inferred RDF statements."""

    strategy: str
    asserted_triple_count: int
    inferred_triple_count: int
    materialized_triple_count: int
    inferred_facts: tuple[InferredFact, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.inferred_triple_count != len(self.inferred_facts):
            raise ValueError("inferred_triple_count must equal inferred facts")


@dataclass(frozen=True)
class SemanticInferenceExplanation:
    """Contains asserted and inferred facts for one dish entity."""

    dish_id: str
    dish_name: str
    asserted_facts: tuple[str, ...]
    ingredient_categories: tuple[str, ...]
    inferred_facts: tuple[InferredFact, ...]
    local_source_path: str | None = None
