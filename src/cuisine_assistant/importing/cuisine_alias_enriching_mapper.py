from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from cuisine_assistant.importing.cuisine_aliases import (
    CuisineAliasGenerator,
)
from cuisine_assistant.importing.models import (
    ImportedDishRecord,
    TextualImportOptions,
    TextualImportSource,
)
from cuisine_assistant.importing.ports import TextualRecordMapper


class CuisineAliasEnrichingRecordMapper(TextualRecordMapper):
    """Adds general searchable cuisine aliases to another record mapper."""

    def __init__(
        self,
        delegate: TextualRecordMapper,
        alias_generator: CuisineAliasGenerator | None = None,
    ) -> None:
        self._delegate = delegate
        self._alias_generator = (
            alias_generator
            or CuisineAliasGenerator()
        )

    def map_record(
        self,
        raw_record: Mapping[str, Any],
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> ImportedDishRecord | None:
        """Maps one source row and enriches every mapped cuisine."""
        mapped = self._delegate.map_record(
            raw_record,
            source,
            options,
        )

        if mapped is None:
            return None

        enriched_cuisines = tuple(
            replace(
                cuisine,
                aliases=self._alias_generator.generate(
                    cuisine.name,
                    cuisine.aliases,
                ),
            )
            for cuisine in mapped.cuisines
        )

        return replace(
            mapped,
            cuisines=enriched_cuisines,
        )
