from __future__ import annotations

from pathlib import Path

from rdflib import Graph, Namespace, OWL, RDF, RDFS

from cuisine_assistant.reasoning import (
    RdfLibSemanticRuleReasoner,
    default_cuisine_rules,
)


def test_materializes_supported_dish_categories(tmp_path: Path) -> None:
    """Verifies the controlled SWRL subset derives expected dish types."""
    base = "http://example.org/cuisine#"
    ns = Namespace(base)
    graph = Graph()
    graph.add((ns.Dish, RDF.type, OWL.Class))
    graph.add((ns.MainCourse, RDF.type, OWL.Class))
    graph.add((ns.MainCourse, RDFS.subClassOf, ns.Dish))
    graph.add((ns.Spice, RDF.type, OWL.Class))
    graph.add((ns.Meat, RDF.type, OWL.Class))
    graph.add((ns.DairyProduct, RDF.type, OWL.Class))
    graph.add((ns.ChickenPaprikash, RDF.type, ns.MainCourse))
    graph.add((ns.ChickenPaprikash, ns.hasIngredient, ns.Paprika))
    graph.add((ns.ChickenPaprikash, ns.hasIngredient, ns.Chicken))
    graph.add((ns.ChickenPaprikash, ns.hasIngredient, ns.SourCream))
    graph.add((ns.Paprika, RDF.type, ns.Spice))
    graph.add((ns.Chicken, RDF.type, ns.Meat))
    graph.add((ns.SourCream, RDF.type, ns.DairyProduct))
    ontology = tmp_path / "cuisine.rdf"
    report = tmp_path / "inference_report.csv"
    graph.serialize(ontology, format="xml")

    result = RdfLibSemanticRuleReasoner(
        default_cuisine_rules()
    ).materialize(ontology, report, base)

    materialized = Graph()
    materialized.parse(ontology, format="xml")
    assert (ns.ChickenPaprikash, RDF.type, ns.SpiceBasedDish) in materialized
    assert (ns.ChickenPaprikash, RDF.type, ns.MeatContainingDish) in materialized
    assert (ns.ChickenPaprikash, RDF.type, ns.DairyContainingDish) in materialized
    assert result.inferred_triple_count == 3
    assert report.is_file()


def test_reasoner_is_idempotent(tmp_path: Path) -> None:
    """Verifies a second reasoning pass does not duplicate inferred facts."""
    base = "http://example.org/cuisine#"
    ns = Namespace(base)
    graph = Graph()
    graph.add((ns.Dish, RDF.type, OWL.Class))
    graph.add((ns.Spice, RDF.type, OWL.Class))
    graph.add((ns.TestDish, RDF.type, ns.Dish))
    graph.add((ns.TestDish, ns.hasIngredient, ns.Paprika))
    graph.add((ns.Paprika, RDF.type, ns.Spice))
    ontology = tmp_path / "cuisine.rdf"
    report = tmp_path / "inference_report.csv"
    graph.serialize(ontology, format="xml")
    reasoner = RdfLibSemanticRuleReasoner(default_cuisine_rules())

    first = reasoner.materialize(ontology, report, base)
    second = reasoner.materialize(ontology, report, base)

    assert first.inferred_triple_count == 1
    assert second.inferred_triple_count == 0
