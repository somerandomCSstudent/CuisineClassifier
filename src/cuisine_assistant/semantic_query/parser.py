from __future__ import annotations
import csv, re
from pathlib import Path
from cuisine_assistant.semantic_query.models import SemanticDishQuery


class CsvSemanticQueryTermRepository:
    """Loads semantic query terms from the active knowledge-base bundle."""

    def __init__(self, path):
        self._path = Path(path)

    def terms(self, language="en"):
        with self._path.open(encoding="utf-8-sig", newline="") as source:
            rows = [
                r
                for r in csv.DictReader(source)
                if r.get("enabled", "true").casefold() in {"true", "1", "yes"}
                and r.get("language", "en") == language
            ]
        return tuple(
            sorted(rows, key=lambda r: (-int(r.get("priority") or 0), -len(r["term"])))
        )


class DataDrivenSemanticQuestionParser:
    """Extracts category and dish-type constraints from configured terms."""

    def __init__(self, repository):
        self._terms = repository.terms()

    def parse(self, text, cuisine_ontology_id=None, ingredient_ontology_ids=()):
        normalized = " ".join(text.casefold().split())
        categories = []
        dish_types = []
        for row in self._terms:
            term = " ".join(row["term"].casefold().split())
            if not re.search(
                rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", normalized
            ):
                continue
            target = row["target_kind"].strip()
            identifier = row["target_id"].strip()
            if target == "ingredient_category" and identifier not in categories:
                categories.append(identifier)
            if target == "dish_type" and identifier not in dish_types:
                dish_types.append(identifier)
        return SemanticDishQuery(
            cuisine_ontology_id,
            tuple(ingredient_ontology_ids),
            tuple(categories),
            tuple(dish_types),
        )
