from __future__ import annotations

import pytest

from cuisine_assistant.rag import (
    RagContext,
    RagDocumentEvidence,
    RagGraphFact,
    RagSourceReference,
    TemplateGroundedAnswerGenerator,
)


def complete_context() -> RagContext:
    """Creates one grounded context with document, graph, and source evidence."""
    return RagContext(
        question="What Hungarian dish uses chicken and paprika?",
        documents=(
            RagDocumentEvidence(
                recipe_id="r001",
                title="Traditional Chicken Paprikash",
                excerpt="Chicken is cooked with paprika and sour cream.",
                ingredients=("chicken", "paprika", "sour cream"),
                cuisine_id="hungarian",
                retrieval_score=0.94,
            ),
        ),
        graph_facts=(
            RagGraphFact(
                "ChickenPaprikash",
                "belongsToCuisine",
                "Hungarian cuisine",
                "urn:test#ChickenPaprikash",
            ),
            RagGraphFact(
                "ChickenPaprikash",
                "hasIngredient",
                "paprika",
                "urn:test#ChickenPaprikash",
            ),
        ),
        sources=(
            RagSourceReference(
                recipe_id="r001",
                dish_id="chicken_paprikash",
                title="Traditional Chicken Paprikash",
                source="manual",
                source_url=None,
                license_name=None,
                retrieval_score=0.94,
            ),
        ),
        linked_ingredient_ids=("chicken", "paprika"),
        cuisine_id="hungarian",
    )


def test_generates_answer_only_from_context_evidence() -> None:
    """Verifies document and graph claims carry deterministic citations."""
    answer = TemplateGroundedAnswerGenerator().generate(complete_context())

    assert "Traditional Chicken Paprikash" in answer.text
    assert "chicken, paprika, sour cream" in answer.text
    assert "[D1]" in answer.text
    assert "[G1]" in answer.text
    assert "[G2]" in answer.text
    assert tuple(citation.reference_id for citation in answer.citations) == (
        "D1",
        "G1",
        "G2",
    )
    assert answer.source_recipe_ids == ("r001",)
    assert answer.insufficient_evidence is False


def test_returns_explicit_insufficient_evidence_answer() -> None:
    """Verifies empty retrieval context never produces an invented answer."""
    context = RagContext(question="Unknown cuisine question")

    answer = TemplateGroundedAnswerGenerator().generate(context)

    assert answer.insufficient_evidence is True
    assert answer.citations == ()
    assert answer.source_recipe_ids == ()
    assert "could not find enough grounded evidence" in answer.text


def test_limits_number_of_graph_claims() -> None:
    """Verifies generated answers remain bounded for large RDF contexts."""
    answer = TemplateGroundedAnswerGenerator(
        maximum_graph_facts=1
    ).generate(complete_context())

    assert "[G1]" in answer.text
    assert "[G2]" not in answer.text
    assert tuple(citation.reference_id for citation in answer.citations) == (
        "D1",
        "G1",
    )


def test_rejects_invalid_graph_fact_limit() -> None:
    """Verifies answer generation limits remain positive."""
    with pytest.raises(ValueError, match="maximum_graph_facts"):
        TemplateGroundedAnswerGenerator(maximum_graph_facts=0)

def test_returns_insufficient_evidence_when_linked_ingredients_are_unsupported() -> None:
    """Verifies answers abstain when no linked ingredient appears in evidence."""
    context = RagContext(
        question="What dish uses salmon?",
        documents=(
            RagDocumentEvidence(
                recipe_id="r001",
                title="Traditional Chicken Paprikash",
                excerpt="Chicken is cooked with paprika and sour cream.",
                ingredients=("chicken", "paprika", "sour cream"),
                cuisine_id="hungarian",
                retrieval_score=0.94,
            ),
        ),
        graph_facts=(
            RagGraphFact(
                "ChickenPaprikash",
                "hasIngredient",
                "paprika",
                "urn:test#ChickenPaprikash",
            ),
        ),
        sources=(
            RagSourceReference(
                recipe_id="r001",
                dish_id="chicken_paprikash",
                title="Traditional Chicken Paprikash",
                source="manual",
                source_url=None,
                license_name=None,
                retrieval_score=0.94,
            ),
        ),
        linked_ingredient_ids=("salmon",),
        cuisine_id=None,
    )

    answer = TemplateGroundedAnswerGenerator().generate(context)

    assert answer.insufficient_evidence is True
    assert answer.citations == ()
    assert "could not find enough grounded evidence" in answer.text


