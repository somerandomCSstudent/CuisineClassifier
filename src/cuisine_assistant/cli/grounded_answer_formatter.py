from __future__ import annotations

from cuisine_assistant.application.ask_cuisine_question import (
    AskCuisineQuestionResult,
)


class GroundedAnswerFormatter:
    """Formats a grounded cuisine answer, evidence, and sources for the CLI."""

    def format(self, result: AskCuisineQuestionResult) -> str:
        """Returns a readable grounded answer report with stable references."""
        answer = result.answer
        lines = [
            "Grounded cuisine answer:",
            answer.text,
        ]
        if answer.insufficient_evidence:
            lines.extend(
                [
                    "",
                    "Evidence status: insufficient grounded evidence",
                ]
            )
            return "\n".join(lines)
        if answer.citations:
            lines.extend(["", "Evidence:"])
            for citation in answer.citations:
                lines.append(
                    f"[{citation.reference_id}] "
                    f"{citation.reference_type}: "
                    f"{citation.description}"
                )
                local_source = self._local_source_for_citation(
                    result,
                    citation.reference_id,
                )
                if local_source:
                    lines.append(
                        f"     Local source: {local_source}"
                    )
                if citation.reference_id.startswith("D"):
                    document = self._document_for_reference(
                        result,
                        citation.reference_id,
                    )
                    if document is not None:
                        lines.append(
                            f"     Record ID: {document.recipe_id}"
                        )
                if citation.reference_id.startswith("G"):
                    fact = self._graph_fact_for_reference(
                        result,
                        citation.reference_id,
                    )
                    if fact is not None and fact.origin == "inferred":
                        lines.append(
                            f"     Inference rule: {fact.rule_id}"
                        )
                        if fact.supporting_fact_descriptions:
                            lines.append(
                                "     Supporting facts:"
                            )
                            lines.extend(
                                f"     - {description}"
                                for description in (
                                    fact.supporting_fact_descriptions
                                )
                            )
        if result.context.sources:
            lines.extend(["", "Sources:"])
            for index, source in enumerate(
                result.context.sources,
                start=1,
            ):
                location = source.source_url or source.source
                lines.append(
                    f"[S{index}] {source.title} | "
                    f"recipe_id={source.recipe_id} | {location}"
                )
                if source.license_name:
                    lines.append(
                        f"     License: {source.license_name}"
                    )
        if result.context.linked_ingredient_ids:
            lines.extend(
                [
                    "",
                    "Linked ingredients:",
                    ", ".join(
                        ingredient_id.replace("_", " ")
                        for ingredient_id in (
                            result.context.linked_ingredient_ids
                        )
                    ),
                ]
            )
        if result.context.cuisine_id:
            lines.extend(
                [
                    "",
                    "Detected cuisine preference:",
                    result.context.cuisine_id,
                ]
            )
        return "\n".join(lines)

    @staticmethod
    def _reference_index(reference_id: str, prefix: str) -> int | None:
        """Returns the zero-based context index for one stable reference ID."""
        if not reference_id.startswith(prefix):
            return None
        try:
            index = int(reference_id[len(prefix):]) - 1
        except ValueError:
            return None
        return index if index >= 0 else None

    @classmethod
    def _document_for_reference(cls, result, reference_id: str):
        """Returns document evidence identified by a D reference."""
        index = cls._reference_index(reference_id, "D")
        if index is None or index >= len(result.context.documents):
            return None
        return result.context.documents[index]

    @classmethod
    def _graph_fact_for_reference(cls, result, reference_id: str):
        """Returns graph evidence identified by a G reference."""
        index = cls._reference_index(reference_id, "G")
        if index is None or index >= len(result.context.graph_facts):
            return None
        return result.context.graph_facts[index]

    @classmethod
    def _local_source_for_citation(
        cls,
        result,
        reference_id: str,
    ) -> str | None:
        """Returns the portable local source for one evidence reference."""
        document = cls._document_for_reference(result, reference_id)
        if document is not None:
            return document.local_source_path
        fact = cls._graph_fact_for_reference(result, reference_id)
        if fact is not None:
            return fact.local_source_path
        return None
