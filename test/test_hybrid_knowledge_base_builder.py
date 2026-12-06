from __future__ import annotations

import csv
import json
from pathlib import Path
from types import SimpleNamespace

from rdflib import Graph, Namespace, OWL, RDF, RDFS

from cuisine_assistant.knowledge_base.hybrid_builder import (
    HybridKnowledgeBaseBuilder,
)


def write_csv(
    path: Path,
    headers,
    rows,
) -> None:
    """Writes one bundle CSV fixture."""
    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as target:
        writer = csv.writer(target)
        writer.writerow(headers)
        writer.writerows(rows)


def create_bundle(
    root: Path,
    identifier: str,
    canonical_name: str,
):
    """Creates a minimal complete bundle consumed by the hybrid builder."""
    root.mkdir(parents=True)

    write_csv(
        root / "ingredients.csv",
        (
            "ingredient_id",
            "canonical_name",
            "ontology_id",
        ),
        (
            (
                "tomato",
                canonical_name,
                "Tomato",
            ),
        ),
    )

    write_csv(
        root / "ingredient_aliases.csv",
        (
            "alias_id",
            "ingredient_id",
            "alias",
        ),
        (
            (
                f"{identifier}_a",
                "tomato",
                "tomatoes",
            ),
        ),
    )

    write_csv(
        root / "cuisines.csv",
        (
            "cuisine_id",
            "name",
            "ontology_id",
        ),
        (
            (
                "italian",
                "Italian cuisine",
                "ItalianCuisine",
            ),
        ),
    )

    write_csv(
        root / "cuisine_aliases.csv",
        (
            "alias_id",
            "cuisine_id",
            "alias",
        ),
        (
            (
                f"{identifier}_c",
                "italian",
                "Italian food",
            ),
        ),
    )

    write_csv(
        root / "cuisine_ingredients.csv",
        (
            "cuisine_id",
            "ingredient_id",
            "typicality_score",
        ),
        (
            (
                "italian",
                "tomato",
                "1.0",
            ),
        ),
    )

    dish_id = f"{identifier}_dish"
    ontology_id = (
        f"{identifier.title()}Dish"
    )

    write_csv(
        root / "dishes.csv",
        (
            "dish_id",
            "name",
            "cuisine_id",
            "ontology_id",
        ),
        (
            (
                dish_id,
                f"{identifier} Dish",
                "italian",
                ontology_id,
            ),
        ),
    )

    write_csv(
        root / "dish_ingredients.csv",
        (
            "dish_id",
            "ingredient_id",
        ),
        (
            (
                dish_id,
                "tomato",
            ),
        ),
    )

    write_csv(
        root / "recipes.csv",
        (
            "recipe_id",
            "dish_id",
            "cuisine_id",
        ),
        (
            (
                f"{identifier}_r",
                dish_id,
                "italian",
            ),
        ),
    )

    write_csv(
        root / "search_index.csv",
        (
            "normalized_term",
            "entity_type",
            "entity_id",
        ),
        (
            (
                "tomato",
                "ingredient",
                "tomato",
            ),
        ),
    )

    base_iri = (
        f"http://example.org/{identifier}#"
    )
    namespace = Namespace(base_iri)

    graph = Graph()
    graph.add(
        (
            namespace.Dish,
            RDF.type,
            OWL.Class,
        )
    )
    graph.add(
        (
            namespace.Ingredient,
            RDF.type,
            OWL.Class,
        )
    )
    graph.add(
        (
            namespace.Spice,
            RDF.type,
            OWL.Class,
        )
    )
    graph.add(
        (
            namespace.Spice,
            RDFS.subClassOf,
            namespace.Ingredient,
        )
    )
    graph.add(
        (
            namespace.Tomato,
            RDF.type,
            namespace.Spice,
        )
    )
    graph.add(
        (
            namespace[ontology_id],
            RDF.type,
            namespace.Dish,
        )
    )
    graph.add(
        (
            namespace[ontology_id],
            namespace.hasIngredient,
            namespace.Tomato,
        )
    )

    graph.serialize(
        root / "cuisine.rdf",
        format="xml",
    )

    (
        root / "knowledge_base.json"
    ).write_text(
        "{}",
        encoding="utf-8",
    )

    paths = SimpleNamespace(
        root=root,
        ontology=root / "cuisine.rdf",
    )
    metadata = SimpleNamespace(
        knowledge_base_id=identifier,
        ontology_base_iri=base_iri,
    )

    return SimpleNamespace(
        metadata=metadata,
        paths=paths,
    )


