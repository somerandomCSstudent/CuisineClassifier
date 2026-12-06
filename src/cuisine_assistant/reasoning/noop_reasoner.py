from __future__ import annotations
from pathlib import Path
from cuisine_assistant.reasoning.inference_report import CsvInferenceReportRepository
from cuisine_assistant.reasoning.models import ReasoningResult
from cuisine_assistant.reasoning.ports import KnowledgeGraphReasoner


class NoOpKnowledgeGraphReasoner(KnowledgeGraphReasoner):
    """Provides explicit no-inference behavior when semantic rules are disabled."""

    def materialize(self, ontology_path, inference_report_path, ontology_base_iri):
        from rdflib import Graph

        graph = Graph()
        graph.parse(Path(ontology_path), format="xml")
        CsvInferenceReportRepository().write(inference_report_path, ())
        return ReasoningResult("none", len(graph), 0, len(graph), ())
