param(
    [string]$ProjectRoot = (Get-Location).Path,
    [string]$OutputFile = "generic_semantic_pipeline_context.txt"
)

$ErrorActionPreference = "Stop"

# This list covers:
# A. Ingredient semantic typing
# B. Generic semantic reasoning
# C. Semantic question processing
# and the earlier semantic typing + RDF-aware RAG extension points.
$RelativePaths = @(
    # Project configuration
    "pyproject.toml"

    # Domain models and ports
    "src/cuisine_assistant/domain/models.py"
    "src/cuisine_assistant/domain/ports.py"

    # Import pipeline and World Cuisines mapping
    "src/cuisine_assistant/importing/models.py"
    "src/cuisine_assistant/importing/ports.py"
    "src/cuisine_assistant/importing/description_ingredient_extractor.py"
    "src/cuisine_assistant/importing/world_cuisines_mapper.py"
    "src/cuisine_assistant/importing/cuisine_alias_enriching_mapper.py"
    "src/cuisine_assistant/importing/default_importer.py"
    "src/cuisine_assistant/importing/bundle_builder.py"
    "src/cuisine_assistant/importing/__init__.py"

    # Existing NLP implementation
    "src/cuisine_assistant/nlp/normalizer.py"
    "src/cuisine_assistant/nlp/alias_extractor.py"
    "src/cuisine_assistant/nlp/composite_extractor.py"
    "src/cuisine_assistant/nlp/ingredient_line_parser.py"
    "src/cuisine_assistant/nlp/lexical_cuisine_preference_extractor.py"
    "src/cuisine_assistant/nlp/spacy_extractor.py"
    "src/cuisine_assistant/nlp/structured_extractor.py"
    "src/cuisine_assistant/nlp/__init__.py"

    # Catalogs and linking
    "src/cuisine_assistant/catalog/csv_ingredient_catalog.py"
    "src/cuisine_assistant/catalog/csv_cuisine_preference_catalog.py"
    "src/cuisine_assistant/catalog/csv_dish_catalog.py"
    "src/cuisine_assistant/linking/ingredient_entity_linker.py"

    # Application flows
    "src/cuisine_assistant/application/search_recipes.py"
    "src/cuisine_assistant/application/ask_cuisine_question.py"
    "src/cuisine_assistant/application/explain_semantic_inference.py"
    "src/cuisine_assistant/application/__init__.py"

    # Retrieval - actual project filenames
    "src/cuisine_assistant/retrieval/models.py"
    "src/cuisine_assistant/retrieval/ports.py"
    "src/cuisine_assistant/retrieval/csv_repository.py"
    "src/cuisine_assistant/retrieval/bm25_retriever.py"
    "src/cuisine_assistant/retrieval/embedding_retriever.py"
    "src/cuisine_assistant/retrieval/hybrid_retriever.py"
    "src/cuisine_assistant/retrieval/__init__.py"
    "src/cuisine_assistant/retrieval_factory.py"
    "src/cuisine_assistant/retrieval_strategy.py"

    # Existing knowledge graph adapter
    "src/cuisine_assistant/knowledge_graph/rdflib_repository.py"

    # Knowledge-base bundle model, loading, validation and merging
    "src/cuisine_assistant/knowledge_base/models.py"
    "src/cuisine_assistant/knowledge_base/manifest_loader.py"
    "src/cuisine_assistant/knowledge_base/consistency_validator.py"
    "src/cuisine_assistant/knowledge_base/hybrid_builder.py"
    "src/cuisine_assistant/knowledge_base/__init__.py"

    # Existing reasoning layer
    "src/cuisine_assistant/reasoning/models.py"
    "src/cuisine_assistant/reasoning/ports.py"
    "src/cuisine_assistant/reasoning/default_rules.py"
    "src/cuisine_assistant/reasoning/rdflib_reasoner.py"
    "src/cuisine_assistant/reasoning/inference_report.py"
    "src/cuisine_assistant/reasoning/explainer.py"
    "src/cuisine_assistant/reasoning/noop_reasoner.py"
    "src/cuisine_assistant/reasoning/__init__.py"

    # RAG models, facts, context and answer generation
    "src/cuisine_assistant/rag/models.py"
    "src/cuisine_assistant/rag/ports.py"
    "src/cuisine_assistant/rag/answer_models.py"
    "src/cuisine_assistant/rag/answer_ports.py"
    "src/cuisine_assistant/rag/rdflib_fact_provider.py"
    "src/cuisine_assistant/rag/context_builder.py"
    "src/cuisine_assistant/rag/template_answer_generator.py"
    "src/cuisine_assistant/rag/__init__.py"

    # CLI and composition root
    "src/cuisine_assistant/cli/semantic_inference_formatter.py"
    "src/cuisine_assistant/cli/grounded_answer_formatter.py"
    "src/cuisine_assistant/cli/console.py"
    "src/cuisine_assistant/cli/__init__.py"
    "src/cuisine_assistant/bootstrap.py"
    "src/cuisine_assistant/main.py"

    # Build scripts
    "scripts/package_curated_knowledge_base.py"
    "scripts/build_world_cuisines_bundle.py"
    "scripts/build_hybrid_knowledge_base.py"

    # Source ontology and curated data
    "ontology/cuisine.rdf"
    "data/processed/ingredients.csv"
    "data/processed/ingredient_aliases.csv"
    "data/processed/cuisines.csv"
    "data/processed/cuisine_aliases.csv"
    "data/processed/cuisine_ingredients.csv"
    "data/processed/dishes.csv"
    "data/processed/dish_ingredients.csv"
    "data/processed/recipes.csv"
    "data/processed/search_index.csv"

    # Existing bundle manifests and semantic artifacts, if present
    "knowledge_bases/curated/knowledge_base.json"
    "knowledge_bases/curated/inference_report.csv"
    "knowledge_bases/world_cuisines/knowledge_base.json"
    "knowledge_bases/world_cuisines/inference_report.csv"
    "knowledge_bases/hybrid/knowledge_base.json"
    "knowledge_bases/hybrid/inference_report.csv"

    # Import and NLP tests
    "test/test_description_ingredient_extractor.py"
    "test/test_world_cuisines_record_mapper.py"
    "test/test_textual_import_models.py"
    "test/test_default_textual_knowledge_importer.py"
    "test/test_alias_extractor.py"
    "test/test_ingredient_extraction.py"
    "test/test_lexical_cuisine_preference_extractor.py"

    # Catalog tests
    "test/test_csv_ingredient_catalog.py"
    "test/test_csv_cuisine_preference_catalog.py"
    "test/test_csv_dish_catalog.py"

    # Bundle tests
    "test/test_imported_knowledge_base_bundle_builder.py"
    "test/test_hybrid_knowledge_base_builder.py"
    "test/test_package_curated_knowledge_base.py"
    "test/test_build_world_cuisines_bundle_script.py"
    "test/test_knowledge_base_manifest_loader.py"
    "test/test_knowledge_base_consistency_validator.py"
    "test/test_knowledge_base_bundle.py"

    # Reasoning tests
    "test/test_rdflib_semantic_rule_reasoner.py"
    "test/test_semantic_inference_formatter.py"

    # Retrieval and semantic-question integration tests
    "test/test_search_recipes.py"
    "test/test_ask_cuisine_question.py"
    "test/test_recipe_retriever_factory.py"
    "test/test_bm25_recipe_retriever.py"
    "test/test_embedding_recipe_retriever.py"
    "test/test_hybrid_recipe_retriever.py"
    "test/test_csv_recipe_document_repository.py"
    "test/test_recipe_search_bootstrap.py"

    # RAG and CLI tests
    "test/test_rag_context_builder.py"
    "test/test_rdflib_rag_fact_provider.py"
    "test/test_template_answer_question_fallback.py"
    "test/test_template_grounded_answer_generator.py"
    "test/test_template_grounded_answer_generator_additional.py"
    "test/test_grounded_answer_formatter.py"
    "test/test_grounded_answer_models.py"
    "test/test_question_answer_bootstrap.py"
    "test/test_question_answer_cli.py"
    "test/test_bundle_based_bootstrap.py"
)

