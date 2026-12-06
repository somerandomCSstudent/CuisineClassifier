from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.reasoning.models import SemanticInferenceExplanation
from cuisine_assistant.reasoning.ports import SemanticInferenceExplainer


@dataclass(frozen=True)
class ExplainSemanticInferenceResult:
    """Contains the query and an optional semantic inference explanation."""

    query: str
    explanation: SemanticInferenceExplanation | None


class ExplainSemanticInferenceUseCase:
    """Explains materialized rule-derived facts for one dish."""

    def __init__(self, explainer: SemanticInferenceExplainer) -> None:
        self._explainer = explainer

    def execute(self, dish_query: str) -> ExplainSemanticInferenceResult:
        """Returns asserted facts, categories, and inferred fact chains."""
        normalized_query = dish_query.strip()
        if not normalized_query:
            raise ValueError("dish_query must not be empty")
        return ExplainSemanticInferenceResult(
            query=normalized_query,
            explanation=self._explainer.explain_dish(normalized_query),
        )
