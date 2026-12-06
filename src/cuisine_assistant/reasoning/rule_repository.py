from __future__ import annotations
import json
from pathlib import Path
from cuisine_assistant.reasoning.models import (
    SemanticAtom,
    SemanticAtomType,
    SemanticRule,
)


class JsonSemanticRuleRepository:
    """Loads validated positive graph rules from a bundle JSON file."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    def load_rules(self) -> tuple[SemanticRule, ...]:
        document = json.loads(self._path.read_text(encoding="utf-8-sig"))
        if document.get("schema_version") != "1.0":
            raise ValueError("Unsupported semantic rule schema version")
        rules = tuple(
            self._map(x) for x in document.get("rules", ()) if x.get("enabled", True)
        )
        ids = tuple(x.rule_id for x in rules)
        if len(ids) != len(set(ids)):
            raise ValueError("Semantic rule IDs must be unique")
        return rules

    @staticmethod
    def _atom(value: dict) -> SemanticAtom:
        return SemanticAtom(
            SemanticAtomType(value["type"]),
            value["predicate"].strip(),
            tuple(value["arguments"]),
        )

    @classmethod
    def _map(cls, value: dict) -> SemanticRule:
        return SemanticRule(
            value["rule_id"].strip(),
            value["name"].strip(),
            tuple(cls._atom(x) for x in value["body"]),
            tuple(cls._atom(x) for x in value["head"]),
            value.get("description", "").strip(),
            value.get("enabled", True),
        )