$UniquePaths = @($RelativePaths | Select-Object -Unique)
$Root = (Resolve-Path -LiteralPath $ProjectRoot).Path

if ([System.IO.Path]::IsPathRooted($OutputFile)) {
    $OutputPath = $OutputFile
}
else {
    $OutputPath = Join-Path $Root $OutputFile
}

$OutputDirectory = Split-Path -Parent $OutputPath
if ($OutputDirectory -and -not (Test-Path -LiteralPath $OutputDirectory)) {
    New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
}

$Utf8NoBom = [System.Text.UTF8Encoding]::new($false)
$Builder = [System.Text.StringBuilder]::new()
$Missing = [System.Collections.Generic.List[string]]::new()
$ReadErrors = [System.Collections.Generic.List[string]]::new()
$Exported = 0

[void]$Builder.AppendLine("CuisineClassifier generic semantic pipeline source export")
[void]$Builder.AppendLine("Generated at: $([DateTime]::Now.ToString('yyyy-MM-dd HH:mm:ss'))")
[void]$Builder.AppendLine("Project root: $Root")
[void]$Builder.AppendLine("Scope: A) ingredient semantic typing, B) generic reasoning, C) semantic question processing, plus existing RDF-aware RAG work")
[void]$Builder.AppendLine("Requested unique paths: $($UniquePaths.Count)")
[void]$Builder.AppendLine("")

