from __future__ import annotations

import re
from abc import ABC, abstractmethod

from cuisine_assistant.importing.models import ImportedIngredientMention


class ImportedIngredientExtractor(ABC):
    """Extracts normalized ingredient mentions from imported dish text."""

    @abstractmethod
    def extract(
        self,
        description: str,
    ) -> tuple[ImportedIngredientMention, ...]:
        """Returns ingredient mentions derived from one description."""
        raise NotImplementedError


class RuleBasedDescriptionIngredientExtractor(
    ImportedIngredientExtractor
):
    """Extracts conservative ingredient phrases from food descriptions."""

    _CUE_PATTERN = re.compile(
        r"\b(?:"
        r"made\s+(?:from|of|with)|"
        r"prepared\s+(?:from|with)|"
        r"consists?\s+of|"
        r"composed\s+of|"
        r"contains?|"
        r"includes?|"
        r"filled\s+with|"
        r"stuffed\s+with|"
        r"served\s+with|"
        r"combined\s+with|"
        r"mixture\s+of|"
        r"combination\s+of"
        r")\s+(?P<ingredients>[^.;:!?]+)",
        re.IGNORECASE,
    )
    _SEPARATOR_PATTERN = re.compile(
        r"\s*(?:,|\band\b|\bor\b|\bplus\b|\bwith\b)\s*",
        re.IGNORECASE,
    )
    _LEADING_NOISE_PATTERN = re.compile(
        r"^(?:"
        r"some\s+kind\s+of|"
        r"a\s+kind\s+of|"
        r"kind\s+of|"
        r"small\s+amount\s+of|"
        r"a|an|the|some|any|"
        r"various|fresh|dried|ground|chopped|sliced|"
        r"finely|coarsely|cooked|raw|roasted|fried|"
        r"slow-cooked|lightly\s+coated"
        r")\s+",
        re.IGNORECASE,
    )
    _TRAILING_CONTEXT_PATTERN = re.compile(
        r"\s+(?:"
        r"that|which|who|where|when|while|"
        r"before|after|then|until|"
        r"for\s+(?:serving|garnish)|"
        r"to\s+(?:make|form|create|produce|serve|cook|fry|bake)"
        r")\b.*$",
        re.IGNORECASE,
    )
    _FORBIDDEN_CONTEXT_TOKENS = frozenset(
        {
            "accompanied",
            "accompaniments",
            "breakfast",
            "boiled",
            "called",
            "dry",
            "eaten",
            "evening",
            "filled",
            "fried",
            "ingredients",
            "marinated",
            "molded",
            "part",
            "replaced",
            "seasoned",
            "served",
            "shape",
            "snack",
            "steamed",
            "thoroughly",
            "together",
            "topped",
            "variants",
            "wrapped",
        }
    )
    _INVALID_TERMS = frozenset(
        {
            "combination",
            "dish",
            "filling",
            "fillings",
            "food",
            "ingredient",
            "ingredients",
            "kind",
            "meat mixture",
            "mixture",
            "sauce",
            "sweet fillings",
            "water",
        }
    )
    _MAXIMUM_TOKEN_COUNT = 5

    def extract(
        self,
        description: str,
    ) -> tuple[ImportedIngredientMention, ...]:
        """Extracts deduplicated ingredient phrases following food-related cues."""
        if not description or not description.strip():
            return ()

        mentions: list[ImportedIngredientMention] = []
        seen: set[str] = set()

        for match in self._CUE_PATTERN.finditer(description):
            clause = match.group("ingredients")
            clause = self._TRAILING_CONTEXT_PATTERN.sub(
                "",
                clause,
            )

            for candidate in self._SEPARATOR_PATTERN.split(clause):
                normalized = self._normalize_candidate(candidate)

                if not normalized or normalized in seen:
                    continue

                seen.add(normalized)
                mentions.append(
                    ImportedIngredientMention(
                        canonical_text=normalized,
                        surface_text=candidate.strip(),
                        confidence=0.75,
                    )
                )

        return tuple(mentions)

    @classmethod
    def _normalize_candidate(
        cls,
        candidate: str,
    ) -> str:
        """Normalizes and validates one conservative ingredient phrase."""
        value = candidate.strip(" \t\r\n-–—()[]{}\"'")

        previous = None
        while value and value != previous:
            previous = value
            value = cls._LEADING_NOISE_PATTERN.sub(
                "",
                value,
            ).strip()

        value = re.sub(
            r"\b(?:as\s+desired|to\s+taste)\b.*$",
            "",
            value,
            flags=re.IGNORECASE,
        ).strip()
        value = re.sub(
            r"[^a-zA-Z0-9\s-]",
            " ",
            value,
        )
        value = re.sub(r"\s+", " ", value).strip()

        if not value:
            return ""

        words = tuple(
            word.casefold()
            for word in re.findall(
                r"[a-zA-Z0-9]+",
                value,
            )
        )

        if (
            not words
            or len(words) > cls._MAXIMUM_TOKEN_COUNT
            or any(
                word in cls._FORBIDDEN_CONTEXT_TOKENS
                for word in words
            )
        ):
            return ""

        plain_text = " ".join(words)

        if (
            plain_text in cls._INVALID_TERMS
            or len(plain_text) < 2
            or plain_text.isdigit()
        ):
            return ""

        return "_".join(words)
