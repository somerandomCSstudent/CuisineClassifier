from __future__ import annotations
from dataclasses import dataclass, field


def _text(name, value):
    if not value or not value.strip():
        raise ValueError(f"{name} must not be empty")


@dataclass(frozen=True)
class RecipeDocument:
    """Represents one searchable recipe document from the active bundle."""

    recipe_id: str
    dish_id: str
    title: str
    raw_text: str
    ingredient_text: str
    instruction_text: str
    cuisine_id: str | None
    source: str
    source_url: str | None = None
    license_name: str | None = None

    def __post_init__(self):
        for n in ("recipe_id", "dish_id", "title", "raw_text", "source"):
            _text(n, getattr(self, n))

    @property
    def searchable_text(self):
        return " ".join(
            x.strip()
            for x in (
                self.title,
                self.raw_text,
                self.ingredient_text,
                self.instruction_text,
                self.cuisine_id or "",
            )
            if x and x.strip()
        )


@dataclass(frozen=True)
class RecipeSearchQuery:
    """Contains textual retrieval and mandatory graph-derived filters."""

    text: str
    maximum_results: int = 5
    cuisine_id: str | None = None
    required_ingredient_ids: tuple[str, ...] = field(default_factory=tuple)
    allowed_dish_ids: frozenset[str] | None = None

    def __post_init__(self):
        _text("text", self.text)
        if self.maximum_results < 1:
            raise ValueError("maximum_results must be at least 1")


@dataclass(frozen=True)
class RecipeSearchEvidence:
    """Explains why one recipe document matched a retrieval query."""

    matched_terms: tuple[str, ...]
    matched_ingredient_ids: tuple[str, ...]
    title_match_score: float
    content_match_score: float
    cuisine_match_score: float


@dataclass(frozen=True)
class RecipeSearchHit:
    document: RecipeDocument
    score: float
    rank: int
    evidence: RecipeSearchEvidence

    def __post_init__(self):
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("score must be between 0.0 and 1.0")

        if self.rank < 1:
            raise ValueError("rank must be at least 1")


@dataclass(frozen=True)
class RecipeSearchResult:
    query: RecipeSearchQuery
    hits: tuple[RecipeSearchHit, ...] = field(default_factory=tuple)

    def __post_init__(self):
        if not self.hits:
            return

        expected_rank = 1

        for hit in self.hits:
            if hit.rank != expected_rank:
                raise ValueError("ranks must be consecutive")

            expected_rank += 1

        previous_score = self.hits[0].score

        for hit in self.hits[1:]:
            if hit.score > previous_score:
                raise ValueError("scores must be sorted descending")

            previous_score = hit.score

    @property
    def best_hit(self):
        return self.hits[0] if self.hits else None


@dataclass(frozen=True)
class RecipeSearchEvidence:
    matched_terms: tuple[str, ...]
    matched_ingredient_ids: tuple[str, ...]
    title_match_score: float
    content_match_score: float
    cuisine_match_score: float

    def __post_init__(self):
        for score in (
            self.title_match_score,
            self.content_match_score,
            self.cuisine_match_score,
        ):
            if not 0.0 <= score <= 1.0:
                raise ValueError("scores must be between 0.0 and 1.0")