def test_curated_records_override_imported_records(
    tmp_path: Path,
) -> None:
    """Verifies curated values override imported records with stable IDs."""
    curated = create_bundle(
        tmp_path / "curated",
        "curated",
        "curated tomato",
    )
    imported = create_bundle(
        tmp_path / "world",
        "world",
        "imported tomato",
    )
    destination = tmp_path / "hybrid"

    HybridKnowledgeBaseBuilder().build(
        curated,
        imported,
        destination,
        ontology_base_iri=(
            "urn:cuisine:hybrid#"
        ),
    )

    with (
        destination / "ingredients.csv"
    ).open(
        encoding="utf-8",
        newline="",
    ) as source:
        rows = list(csv.DictReader(source))

    assert (
        rows[0]["canonical_name"]
        == "curated tomato"
    )

    with (
        destination / "dishes.csv"
    ).open(
        encoding="utf-8",
        newline="",
    ) as source:
        dishes = list(csv.DictReader(source))

    assert {
        row["dish_id"]
        for row in dishes
    } == {
        "curated_dish",
        "world_dish",
    }


def test_creates_complete_image_free_hybrid_bundle(
    tmp_path: Path,
) -> None:
    """Verifies the hybrid bundle and reasoning metadata are generated."""
    curated = create_bundle(
        tmp_path / "curated",
        "curated",
        "tomato",
    )
    imported = create_bundle(
        tmp_path / "world",
        "world_cuisines",
        "tomato",
    )
    destination = tmp_path / "hybrid"

    HybridKnowledgeBaseBuilder().build(
        curated,
        imported,
        destination,
        ontology_base_iri=(
            "urn:cuisine:hybrid#"
        ),
    )

    assert (
        len(tuple(destination.iterdir()))
        == 12
    )
    assert (
        destination / "inference_report.csv"
    ).is_file()

    manifest = json.loads(
        (
            destination
            / "knowledge_base.json"
        ).read_text(encoding="utf-8")
    )

    assert (
        manifest["knowledge_base_id"]
        == "hybrid"
    )
    assert (
        manifest["merge"]["conflict_policy"]
        == "curated_wins"
    )
    assert (
        manifest["merge"]["images_included"]
        is False
    )
    assert manifest["counts"]["dish_count"] == 2

    assert manifest["reasoning"]["strategy"] == (
        "rdf_rule_based"
    )
    assert (
        manifest["reasoning"]["materialized"]
        is True
    )
    assert (
        manifest["reasoning"][
            "inferred_triple_count"
        ]
        >= 1
    )


def test_cuisine_ingredient_relations_are_unique(
    tmp_path: Path,
) -> None:
    """Verifies hybrid typicality relations have unique composite keys."""
    curated = create_bundle(
        tmp_path / "curated",
        "curated",
        "curated tomato",
    )
    imported = create_bundle(
        tmp_path / "world",
        "world",
        "imported tomato",
    )
    destination = tmp_path / "hybrid"

    HybridKnowledgeBaseBuilder().build(
        curated,
        imported,
        destination,
        ontology_base_iri=(
            "urn:cuisine:hybrid#"
        ),
    )

    path = (
        destination
        / "cuisine_ingredients.csv"
    )

    with path.open(
        encoding="utf-8-sig",
        newline="",
    ) as source:
        rows = list(csv.DictReader(source))

    keys = [
        (
            row["cuisine_id"],
            row["ingredient_id"],
        )
        for row in rows
    ]

    assert len(keys) == len(set(keys))
    assert keys == [
        (
            "italian",
            "tomato",
        )
    ]


def test_preserves_curated_ingredient_categories_for_reasoning(
    tmp_path: Path,
) -> None:
    """Verifies curated semantic types support hybrid dish inference."""
    curated = create_bundle(
        tmp_path / "curated",
        "curated",
        "tomato",
    )
    imported = create_bundle(
        tmp_path / "world",
        "world",
        "tomato",
    )
    destination = tmp_path / "hybrid"

    HybridKnowledgeBaseBuilder().build(
        curated,
        imported,
        destination,
        ontology_base_iri=(
            "urn:cuisine:hybrid#"
        ),
    )

    graph = Graph()
    graph.parse(
        destination / "cuisine.rdf",
        format="xml",
    )
    namespace = Namespace(
        "urn:cuisine:hybrid#"
    )

    assert (
        namespace.Tomato,
        RDF.type,
        namespace.Spice,
    ) in graph

    assert (
        namespace.CuratedDish,
        RDF.type,
        namespace.SpiceBasedDish,
    ) in graph

    assert (
        namespace.WorldDish,
        RDF.type,
        namespace.SpiceBasedDish,
    ) in graph