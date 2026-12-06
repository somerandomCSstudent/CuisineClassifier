from __future__ import annotations

import csv
import json
from pathlib import Path

from rdflib import Graph, Namespace, OWL, RDF, RDFS

from scripts.package_curated_knowledge_base import (
    BundleSource,
    CuratedKnowledgeBasePackager,
)


def write_csv(
    path: Path,
    headers: list[str],
    rows: list[list[str]],
) -> None:
    """Writes one source CSV fixture for packager tests."""
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as target:
        writer = csv.writer(target)
        writer.writerow(headers)
        writer.writerows(rows)


def create_source_project(root: Path) -> None:
    """Creates curated source files with one reasoner-compatible dish."""
    ontology = (
        root
        / "ontology"
        / "cuisine.rdf"
    )
    ontology.parent.mkdir(parents=True)

    graph = Graph()
    namespace = Namespace(
        "http://example.org/cuisine#"
    )

    graph.add(
        (
            namespace.Dish,
            RDF.type,
            OWL.Class,
        )
    )
    graph.add(
        (
            namespace.MainCourse,
            RDF.type,
            OWL.Class,
        )
    )
    graph.add(
        (
            namespace.MainCourse,
            RDFS.subClassOf,
            namespace.Dish,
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
            namespace.TomatoDish,
            RDF.type,
            namespace.MainCourse,
        )
    )
    graph.add(
        (
            namespace.TomatoDish,
            namespace.hasIngredient,
            namespace.Tomato,
        )
    )
    graph.add(
        (
            namespace.Tomato,
            RDF.type,
            namespace.Spice,
        )
    )

    graph.serialize(
        ontology,
        format="xml",
    )

    processed = (
        root
        / "data"
        / "processed"
    )

    files = {
        "ingredients.csv": (
            [
                "ingredient_id",
                "canonical_name",
                "ontology_id",
            ],
            [
                [
                    "tomato",
                    "tomato",
                    "Tomato",
                ]
            ],
        ),
        "ingredient_aliases.csv": (
            [
                "ingredient_id",
                "alias",
            ],
            [
                [
                    "tomato",
                    "tomatoes",
                ]
            ],
        ),
        "cuisines.csv": (
            [
                "cuisine_id",
                "name",
                "ontology_id",
            ],
            [
                [
                    "italian",
                    "Italian cuisine",
                    "ItalianCuisine",
                ]
            ],
        ),
        "cuisine_aliases.csv": (
            [
                "cuisine_id",
                "alias",
            ],
            [
                [
                    "italian",
                    "italian food",
                ]
            ],
        ),
        "cuisine_ingredients.csv": (
            [
                "cuisine_id",
                "ingredient_id",
                "typicality_score",
            ],
            [
                [
                    "italian",
                    "tomato",
                    "1.0",
                ]
            ],
        ),
        "dishes.csv": (
            [
                "dish_id",
                "name",
                "cuisine_id",
                "ontology_id",
            ],
            [
                [
                    "tomato_dish",
                    "Tomato Dish",
                    "italian",
                    "TomatoDish",
                ]
            ],
        ),
        "dish_ingredients.csv": (
            [
                "dish_id",
                "ingredient_id",
            ],
            [
                [
                    "tomato_dish",
                    "tomato",
                ]
            ],
        ),
        "recipes.csv": (
            [
                "recipe_id",
                "dish_id",
                "cuisine_id",
            ],
            [
                [
                    "r1",
                    "tomato_dish",
                    "italian",
                ]
            ],
        ),
        "search_index.csv": (
            [
                "normalized_term",
                "entity_type",
                "entity_id",
            ],
            [
                [
                    "tomatoes",
                    "ingredient",
                    "tomato",
                ]
            ],
        ),
    }

    for name, (
        headers,
        rows,
    ) in files.items():
        write_csv(
            processed / name,
            headers,
            rows,
        )


def test_packages_complete_bundle_and_generates_counts(
    tmp_path: Path,
) -> None:
    """Verifies curated files and reasoning metadata are generated."""
    create_source_project(tmp_path)

    destination = (
        tmp_path
        / "knowledge_bases"
        / "curated"
    )

    CuratedKnowledgeBasePackager(
        BundleSource(tmp_path),
        destination,
        "http://example.org/cuisine#",
    ).package()

    expected = {
        "knowledge_base.json",
        "cuisine.rdf",
        "inference_report.csv",
        "ingredients.csv",
        "ingredient_aliases.csv",
        "cuisines.csv",
        "cuisine_aliases.csv",
        "cuisine_ingredients.csv",
        "dishes.csv",
        "dish_ingredients.csv",
        "recipes.csv",
        "search_index.csv",
    }

    assert {
        path.name
        for path in destination.iterdir()
    } == expected

    manifest = json.loads(
        (
            destination
            / "knowledge_base.json"
        ).read_text(encoding="utf-8")
    )

    assert manifest["counts"]["dish_count"] == 1
    assert (
        manifest["counts"]["ingredient_count"]
        == 1
    )
    assert (
        manifest["counts"]["cuisine_count"]
        == 1
    )
    assert manifest["counts"]["triple_count"] > 1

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
        == 1
    )

    report_text = (
        destination / "inference_report.csv"
    ).read_text(encoding="utf-8")

    assert "R1" in report_text
    assert "TomatoDish" in report_text
    assert "SpiceBasedDish" in report_text


def test_fails_without_required_source_file(
    tmp_path: Path,
) -> None:
    """Verifies incomplete sources never replace the destination."""
    create_source_project(tmp_path)

    (
        tmp_path
        / "data"
        / "processed"
        / "recipes.csv"
    ).unlink()

    destination = (
        tmp_path
        / "knowledge_bases"
        / "curated"
    )

    try:
        CuratedKnowledgeBasePackager(
            BundleSource(tmp_path),
            destination,
            "http://example.org/cuisine#",
        ).package()
    except FileNotFoundError as error:
        assert "recipes.csv" in str(error)
    else:
        raise AssertionError(
            "Expected missing source file "
            "to stop packaging"
        )

    assert not destination.exists()