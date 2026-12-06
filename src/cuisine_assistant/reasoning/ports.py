from __future__ import annotations
from abc import ABC, abstractmethod


class KnowledgeGraphReasoner(ABC):
    """Defines ontology materialization independently of the engine."""

    @abstractmethod
    def materialize(self, ontology_path, inference_report_path, ontology_base_iri):
        raise NotImplementedError


class SemanticInferenceExplainer(ABC):
    """Defines access to asserted and inferred semantic facts."""

    @abstractmethod
    def explain_dish(self, dish_id):
        raise NotImplementedError
