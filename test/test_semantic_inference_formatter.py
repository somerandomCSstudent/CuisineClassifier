from __future__ import annotations

from cuisine_assistant.application.explain_semantic_inference import (
    ExplainSemanticInferenceResult,
)
from cuisine_assistant.cli.semantic_inference_formatter import (
    SemanticInferenceFormatter,
)
from cuisine_assistant.reasoning.models import (
    InferredFact,
    SemanticInferenceExplanation,
)


def test_formats_inferred_fact_provenance() -> None:
    """Verifies CLI output exposes rules and supporting facts."""
    result = ExplainSemanticInferenceResult(
        query="Chicken Paprikash",
        explanation=SemanticInferenceExplanation(
            dish_id="chicken_paprikash",
            dish_name="Chicken Paprikash",
            asserted_facts=(
                "ChickenPaprikash hasIngredient paprika",
            ),
            ingredient_categories=("Paprika: Spice",),
            inferred_facts=(
                InferredFact(
                    fact_id="I1",
                    rule_id="R1",
                    subject_id="ChickenPaprikash",
                    predicate="type",
                    object_id="SpiceBasedDish",
                    supporting_facts=(
                        "ChickenPaprikash hasIngredient Paprika",
                        "Paprika type Spice",
                    ),
                ),
            ),
            local_source_path=(
                "knowledge_bases/curated/cuisine.rdf"
            ),
        ),
    )

    output = SemanticInferenceFormatter().format(result)

    assert "Chicken Paprikash" in output
    assert "SpiceBasedDish" in output
    assert "Rule: R1" in output
    assert "Paprika type Spice" in output