def test_accepts_normalized_linked_ingredient_present_in_evidence() -> None:
    """Verifies underscore/space and case differences still match evidence."""
    context = RagContext(
        question="What dish uses soy sauce?",
        documents=(
            RagDocumentEvidence(
                recipe_id="r002",
                title="Garlic Stir Fry",
                excerpt="Tossed with Soy Sauce and garlic.",
                ingredients=("Soy Sauce", "garlic"),
                cuisine_id="asian",
                retrieval_score=0.91,
            ),
        ),
        sources=(
            RagSourceReference(
                recipe_id="r002",
                dish_id="garlic_stir_fry",
                title="Garlic Stir Fry",
                source="manual",
                source_url=None,
                license_name=None,
                retrieval_score=0.91,
            ),
        ),
        linked_ingredient_ids=("soy_sauce",),
        cuisine_id=None,
    )

    answer = TemplateGroundedAnswerGenerator().generate(context)

    assert answer.insufficient_evidence is False
    assert "[D1]" in answer.text
    assert any(
        citation.reference_id == "D1" for citation in answer.citations
    )
    
def test_rejects_negated_ingredient_match_like_no_soy_sauce() -> None:
    """Verifies negated mentions such as 'no soy sauce' do not count as support."""
    context = RagContext(
        question="What dish uses soy sauce?",
        documents=(
            RagDocumentEvidence(
                recipe_id="r003",
                title="Lanzhou Beef Noodle Soup",
                excerpt="Clear broth with no soy sauce.",
                ingredients=("hand-pulled noodles", "no soy sauce"),
                cuisine_id="chinese",
                retrieval_score=0.90,
            ),
        ),
        graph_facts=(
            RagGraphFact(
                "LanzhouDish",
                "hasIngredient",
                "no soy sauce",
                "urn:test#LanzhouDish",
            ),
        ),
        sources=(
            RagSourceReference(
                recipe_id="r003",
                dish_id="lanzhou_dish",
                title="Lanzhou Beef Noodle Soup",
                source="manual",
                source_url=None,
                license_name=None,
                retrieval_score=0.90,
            ),
        ),
        linked_ingredient_ids=("soy_sauce",),
        cuisine_id="chinese",
    )

    answer = TemplateGroundedAnswerGenerator().generate(context)

    assert answer.insufficient_evidence is True
    assert answer.citations == ()


def test_rejects_unlinked_question_ingredient_missing_from_evidence() -> None:
    """Verifies ingredient questions without evidence abstain even when unlinked."""
    context = RagContext(
        question="What dish uses salmon?",
        documents=(
            RagDocumentEvidence(
                recipe_id="r004",
                title="Maggi Goreng",
                excerpt="Instant noodles cooked with hot water.",
                ingredients=("hot water",),
                cuisine_id="malaysian",
                retrieval_score=0.88,
            ),
        ),
        sources=(
            RagSourceReference(
                recipe_id="r004",
                dish_id="maggi_goreng",
                title="Maggi Goreng",
                source="manual",
                source_url=None,
                license_name=None,
                retrieval_score=0.88,
            ),
        ),
        linked_ingredient_ids=(),
        cuisine_id=None,
    )

    answer = TemplateGroundedAnswerGenerator().generate(context)

    assert answer.insufficient_evidence is True
    assert answer.citations == ()
    