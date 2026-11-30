from __future__ import annotations

import pytest

from cuisine_assistant.importing.description_ingredient_extractor import (
    RuleBasedDescriptionIngredientExtractor,
)


def canonical_terms(text: str) -> tuple[str, ...]:
    """Returns canonical terms extracted from one description."""
    return tuple(
        mention.canonical_text
        for mention in (
            RuleBasedDescriptionIngredientExtractor().extract(text)
        )
    )


def test_extracts_comma_and_conjunction_separated_ingredients() -> None:
    """Verifies common ingredient clauses produce separate normalized mentions."""
    terms = canonical_terms(
        "The soup is composed of garlic, shallots, ginger and turmeric."
    )

    assert terms == (
        "garlic",
        "shallots",
        "ginger",
        "turmeric",
    )


def test_extracts_multiword_ingredients_before_shorter_terms() -> None:
    """Verifies multiword ingredients remain one canonical mention."""
    terms = canonical_terms(
        "The filling is made with potato starch, corn starch or fish."
    )

    assert terms == (
        "potato_starch",
        "corn_starch",
        "fish",
    )


def test_handles_combined_with_generic_leading_words() -> None:
    """Verifies generic determiners do not become part of ingredients."""
    terms = canonical_terms(
        "Tofu is combined with some kind of vegetable, meat, or fish."
    )

    assert terms == (
        "vegetable",
        "meat",
        "fish",
    )


def test_deduplicates_mentions_across_multiple_clauses() -> None:
    """Verifies repeated ingredient phrases are returned only once."""
    terms = canonical_terms(
        "The dish contains fish and potato. "
        "It is served with potato and onion."
    )

    assert terms == (
        "fish",
        "potato",
        "onion",
    )


def test_returns_empty_result_without_supported_cue_phrase() -> None:
    """Verifies arbitrary nouns are not treated as ingredients."""
    terms = canonical_terms(
        "This traditional meal is popular in coastal towns."
    )

    assert terms == ()


def test_assigns_bounded_confidence_and_preserves_surface_text() -> None:
    """Verifies extracted mentions satisfy the import-domain contract."""
    mentions = RuleBasedDescriptionIngredientExtractor().extract(
        "The dish contains fresh fish."
    )

    assert len(mentions) == 1
    assert mentions[0].canonical_text == "fish"
    assert mentions[0].surface_text == "fresh fish"
    assert mentions[0].confidence == 0.75


@pytest.mark.parametrize(
    "description",
    (
        "The dish contains fish paste and is eaten either dry.",
        "It includes onions molded into the shape of large scone.",
        "The dish is served as a soup dish.",
        "It contains vegetable marinated in a soy sauce based sauce.",
        "The food includes rice flour and is served as an evening snack.",
        "It contains fish called blackmouth angler.",
        "It includes accompaniments like cucumber slices.",
        "The dish contains are stir fried together.",
        "It includes the other ingredients.",
    ),
)
def test_rejects_procedural_and_contextual_phrases(
    description: str,
) -> None:
    """Verifies process descriptions cannot become ingredient entities."""
    terms = canonical_terms(description)

    assert all(
        not any(
            token in term
            for token in (
                "eaten",
                "molded",
                "served",
                "marinated",
                "snack",
                "called",
                "accompaniments",
                "together",
                "ingredients",
            )
        )
        for term in terms
    )


def test_rejects_overlong_noun_phrases() -> None:
    """Verifies sentence fragments are excluded from ingredient mentions."""
    terms = canonical_terms(
        "The dish contains a wide sheet of fermented rice batter filled."
    )

    assert terms == ()
