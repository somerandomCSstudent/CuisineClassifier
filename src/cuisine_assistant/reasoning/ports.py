from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from cuisine_assistant.reasoning.models import (
    ReasoningResult,
    SemanticInferenceExplanation,
)


class KnowledgeGraphReasoner(ABC):
    """Materializes rule-derived facts in an RDF graph."""

    @abstractmethod
    def materialize(
        self,
        ontology_path: str | Path,
        inference_report_path: str | Path,
        ontology_base_iri: str,
    ) -> ReasoningResult:
        """Adds inferred facts and writes their deterministic provenance report."""
        raise NotImplementedError


class SemanticInferenceExplainer(ABC):
    """Explains asserted and inferred facts for one named dish."""

    @abstractmethod
    def explain(self, dish_query: str) -> SemanticInferenceExplanation | None:
        """Returns a semantic explanation for a matching dish entity."""
        raise NotImplementedError