foreach ($RelativePath in $UniquePaths) {
    $SystemRelativePath = $RelativePath.Replace(
        "/",
        [System.IO.Path]::DirectorySeparatorChar
    )
    $AbsolutePath = Join-Path $Root $SystemRelativePath

    [void]$Builder.AppendLine("================================================================================")
    [void]$Builder.AppendLine("[FILE]: $RelativePath")
    [void]$Builder.AppendLine("[ABSOLUTE PATH]: $AbsolutePath")
    [void]$Builder.AppendLine("================================================================================")

    if (Test-Path -LiteralPath $AbsolutePath -PathType Leaf) {
        try {
            $Content = [System.IO.File]::ReadAllText(
                $AbsolutePath,
                [System.Text.Encoding]::UTF8
            )
            [void]$Builder.AppendLine($Content)
            if ($Content.Length -gt 0 -and -not $Content.EndsWith("`n")) {
                [void]$Builder.AppendLine("")
            }
            $Exported++
        }
        catch {
            $Message = $_.Exception.Message
            [void]$Builder.AppendLine("[READ ERROR]: $Message")
            $ReadErrors.Add("$RelativePath :: $Message")
        }
    }
    else {
        [void]$Builder.AppendLine("[MISSING FILE]: $RelativePath")
        $Missing.Add($RelativePath)
    }

    [void]$Builder.AppendLine("================================================================================")
    [void]$Builder.AppendLine("[END FILE]: $RelativePath")
    [void]$Builder.AppendLine("================================================================================")
    [void]$Builder.AppendLine("")
}

# Export a compact inventory as additional context. This includes only paths,
# never __pycache__, .pyc, Git internals, virtual environments, or generated TXT exports.
[void]$Builder.AppendLine("################################################################################")
[void]$Builder.AppendLine("[PROJECT FILE INVENTORY]")
[void]$Builder.AppendLine("################################################################################")

$InventoryRoots = @("src", "scripts", "test", "data", "ontology", "knowledge_bases")
foreach ($InventoryRoot in $InventoryRoots) {
    $InventoryPath = Join-Path $Root $InventoryRoot
    if (-not (Test-Path -LiteralPath $InventoryPath -PathType Container)) {
        continue
    }

    Get-ChildItem -LiteralPath $InventoryPath -File -Recurse |
        Where-Object {
            $_.FullName -notmatch "[\\/]__pycache__[\\/]" -and
            $_.Extension -ne ".pyc" -and
            $_.Extension -ne ".txt" -and
            $_.FullName -notmatch "[\\/]\.git[\\/]" -and
            $_.FullName -notmatch "[\\/]\.venv[\\/]" -and
            $_.FullName -notmatch "[\\/]venv[\\/]"
        } |
        ForEach-Object {
            $RelativeInventoryPath = $_.FullName.Substring($Root.Length).TrimStart("\", "/")
            [void]$Builder.AppendLine($RelativeInventoryPath)
        }
}

[void]$Builder.AppendLine("")
[void]$Builder.AppendLine("################################################################################")
[void]$Builder.AppendLine("[EXPORT SUMMARY]")
[void]$Builder.AppendLine("################################################################################")
[void]$Builder.AppendLine("Requested unique paths: $($UniquePaths.Count)")
[void]$Builder.AppendLine("Successfully exported: $Exported")
[void]$Builder.AppendLine("Missing files: $($Missing.Count)")
[void]$Builder.AppendLine("Read errors: $($ReadErrors.Count)")

if ($Missing.Count -gt 0) {
    [void]$Builder.AppendLine("")
    [void]$Builder.AppendLine("[MISSING FILES]")
    foreach ($Path in $Missing) {
        [void]$Builder.AppendLine("- $Path")
    }
}

if ($ReadErrors.Count -gt 0) {
    [void]$Builder.AppendLine("")
    [void]$Builder.AppendLine("[READ ERRORS]")
    foreach ($ErrorRecord in $ReadErrors) {
        [void]$Builder.AppendLine("- $ErrorRecord")
    }
}

[System.IO.File]::WriteAllText(
    $OutputPath,
    $Builder.ToString(),
    $Utf8NoBom
)

Write-Host ""
Write-Host "Export completed."
Write-Host "Project root: $Root"
Write-Host "Output file: $OutputPath"
Write-Host "Exported files: $Exported"
Write-Host "Missing files: $($Missing.Count)"
Write-Host "Read errors: $($ReadErrors.Count)"

if ($Missing.Count -gt 0) {
    Write-Host ""
    Write-Host "Missing files are listed in the export summary."
}
