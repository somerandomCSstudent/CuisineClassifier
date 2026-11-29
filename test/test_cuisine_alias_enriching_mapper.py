from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from cuisine_assistant.importing import (
    CuisineAliasEnrichingRecordMapper,
    ImportedCuisine,
    ImportedDishRecord,
    ImportSourceType,
    TextualImportOptions,
    TextualImportSource,
)
from cuisine_assistant.importing.ports import TextualRecordMapper


class StubRecordMapper(TextualRecordMapper):
    """Returns a configured normalized record for decorator tests."""

    def __init__(
        self,
        result: ImportedDishRecord | None,
    ) -> None:
        self._result = result

    def map_record(
        self,
        raw_record: Mapping[str, Any],
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> ImportedDishRecord | None:
        """Returns the configured result without reading the raw row."""
        return self._result


def source() -> TextualImportSource:
    """Creates deterministic source metadata for mapper tests."""
    return TextualImportSource(
        ImportSourceType.HUGGING_FACE,
        "worldcuisines/food-kb",
        "default",
        split="main",
        license_name="CC BY-SA 4.0",
    )


def dish_record() -> ImportedDishRecord:
    """Creates a mapped dish with two different cuisine labels."""
    return ImportedDishRecord(
        external_id="swedish_meatballs__swedish",
        name="Swedish meatballs",
        description="Meatballs served in Swedish cuisine.",
        aliases=(),
        categories=("meatballs",),
        cuisines=(
            ImportedCuisine(
                cuisine_id="swedish",
                name="Swedish cuisine",
                ontology_id="SwedishCuisine",
                aliases=("Swedish cuisine",),
            ),
            ImportedCuisine(
                cuisine_id="northern_european",
                name="Northern European cuisine",
                ontology_id="NorthernEuropeanCuisine",
                aliases=("Nordic food",),
            ),
        ),
        places=(),
        ingredients=(),
        source_url=(
            "https://huggingface.co/datasets/"
            "worldcuisines/food-kb"
        ),
        source_license="CC BY-SA 4.0",
    )


def test_enriches_every_cuisine_with_general_aliases() -> None:
    """Verifies every mapped cuisine receives searchable aliases."""
    mapper = CuisineAliasEnrichingRecordMapper(
        StubRecordMapper(dish_record())
    )

    mapped = mapper.map_record(
        {"name": "Swedish meatballs"},
        source(),
        TextualImportOptions(maximum_records=500),
    )

    assert mapped is not None
    cuisines = {
        cuisine.cuisine_id: cuisine
        for cuisine in mapped.cuisines
    }

    assert "swedish" in cuisines["swedish"].aliases
    assert "swedish cuisine" in cuisines["swedish"].aliases
    assert "swedish food" in cuisines["swedish"].aliases
    assert (
        "northern european"
        in cuisines["northern_european"].aliases
    )
    assert (
        "nordic"
        in cuisines["northern_european"].aliases
    )


def test_preserves_non_cuisine_record_fields() -> None:
    """Verifies alias enrichment does not alter dish provenance or text."""
    original = dish_record()
    mapper = CuisineAliasEnrichingRecordMapper(
        StubRecordMapper(original)
    )

    mapped = mapper.map_record(
        {"name": original.name},
        source(),
        TextualImportOptions(maximum_records=500),
    )

    assert mapped is not None
    assert mapped.external_id == original.external_id
    assert mapped.name == original.name
    assert mapped.description == original.description
    assert mapped.categories == original.categories
    assert mapped.ingredients == original.ingredients
    assert mapped.source_url == original.source_url
    assert mapped.source_license == original.source_license


def test_preserves_a_skipped_delegate_record() -> None:
    """Verifies the decorator keeps the delegate skip decision."""
    mapper = CuisineAliasEnrichingRecordMapper(
        StubRecordMapper(None)
    )

    mapped = mapper.map_record(
        {"name": ""},
        source(),
        TextualImportOptions(maximum_records=500),
    )

    assert mapped is None
