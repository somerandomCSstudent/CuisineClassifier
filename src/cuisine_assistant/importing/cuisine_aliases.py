from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable


class CuisineAliasGenerator:
    """Generates normalized searchable aliases for imported cuisine labels."""

    _GENERIC_SUFFIXES = (
        " cuisine",
        " cooking",
        " food",
        " dishes",
        " dish",
        " cookery",
    )

    def generate(
        self,
        cuisine_name: str,
        additional_aliases: Iterable[str] = (),
    ) -> tuple[str, ...]:
        """Returns stable aliases for one cuisine without hard-coded nations."""
        candidates = [
            cuisine_name,
            *additional_aliases,
        ]
        aliases: list[str] = []

        for candidate in candidates:
            normalized = self._normalize(candidate)

            if not normalized:
                continue

            self._append_unique(aliases, normalized)
            base_name = self._without_generic_suffix(normalized)

            if not base_name:
                continue

            self._append_unique(aliases, base_name)
            self._append_unique(
                aliases,
                f"{base_name} cuisine",
            )
            self._append_unique(
                aliases,
                f"{base_name} food",
            )
            self._append_unique(
                aliases,
                f"{base_name} dish",
            )
            self._append_unique(
                aliases,
                f"{base_name} dishes",
            )

        return tuple(aliases)

    @classmethod
    def _without_generic_suffix(
        cls,
        value: str,
    ) -> str:
        """Removes one generic food-related suffix from a cuisine label."""
        for suffix in cls._GENERIC_SUFFIXES:
            if value.endswith(suffix):
                return value[: -len(suffix)].strip()

        return value

    @staticmethod
    def _normalize(value: str) -> str:
        """Normalizes Unicode, punctuation, casing, and whitespace."""
        normalized = unicodedata.normalize(
            "NFKC",
            value,
        ).casefold()
        normalized = normalized.replace("’", "'")
        normalized = re.sub(
            r"[^a-z0-9\s'-]",
            " ",
            normalized,
        )
        return re.sub(r"\s+", " ", normalized).strip()

    @staticmethod
    def _append_unique(
        aliases: list[str],
        value: str,
    ) -> None:
        """Appends one non-empty alias while preserving insertion order."""
        if value and value not in aliases:
            aliases.append(value)
