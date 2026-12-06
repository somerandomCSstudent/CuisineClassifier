from __future__ import annotations

from pathlib import Path

from rdflib import Graph

from cuisine_assistant.reasoning.inference_report import (
    CsvInferenceReportRepository,
)
from cuisine_assistant.reasoning.models import ReasoningResult
from cuisine_assistant.reasoning.ports import KnowledgeGraphReasoner


class NoOpKnowledgeGraphReasoner(KnowledgeGraphReasoner):
    """Preserves current bundle behavior while producing an empty report."""

    def materialize(
        self,
        ontology_path: str | Path,
        inference_report_path: str | Path,
        ontology_base_iri: str,
    ) -> ReasoningResult:
        """Returns graph counts without adding inferred statements."""
        graph = Graph()
        graph.parse(Path(ontology_path), format="xml")
        CsvInferenceReportRepository().write(inference_report_path, ())
        return ReasoningResult(
            strategy="none",
            asserted_triple_count=len(graph),
            inferred_triple_count=0,
            materialized_triple_count=len(graph),
            inferred_facts=(),
        )
