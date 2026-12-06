from __future__ import annotations
import csv, re
from pathlib import Path
from cuisine_assistant.semantic_typing.models import (
    IngredientTypingMatchMode,
    IngredientTypingRule,
    IngredientTypeResolution,
)


class CsvIngredientTypingRuleRepository:
    """Loads ordered ingredient semantic typing rules from CSV."""

    def __init__(self, path: str | Path):
        self._path = Path(path)

    def load_rules(self):
        with self._path.open(encoding="utf-8-sig", newline="") as source:
            rows = csv.DictReader(source)
            rules = []
            for row in rows:
                if row.get("enabled", "true").strip().casefold() not in {
                    "true",
                    "1",
                    "yes",
                }:
                    continue
                category = (row.get("category_id") or "").strip() or None
                rules.append(
                    IngredientTypingRule(
                        row["rule_id"].strip(),
                        row["pattern"].strip(),
                        IngredientTypingMatchMode(row["match_mode"].strip()),
                        category,
                        float(row["confidence"]),
                        int(row["priority"]),
                    )
                )
        return tuple(sorted(rules, key=lambda x: (-x.priority, x.rule_id)))


class RuleBasedIngredientSemanticClassifier:
    """Classifies ingredient text without embedding domain terms in Python code."""

    def __init__(self, rules, minimum_confidence=0.85):
        self._rules = tuple(rules)
        self._minimum = minimum_confidence

    def classify(self, ingredient_id, canonical_text):
        value = self._normalize(canonical_text)
        for rule in self._rules:
            if self._matches(rule, value):
                category = (
                    rule.category_id
                    if rule.confidence >= self._minimum
                    and rule.match_mode is not IngredientTypingMatchMode.ABSTAIN
                    else None
                )
                return IngredientTypeResolution(
                    ingredient_id, category, rule.confidence, rule.rule_id, rule.pattern
                )
        return IngredientTypeResolution(ingredient_id, None, 0.0, None, "")

    @staticmethod
    def _normalize(value):
        return " ".join(re.findall(r"[a-z0-9]+", value.casefold().replace("_", " ")))

    @classmethod
    def _matches(cls, rule, value):
        pattern = cls._normalize(rule.pattern)
        if rule.match_mode in {
            IngredientTypingMatchMode.EXACT,
            IngredientTypingMatchMode.ABSTAIN,
        }:
            return value == pattern
        tokens = value.split()
        if rule.match_mode is IngredientTypingMatchMode.TOKEN:
            return pattern in tokens
        return value.endswith(pattern)
