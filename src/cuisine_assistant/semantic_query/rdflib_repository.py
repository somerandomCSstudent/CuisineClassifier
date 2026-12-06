from __future__ import annotations
import csv
from pathlib import Path
from rdflib import Graph, Namespace, RDF


class RdfLibSemanticDishQueryRepository:
    """Resolves conjunctive semantic dish constraints against RDFLib."""

    def __init__(self, ontology_path, dishes_csv, base_iri):
        self._graph = Graph()
        self._graph.parse(Path(ontology_path), format="xml")
        self._ns = Namespace(base_iri)
        with Path(dishes_csv).open(encoding="utf-8-sig", newline="") as source:
            self._dish_ids = {
                row["ontology_id"].strip(): row["dish_id"].strip()
                for row in csv.DictReader(source)
            }

    def find_dish_ids(self, query):
        candidates = set(self._dish_ids)
        if query.cuisine_ontology_id:
            candidates = {
                d
                for d in candidates
                if (
                    self._ns[d],
                    self._ns.belongsToCuisine,
                    self._ns[query.cuisine_ontology_id],
                )
                in self._graph
            }
        for ingredient in query.required_ingredient_ontology_ids:
            candidates = {
                d
                for d in candidates
                if (self._ns[d], self._ns.hasIngredient, self._ns[ingredient])
                in self._graph
            }
        for category in query.required_ingredient_category_ids:
            candidates = {
                d
                for d in candidates
                if any(
                    (i, RDF.type, self._ns[category]) in self._graph
                    for i in self._graph.objects(self._ns[d], self._ns.hasIngredient)
                )
            }
        for dish_type in query.required_dish_type_ids:
            candidates = {
                d
                for d in candidates
                if (self._ns[d], RDF.type, self._ns[dish_type]) in self._graph
            }
        return tuple(sorted(self._dish_ids[d] for d in candidates))
