from __future__ import annotations

from pathlib import Path

from rdflib import Graph, Namespace, OWL, RDF, RDFS, URIRef

from cuisine_assistant.reasoning.inference_report import (
    CsvInferenceReportRepository,
)
from cuisine_assistant.reasoning.models import (
    InferredFact,
    ReasoningResult,
    SemanticRule,
)
from cuisine_assistant.reasoning.ports import KnowledgeGraphReasoner


class RdfLibSemanticRuleReasoner(KnowledgeGraphReasoner):
    """Materializes a controlled positive SWRL-style rule subset with RDFLib."""

    STRATEGY = "rdf_rule_based"

    def __init__(
        self,
        rules: tuple[SemanticRule, ...],
        report_repository: CsvInferenceReportRepository | None = None,
    ) -> None:
        if not rules:
            raise ValueError("rules must not be empty")
        rule_ids = tuple(rule.rule_id for rule in rules)
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("rule IDs must be unique")
        self._rules = rules
        self._report_repository = (
            report_repository or CsvInferenceReportRepository()
        )

    def materialize(
        self,
        ontology_path: str | Path,
        inference_report_path: str | Path,
        ontology_base_iri: str,
    ) -> ReasoningResult:
        """Adds inferred dish types and records the supporting fact chain."""
        if not ontology_base_iri.endswith(("#", "/")):
            raise ValueError("ontology_base_iri must end with '#' or '/'")
        graph_path = Path(ontology_path)
        graph = Graph()
        graph.parse(graph_path, format="xml")
        asserted_triple_count = len(graph)
        namespace = Namespace(ontology_base_iri)
        inferred_facts = self._infer(graph, namespace)
        graph.serialize(graph_path, format="xml")
        self._report_repository.write(
            inference_report_path,
            inferred_facts,
        )
        return ReasoningResult(
            strategy=self.STRATEGY,
            asserted_triple_count=asserted_triple_count,
            inferred_triple_count=len(inferred_facts),
            materialized_triple_count=len(graph),
            inferred_facts=inferred_facts,
        )

    def _infer(
        self,
        graph: Graph,
        namespace: Namespace,
    ) -> tuple[InferredFact, ...]:
        has_ingredient = namespace.hasIngredient
        dish_class = namespace.Dish
        results: list[InferredFact] = []
        candidates: list[tuple[str, str, str, str, tuple[str, ...]]] = []
        for dish, ingredient in graph.subject_objects(has_ingredient):
            if not isinstance(dish, URIRef) or not isinstance(
                ingredient,
                URIRef,
            ):
                continue
            if not self._is_instance_of(graph, dish, dish_class):
                continue
            for rule in self._rules:
                ingredient_type = namespace[rule.ingredient_type_id]
                if not self._is_instance_of(
                    graph,
                    ingredient,
                    ingredient_type,
                ):
                    continue
                inferred_type = namespace[rule.inferred_dish_type_id]
                if (dish, RDF.type, inferred_type) in graph:
                    continue
                dish_id = self._local_name(dish)
                ingredient_id = self._local_name(ingredient)
                support = (
                    f"{dish_id} hasIngredient {ingredient_id}",
                    f"{ingredient_id} type {rule.ingredient_type_id}",
                )
                candidates.append(
                    (
                        rule.rule_id,
                        dish_id,
                        rule.inferred_dish_type_id,
                        str(dish),
                        support,
                    )
                )
        for index, candidate in enumerate(
            sorted(candidates),
            start=1,
        ):
            rule_id, dish_id, object_id, dish_iri, support = candidate
            dish = URIRef(dish_iri)
            inferred_type = namespace[object_id]
            graph.add((inferred_type, RDF.type, OWL.Class))
            graph.add((inferred_type, RDFS.subClassOf, dish_class))
            graph.add((dish, RDF.type, inferred_type))
            results.append(
                InferredFact(
                    fact_id=f"I{index}",
                    rule_id=rule_id,
                    subject_id=dish_id,
                    predicate="type",
                    object_id=object_id,
                    supporting_facts=support,
                )
            )
        return tuple(results)

    @classmethod
    def _is_instance_of(
        cls,
        graph: Graph,
        individual: URIRef,
        expected_class: URIRef,
    ) -> bool:
        direct_types = {
            value
            for value in graph.objects(individual, RDF.type)
            if isinstance(value, URIRef)
        }
        if expected_class in direct_types:
            return True
        visited: set[URIRef] = set()
        pending = list(direct_types)
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            parents = {
                value
                for value in graph.objects(current, RDFS.subClassOf)
                if isinstance(value, URIRef)
            }
            if expected_class in parents:
                return True
            pending.extend(parents - visited)
        return False

    @staticmethod
    def _local_name(value: URIRef) -> str:
        text = str(value)
        if "#" in text:
            return text.rsplit("#", 1)[1]
        return text.rstrip("/").rsplit("/", 1)[-1]
