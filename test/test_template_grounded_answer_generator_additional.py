from __future__ import annotations

from cuisine_assistant.rag import (
    RagContext,
    RagDocumentEvidence,
    RagGraphFact,
    RagSourceReference,
    TemplateGroundedAnswerGenerator,
)


def context_with(
    *,
    ingredients: tuple[str, ...],
    linked_ingredient_ids: tuple[str, ...],
    graph_facts: tuple[RagGraphFact, ...] = (),
) -> RagContext:
    """Creates one compact grounded-answer fixture."""
    return RagContext(
        question="Which dish contains fish and potato?",
        documents=(
            RagDocumentEvidence(
                recipe_id="r1",
                title="Test dish",
                excerpt=(
                    "A test recipe with "
                    f"{', '.join(ingredients)}."
                ),
                ingredients=ingredients,
                cuisine_id="test",
                retrieval_score=0.9,
            ),
        ),
        graph_facts=graph_facts,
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
        linked_ingredient_ids=linked_ingredient_ids,
        cuisine_id="test",
    )


def test_abstains_when_only_one_requested_ingredient_is_supported() -> None:
    """Verifies partial evidence cannot answer a conjunctive ingredient query."""
    context = context_with(
        ingredients=("fish",),
        linked_ingredient_ids=("fish", "potato"),
    )

    answer = TemplateGroundedAnswerGenerator().generate(
        context
    )

    assert answer.insufficient_evidence is True
    assert answer.citations == ()


def test_accepts_when_every_requested_ingredient_is_supported() -> None:
    """Verifies complete ingredient evidence permits a grounded answer."""
    context = context_with(
        ingredients=("fish", "potato"),
        linked_ingredient_ids=("fish", "potato"),
    )

    answer = TemplateGroundedAnswerGenerator().generate(
        context
    )

    assert answer.insufficient_evidence is False
    assert "[D1]" in answer.text


def test_graph_fact_can_support_an_ingredient_missing_from_excerpt() -> None:
    """Verifies RDF evidence can complete document ingredient support."""
    context = context_with(
        ingredients=("fish",),
        linked_ingredient_ids=("fish", "potato"),
        graph_facts=(
            RagGraphFact(
                "TestDish",
                "hasIngredient",
                "potato",
                "urn:test#TestDish",
            ),
        ),
    )

    answer = TemplateGroundedAnswerGenerator().generate(
        context
    )

    assert answer.insufficient_evidence is False


def test_prioritizes_cuisine_and_requested_ingredient_facts() -> None:
    """Verifies bounded graph citations retain the most relevant facts."""
    context = context_with(
        ingredients=("fish", "potato"),
        linked_ingredient_ids=("fish", "potato"),
        graph_facts=(
            RagGraphFact(
                "TestDish",
                "label",
                "Test dish",
                "urn:test#TestDish",
            ),
            RagGraphFact(
                "TestDish",
                "hasIngredient",
                "onion",
                "urn:test#TestDish",
            ),
            RagGraphFact(
                "TestDish",
                "hasIngredient",
                "fish",
                "urn:test#TestDish",
            ),
            RagGraphFact(
                "TestDish",
                "belongsToCuisine",
                "Test cuisine",
                "urn:test#TestDish",
            ),
        ),
    )

    answer = TemplateGroundedAnswerGenerator(
        maximum_graph_facts=2
    ).generate(context)

    descriptions = tuple(
        citation.description
        for citation in answer.citations
        if citation.reference_type == "graph_fact"
    )
    assert descriptions == (
        "TestDish belongsToCuisine Test cuisine",
        "TestDish hasIngredient fish",
    )
