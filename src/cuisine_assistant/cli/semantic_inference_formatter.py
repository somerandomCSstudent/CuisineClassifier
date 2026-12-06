from __future__ import annotations

from cuisine_assistant.application.explain_semantic_inference import (
    ExplainSemanticInferenceResult,
)


class SemanticInferenceFormatter:
    """Formats asserted and inferred semantic facts for the CLI."""

    def format(self, result: ExplainSemanticInferenceResult) -> str:
        """Returns a concise explanation of one dish's semantic inferences."""
        explanation = result.explanation
        if explanation is None:
            return (
                "No matching dish entity was found in the active "
                "knowledge base."
            )
        lines = [
            "Semantic inference explanation:",
            "",
            "Dish:",
            explanation.dish_name,
        ]
        if explanation.asserted_facts:
            lines.extend(["", "Asserted facts:"])
            lines.extend(
                f"- {fact}" for fact in explanation.asserted_facts
            )
        if explanation.ingredient_categories:
            lines.extend(["", "Ingredient classifications:"])
            lines.extend(
                f"- {category}"
                for category in explanation.ingredient_categories
            )
        lines.extend(["", "Inferred facts:"])
        if not explanation.inferred_facts:
            lines.append("No inferred semantic facts are available.")
        else:
            for fact in explanation.inferred_facts:
                lines.append(
                    f"- {fact.subject_id} {fact.predicate} {fact.object_id}"
                )
                lines.append(f"  Rule: {fact.rule_id}")
                lines.append("  Supporting facts:")
                lines.extend(
                    f"  - {support}"
                    for support in fact.supporting_facts
                )
        if explanation.local_source_path:
            lines.extend(
                [
                    "",
                    f"Local graph: {explanation.local_source_path}",
                ]
            )
        return "\n".join(lines)
