from __future__ import annotations

import csv
from pathlib import Path

from rdflib import Graph, RDF, RDFS, URIRef

from cuisine_assistant.reasoning.inference_report import (
    CsvInferenceReportRepository,
)
from cuisine_assistant.reasoning.models import SemanticInferenceExplanation
from cuisine_assistant.reasoning.ports import SemanticInferenceExplainer


class RdfLibSemanticInferenceExplainer(SemanticInferenceExplainer):
    """Explains materialized semantic inferences for one dish entity."""

    def __init__(
        self,
        ontology_path: str | Path,
        dishes_csv: str | Path,
        ontology_base_iri: str,
        inference_report_path: str | Path,
        *,
        local_source_path: str | None = None,
    ) -> None:
        self._base_iri = ontology_base_iri
        self._local_source_path = local_source_path
        self._graph = Graph()
        self._graph.parse(Path(ontology_path), format="xml")
        self._inferred_facts = CsvInferenceReportRepository().load(
            inference_report_path
        )
        self._dishes = self._load_dishes(Path(dishes_csv))

    def explain(self, dish_query: str) -> SemanticInferenceExplanation | None:
        """Returns asserted and inferred fact chains for a dish name or ID."""
        normalized_query = self._normalize(dish_query)
        if not normalized_query:
            raise ValueError("dish_query must not be empty")
        matched = next(
            (
                row
                for row in self._dishes
                if normalized_query
                in {
                    self._normalize(row.get("dish_id", "")),
                    self._normalize(row.get("name", "")),
                    self._normalize(row.get("ontology_id", "")),
                }
            ),
            None,
        )
        if matched is None:
            return None
        ontology_id = matched["ontology_id"].strip()
        subject = URIRef(self._base_iri + ontology_id)
        asserted_facts: list[str] = []
        ingredient_categories: list[str] = []
        for predicate, obj in sorted(
            self._graph.predicate_objects(subject),
            key=lambda item: (str(item[0]), str(item[1])),
        ):
            predicate_name = self._local_name(predicate)
            object_name = self._display_value(obj)
            if predicate_name in {"belongsToCuisine", "hasIngredient"}:
                asserted_facts.append(
                    f"{ontology_id} {predicate_name} {object_name}"
                )
            if predicate_name == "hasIngredient" and isinstance(obj, URIRef):
                ingredient_id = self._local_name(obj)
                for category in sorted(
                    self._graph.objects(obj, RDF.type),
                    key=str,
                ):
                    category_id = self._local_name(category)
                    if category_id not in {"NamedIndividual", "Ingredient"}:
                        ingredient_categories.append(
                            f"{ingredient_id}: {category_id}"
                        )
        inferred = tuple(
            fact
            for fact in self._inferred_facts
            if fact.subject_id == ontology_id
        )
        return SemanticInferenceExplanation(
            dish_id=matched["dish_id"].strip(),
            dish_name=matched["name"].strip(),
            asserted_facts=tuple(dict.fromkeys(asserted_facts)),
            ingredient_categories=tuple(
                dict.fromkeys(ingredient_categories)
            ),
            inferred_facts=inferred,
            local_source_path=self._local_source_path,
        )

    @staticmethod
    def _load_dishes(path: Path) -> tuple[dict[str, str], ...]:
        with path.open(encoding="utf-8-sig", newline="") as source:
            return tuple(dict(row) for row in csv.DictReader(source))

    def _display_value(self, value) -> str:
        if isinstance(value, URIRef):
            label = next(self._graph.objects(value, RDFS.label), None)
            if label is not None and str(label).strip():
                return str(label).strip()
        return self._local_name(value)

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(value.replace("_", " ").casefold().split())

    @staticmethod
    def _local_name(value) -> str:
        text = str(value)
        if "#" in text:
            return text.rsplit("#", 1)[1]
        return text.rstrip("/").rsplit("/", 1)[-1]
