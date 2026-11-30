from __future__ import annotations

from cuisine_assistant.rag import (
    RagContext,
    RagDocumentEvidence,
    RagSourceReference,
    TemplateGroundedAnswerGenerator,
)


def context_for_question(
    question: str,
    ingredients: tuple[str, ...],
) -> RagContext:
    """Creates a context without linked ingredient identifiers."""
    return RagContext(
        question=question,
        documents=(
            RagDocumentEvidence(
                recipe_id="r1",
                title="Test dish",
                excerpt=f"A dish with {', '.join(ingredients)}.",
                ingredients=ingredients,
                cuisine_id="test",
                retrieval_score=0.9,
            ),
        ),
        sources=(
            RagSourceReference(
                recipe_id="r1",
                dish_id="test_dish",
                title="Test dish",
                source="test",
                source_url=None,
                license_name=None,
                retrieval_score=0.9,
            ),
        ),
        linked_ingredient_ids=(),
        cuisine_id=None,
    )


def test_unlinked_question_ingredient_requires_evidence() -> None:
    """Verifies an unlinked ingredient question abstains without support."""
    answer = TemplateGroundedAnswerGenerator().generate(
        context_for_question(
            "What dish uses salmon?",
            ("hot water",),
        )
    )

    assert answer.insufficient_evidence is True
    assert answer.citations == ()


def test_unlinked_question_ingredient_accepts_positive_evidence() -> None:
    """Verifies question fallback accepts a positively supported ingredient."""
    answer = TemplateGroundedAnswerGenerator().generate(
        context_for_question(
            "What dish uses salmon?",
            ("salmon", "rice"),
        )
    )

    assert answer.insufficient_evidence is False


def test_unlinked_conjunctive_question_requires_every_ingredient() -> None:
    """Verifies fallback parsing preserves conjunctive ingredient semantics."""
    answer = TemplateGroundedAnswerGenerator().generate(
        context_for_question(
            "What dish uses fish and potato?",
            ("fish",),
        )
    )

    assert answer.insufficient_evidence is True
