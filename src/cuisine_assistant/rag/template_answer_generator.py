from __future__ import annotations

from operator import index
import re

from cuisine_assistant.rag.answer_models import (
    GroundedAnswer,
    GroundedCitation,
)
from cuisine_assistant.rag.answer_ports import GroundedAnswerGenerator
from cuisine_assistant.rag.models import RagContext, RagDocumentEvidence


class TemplateGroundedAnswerGenerator(GroundedAnswerGenerator):
    """Builds deterministic answers exclusively from retrieved documents and RDF facts"""

    _INSUFFICIENT_TEXT = (
        "I could not find enough grounded evidence to answer the question"
    )
    _QUESTION_INGREDIENT_PATTERN = re.compile(
        r"\b(?:uses?|use|with|has|have|contains?|containing)\s+"
        r"([a-z0-9]+(?:[\s-]+[a-z0-9]+){0,4})"
        r"(?=\s+(?:and|or|but|in|for|from)\b|[?.!]|$)",
        re.IGNORECASE,
    )

    def __init__(self, maximum_graph_facts: int = 4) -> None:
        if maximum_graph_facts < 1:
            raise ValueError("maximum_graph_facts must be at least 1")
        self._maximum_graph_facts = maximum_graph_facts

    def generate(self, context: RagContext) -> GroundedAnswer:
        """Returns a concise answer whose claims point to context evidence IDs"""
        if context.is_empty or not context.documents:
            return GroundedAnswer(
                text=self._INSUFFICIENT_TEXT,
                insufficient_evidence=True,
            )

        best_document = context.documents[0]
        document_text = " ".join(
            (
                best_document.title,
                best_document.excerpt,
                " ".join(best_document.ingredients),
                best_document.cuisine_id or "",
            )
        )
        candidate_ingredients = self._effective_ingredients(
            context.question,
            context.linked_ingredient_ids,
        )
        relevant_facts = self._facts_for_best_subject(
            context.graph_facts,
            candidate_ingredients,
            best_document.cuisine_id,
        )
        fact_descriptions = tuple(
            f"{fact.subject_id} {fact.predicate} {fact.object_value}"
            for fact in relevant_facts
        )
        if not self._has_supported_linked_ingredients(
            candidate_ingredients,
            document_text,
            fact_descriptions,
        ):
            return GroundedAnswer(
                text=self._INSUFFICIENT_TEXT,
                insufficient_evidence=True,
            )

        statements = [self._document_statement(best_document)]
        citations = [
            GroundedCitation(
                reference_id="D1",
                reference_type="document",
                description=best_document.title,
            )
        ]

        selected_facts = self._select_graph_facts(
            relevant_facts,
            candidate_ingredients,
        )

        for index, fact in enumerate(
            selected_facts,
            start=1,
        ):
            reference_id = f"G{index}"

            if fact.origin == "inferred":
                statements.append(
                    f"The semantic rule {fact.rule_id} "
                    f"infers that {fact.subject_id} "
                    f"{self._humanize_predicate(fact.predicate)} "
                    f"{fact.object_value}. "
                    f"[{reference_id}]"
                )
            else:
                statements.append(
                    f"The knowledge graph states that "
                    f"{fact.subject_id} "
                    f"{self._humanize_predicate(fact.predicate)} "
                    f"{fact.object_value}. "
                    f"[{reference_id}]"
                )

            citations.append(
                GroundedCitation(
                    reference_id=reference_id,
                    reference_type=(
                        "inferred_graph_fact"
                        if fact.origin == "inferred"
                        else "graph_fact"
                    ),
                    description=(
                        f"{fact.subject_id} "
                        f"{fact.predicate} "
                        f"{fact.object_value}"
                    ),
                )
            )

        source_recipe_ids = tuple(
            source.recipe_id for source in context.sources
        )
        return GroundedAnswer(
            text=" ".join(statements),
            citations=tuple(citations),
            source_recipe_ids=source_recipe_ids,
        )

    @staticmethod
    def _document_statement(document: RagDocumentEvidence) -> str:
        cuisine = (
            f" from {document.cuisine_id} cuisine"
            if document.cuisine_id
            else ""
        )
        ingredient_text = (
            ", ".join(document.ingredients)
            if document.ingredients
            else "the ingredients described in the retrieved recipe"
        )
        return (
            f"{document.title} is the strongest retrieved recipe{cuisine}. "
            f"The retrieved document lists {ingredient_text}. [D1]"
        )

    @staticmethod
    def _humanize_predicate(predicate: str) -> str:
        mapping = {
            "belongsToCuisine": "belongs to cuisine",
            "hasIngredient": "has ingredient",
            "type": "has RDF type",
            "label": "has label",
        }
        return mapping.get(predicate, predicate)

    def _facts_for_best_subject(
        self,
        graph_facts: tuple[RagGraphFact, ...],
        ingredient_ids: tuple[str, ...],
        cuisine_id: str | None,
    ) -> tuple[RagGraphFact, ...]:
        """Keeps graph facts for the subject best aligned with the top document."""
        if not graph_facts:
            return ()

        normalized_ingredients = {
            self._normalize_phrase(ingredient_id)
            for ingredient_id in ingredient_ids
        }
        normalized_cuisine = self._normalize_phrase(
            cuisine_id or ""
        )
        grouped: dict[str, list[tuple[int, RagGraphFact]]] = {}

        for index, fact in enumerate(graph_facts):
            grouped.setdefault(fact.subject_id, []).append(
                (index, fact)
            )

        def subject_score(
            item: tuple[str, list[tuple[int, RagGraphFact]]],
        ) -> tuple[int, int, int]:
            _, indexed_facts = item
            facts = tuple(fact for _, fact in indexed_facts)
            ingredient_matches = {
                self._normalize_phrase(fact.object_value)
                for fact in facts
                if fact.predicate == "hasIngredient"
                and self._normalize_phrase(fact.object_value)
                in normalized_ingredients
            }
            cuisine_match = int(
                bool(normalized_cuisine)
                and any(
                    fact.predicate == "belongsToCuisine"
                    and normalized_cuisine
                    in self._normalize_phrase(fact.object_value)
                    for fact in facts
                )
            )
            first_index = min(index for index, _ in indexed_facts)
            return (
                len(ingredient_matches),
                cuisine_match,
                -first_index,
            )

        _, best_indexed_facts = max(
            grouped.items(),
            key=subject_score,
        )
        return tuple(
            fact
            for _, fact in sorted(best_indexed_facts)
        )

    def _select_graph_facts(
        self,
        graph_facts: tuple[RagGraphFact, ...],
        ingredient_ids: tuple[str, ...],
    ) -> tuple[RagGraphFact, ...]:
        """Prioritizes cuisine and requested ingredient facts."""
        normalized_ingredients = {
            self._normalize_phrase(ingredient_id)
            for ingredient_id in ingredient_ids
        }

        def priority(
            indexed_fact: tuple[int, RagGraphFact],
        ) -> tuple[int, int]:
            index, fact = indexed_fact
            object_value = self._normalize_phrase(
                fact.object_value
            )

            if fact.predicate == "belongsToCuisine":
                return 0, index
            if fact.origin == "inferred":
                return 1, index
            if (
                fact.predicate == "hasIngredient"
                and object_value in normalized_ingredients
            ):
                return 2, index
            if fact.predicate == "hasIngredient":
                return 3, index
            if fact.predicate == "type":
                return 4, index
            if fact.predicate == "label":
                return 5, index
            return 6, index

        ordered = sorted(
            enumerate(graph_facts),
            key=priority,
        )
        return tuple(
            fact
            for _, fact in ordered[
                : self._maximum_graph_facts
            ]
        )

    @classmethod
    def _effective_ingredients(
        cls,
        question: str,
        linked_ingredient_ids: tuple[str, ...],
    ) -> tuple[str, ...]:
        if linked_ingredient_ids:
            return linked_ingredient_ids
        extracted = tuple(
            dict.fromkeys(
                match.group(1).strip().lower()
                for match in cls._QUESTION_INGREDIENT_PATTERN.finditer(question)
                if match.group(1).strip()
            )
        )
        return extracted

    @staticmethod
    def _normalize_phrase(value: str) -> str:
        return re.sub(r"\s+", " ", value.replace("_", " ").replace("-", " ").lower()).strip()

    @classmethod
    def _is_ingredient_supported_in_text(
        cls,
        ingredient: str,
        haystack: str,
    ) -> bool:
        normalized_ingredient = cls._normalize_phrase(ingredient)
        if not normalized_ingredient:
            return False
        escaped = re.escape(normalized_ingredient)
        pattern = re.compile(rf"(?<!\w){escaped}(?!\w)")
        for match in pattern.finditer(haystack):
            prefix = haystack[: match.start()].rstrip()
            if not re.search(r"\b(?:no|without|not)\s*$", prefix):
                return True
        return False

    @classmethod
    def _has_supported_linked_ingredients(
        cls,
        linked_ingredient_ids: tuple[str, ...],
        document_text: str,
        fact_descriptions: tuple[str, ...],
    ) -> bool:
        """Returns whether every linked ingredient appears positively in evidence."""
        if not linked_ingredient_ids:
            return True
        haystack = cls._normalize_phrase(f"{document_text} {' '.join(fact_descriptions)}")
        return all(
            cls._is_ingredient_supported_in_text(ingredient_id, haystack)
            for ingredient_id in linked_ingredient_ids
        )