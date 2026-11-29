from __future__ import annotations

import ast
from pathlib import Path

from scripts.build_world_cuisines_bundle import (
    parse_arguments,
)


def test_script_module_has_valid_default_record_limit(
    monkeypatch,
) -> None:
    """Verifies the explicit build command defaults to 500 records."""
    monkeypatch.setattr(
        "sys.argv",
        ["build_world_cuisines_bundle.py"],
    )

    arguments = parse_arguments()

    assert arguments.maximum_records == 500


def test_script_is_present_in_expected_location() -> None:
    """Verifies the deliverable provides the documented executable script."""
    project_root = Path(__file__).resolve().parents[1]

    assert (
        project_root
        / "scripts"
        / "build_world_cuisines_bundle.py"
    ).is_file()


def parsed_script() -> ast.Module:
    """Parses the current World Cuisines build script for wiring checks."""
    project_root = Path(__file__).resolve().parents[1]
    script_path = (
        project_root
        / "scripts"
        / "build_world_cuisines_bundle.py"
    )
    return ast.parse(
        script_path.read_text(encoding="utf-8")
    )


def test_build_command_wraps_source_mapper_with_alias_enrichment() -> None:
    """Verifies imported cuisines are enriched before bundle generation."""
    module = parsed_script()
    wrapper_calls = [
        node
        for node in ast.walk(module)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id
        == "CuisineAliasEnrichingRecordMapper"
    ]

    assert len(wrapper_calls) == 1
    wrapper_call = wrapper_calls[0]
    assert len(wrapper_call.args) == 1
    assert isinstance(wrapper_call.args[0], ast.Name)
    assert wrapper_call.args[0].id == "source_mapper"


def test_importer_receives_enriched_record_mapper() -> None:
    """Verifies the importer uses the decorated mapper."""
    module = parsed_script()
    importer_calls = [
        node
        for node in ast.walk(module)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id
        == "DefaultTextualKnowledgeImporter"
    ]

    assert len(importer_calls) == 1
    mapper_keywords = [
        keyword
        for keyword in importer_calls[0].keywords
        if keyword.arg == "record_mapper"
    ]
    assert len(mapper_keywords) == 1
    assert isinstance(mapper_keywords[0].value, ast.Name)
    assert mapper_keywords[0].value.id == "mapper"


def test_source_mapper_receives_description_ingredient_extractor() -> None:
    """Verifies the source mapper receives import-specific extraction."""
    module = parsed_script()
    mapper_calls = [
        node
        for node in ast.walk(module)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "WorldCuisinesRecordMapper"
    ]

    assert len(mapper_calls) == 1
    extractor_keywords = [
        keyword
        for keyword in mapper_calls[0].keywords
        if keyword.arg == "imported_ingredient_extractor"
    ]
    assert len(extractor_keywords) == 1
    extractor_call = extractor_keywords[0].value
    assert isinstance(extractor_call, ast.Call)
    assert isinstance(extractor_call.func, ast.Name)
    assert (
        extractor_call.func.id
        == "RuleBasedDescriptionIngredientExtractor"
    )
