from __future__ import annotations

import csv
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, RDFS

from cuisine_assistant.rag.models import RagGraphFact
from cuisine_assistant.rag.ports import RagKnowledgeGraphFactProvider

from cuisine_assistant.reasoning import (
    CsvInferenceReportRepository,
)


class RdfLibRagFactProvider(RagKnowledgeGraphFactProvider):
    """Extracts dish, cuisine, ingredient, type, and label facts from RDFLib."""

    def __init__(
        self,
        ontology_path: str | Path,
        dishes_csv: str | Path,
        ontology_base_iri: str,
        *,
        local_source_path: str | None = None,
        inference_report_path: str | Path | None = None,
    ) -> None:
        if local_source_path is not None and not local_source_path.strip():
            raise ValueError("local_source_path must not be blank")
        self._base_iri = ontology_base_iri
        self._local_source_path = local_source_path
        self._graph = Graph()
        self._graph.parse(Path(ontology_path), format="xml")
        self._dish_ontology_ids = self._load_dish_ontology_ids(
            Path(dishes_csv)
        )
        self._inferred_fact_index = {
            (
                fact.subject_id,
                fact.predicate,
                fact.object_id,
            ): fact
            for fact in (
                CsvInferenceReportRepository().load(
                    inference_report_path
                )
                if inference_report_path is not None
                else ()
            )
        }

    def facts_for_dishes(
        self,
        dish_ids: tuple[str, ...],
        maximum_facts: int,
    ) -> tuple[RagGraphFact, ...]:
        """Returns deterministic outgoing facts for selected dish entities."""
        if maximum_facts < 1:
            raise ValueError("maximum_facts must be at least 1")
        facts: list[RagGraphFact] = []
        seen: set[tuple[str, str, str]] = set()
        for dish_id in dish_ids:
            ontology_id = self._dish_ontology_ids.get(dish_id)
            if not ontology_id:
                continue
            subject = URIRef(self._base_iri + ontology_id)
            predicates = (
                URIRef(self._base_iri + "belongsToCuisine"),
                URIRef(self._base_iri + "hasIngredient"),
                RDF.type,
                RDFS.label,
            )
            for predicate in predicates:
                objects = sorted(
                    self._graph.objects(subject, predicate),
                    key=str,
                )
                for obj in objects:
                    predicate_name = self._local_name(str(predicate))
                    object_value = self._display_value(obj)
                    if not object_value.strip():
                        continue
                    signature = (
                        ontology_id,
                        predicate_name,
                        object_value,
                    )
                    if signature in seen:
                        continue
                    seen.add(signature)
                    object_id = (
                        self._local_name(str(obj))
                        if isinstance(obj, URIRef)
                        else object_value
                    )
                    inferred = self._inferred_fact_index.get(
                        (
                            ontology_id,
                            predicate_name,
                            object_id,
                        )
                    )
                    facts.append(
                        RagGraphFact(
                            subject_id=ontology_id,
                            predicate=predicate_name,
                            object_value=object_value,
                            source_iri=str(subject),
                            local_source_path=self._local_source_path,
                            origin=(
                                "inferred"
                                if inferred is not None
                                else "asserted"
                            ),
                            rule_id=(
                                inferred.rule_id
                                if inferred is not None
                                else None
                            ),
                            supporting_fact_descriptions=(
                                inferred.supporting_facts
                                if inferred is not None
                                else ()
                            ),
                        )
                    )
                    if len(facts) >= maximum_facts:
                        return tuple(facts)
        return tuple(facts)

    @staticmethod
    def _load_dish_ontology_ids(path: Path) -> dict[str, str]:
        with path.open(encoding="utf-8-sig", newline="") as source:
            rows = csv.DictReader(source)
            return {
                row["dish_id"].strip(): row["ontology_id"].strip()
                for row in rows
                if row.get("dish_id") and row.get("ontology_id")
            }

    def _display_value(self, value) -> str:
        """Returns a readable non-normalized RDF object value."""
        text = str(value).strip()
        if isinstance(value, URIRef):
            label = next(
                self._graph.objects(value, RDFS.label),
                None,
            )
            if label is not None:
                label_text = str(label).strip()
                if label_text:
                    return label_text
            return self._local_name(text).strip()
        return text

    @staticmethod
    def _local_name(iri: str) -> str:
        if "#" in iri:
            return iri.rsplit("#", 1)[1]
        return iri.rstrip("/").rsplit("/", 1)[-1]
