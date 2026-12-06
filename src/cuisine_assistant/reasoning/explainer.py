from __future__ import annotations
import csv
from pathlib import Path
from rdflib import Graph,Namespace,RDF,RDFS
from cuisine_assistant.reasoning.inference_report import CsvInferenceReportRepository
from cuisine_assistant.reasoning.models import SemanticInferenceExplanation
from cuisine_assistant.reasoning.ports import SemanticInferenceExplainer
class RdfLibSemanticInferenceExplainer(SemanticInferenceExplainer):
    """Builds dish explanations from the materialized graph and provenance report."""
    def __init__(
    self,
    ontology_path,
    dishes_csv,
    inference_report_path,
    ontology_base_iri,
    local_source_path=None,
):
        self._graph=Graph(); 
        self._graph.parse(Path(ontology_path),format="xml"); 
        self._ns=Namespace(ontology_base_iri); 
        self._facts=CsvInferenceReportRepository().read(inference_report_path); 
        self._source=local_source_path
        with Path(dishes_csv).open(
            encoding="utf-8-sig",
            newline="",
        ) as source:

            rows = tuple(csv.DictReader(source))

            self._dishes = {
                row["dish_id"]: (
                    row["ontology_id"],
                    row["name"],
                )
                for row in rows
            }

            self._dish_names = {
                row["name"].strip().lower(): row["dish_id"]
                for row in rows
            }
    
    def explain_dish(self, dish_query):

        lookup = dish_query.strip()

        if lookup not in self._dishes:

            lookup = self._dish_names.get(
                lookup.lower(),
                lookup,
            )

        if lookup not in self._dishes:

            for name, dish_id in self._dish_names.items():

                if lookup.lower() in name:

                    lookup = dish_id
                    break

        if lookup not in self._dishes:
            return None

        oid, name = self._dishes[lookup]

        entity = self._ns[oid]

        asserted = []
        categories = []

        for predicate, obj in self._graph.predicate_objects(entity):

            asserted.append(
                f"{oid} "
                f"{self._local(predicate)} "
                f"{self._local(obj)}"
            )

            if predicate == self._ns.hasIngredient:

                categories.extend(
                    self._local(t)
                    for t in self._graph.objects(
                        obj,
                        RDF.type,
                    )
                )

        inferred = tuple(
            fact
            for fact in self._facts
            if fact.subject_id == oid
        )

        return SemanticInferenceExplanation(
            lookup,
            name,
            tuple(sorted(asserted)),
            tuple(sorted(set(categories))),
            inferred,
            self._source,
        )
    
    @staticmethod
    def _local(value):
        text=str(value); return text.rsplit("#",1)[-1] if "#" in text else text.rstrip("/").rsplit("/",1)[-1]
