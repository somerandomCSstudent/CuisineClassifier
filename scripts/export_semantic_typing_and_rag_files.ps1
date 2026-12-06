param(
    [string]$ProjectRoot = (Get-Location).Path,
    [string]$OutputFile = "semantic_typing_and_rag_files.txt"
)

$ErrorActionPreference = "Stop"

# Files required for semantic ingredient typing, semantic reasoning,
# natural-language semantic queries, retrieval, RAG, CLI, and testing.
$RelativePaths = @(
    # -----------------------------------------------------------------
    # Importing and textual data processing
    # -----------------------------------------------------------------
    "src/cuisine_assistant/importing/models.py"
    "src/cuisine_assistant/importing/ports.py"
    "src/cuisine_assistant/importing/description_ingredient_extractor.py"
    "src/cuisine_assistant/importing/world_cuisines_mapper.py"
    "src/cuisine_assistant/importing/cuisine_alias_enriching_mapper.py"
    "src/cuisine_assistant/importing/default_importer.py"
    "src/cuisine_assistant/importing/bundle_builder.py"
    "src/cuisine_assistant/importing/__init__.py"

    # -----------------------------------------------------------------
    # NLP components
    # -----------------------------------------------------------------
    "src/cuisine_assistant/nlp/normalizer.py"
    "src/cuisine_assistant/nlp/alias_extractor.py"
    "src/cuisine_assistant/nlp/composite_extractor.py"
    "src/cuisine_assistant/nlp/ingredient_line_parser.py"
    "src/cuisine_assistant/nlp/lexical_cuisine_preference_extractor.py"
    "src/cuisine_assistant/nlp/spacy_extractor.py"
    "src/cuisine_assistant/nlp/structured_extractor.py"
    "src/cuisine_assistant/nlp/__init__.py"

    # -----------------------------------------------------------------
    # Domain models and ports
    # -----------------------------------------------------------------
    "src/cuisine_assistant/domain/models.py"
    "src/cuisine_assistant/domain/ports.py"

    # -----------------------------------------------------------------
    # Catalogs and entity linking
    # -----------------------------------------------------------------
    "src/cuisine_assistant/catalog/csv_ingredient_catalog.py"
    "src/cuisine_assistant/catalog/csv_cuisine_preference_catalog.py"
    "src/cuisine_assistant/catalog/csv_dish_catalog.py"
    "src/cuisine_assistant/linking/ingredient_entity_linker.py"

    # -----------------------------------------------------------------
    # Curated semantic source data
    # -----------------------------------------------------------------
    "data/processed/ingredients.csv"
    "data/processed/ingredient_aliases.csv"
    "data/processed/cuisines.csv"
    "data/processed/cuisine_aliases.csv"
    "data/processed/dishes.csv"
    "data/processed/dish_ingredients.csv"
    "data/processed/recipes.csv"

    # -----------------------------------------------------------------
    # Application use cases
    # -----------------------------------------------------------------
    "src/cuisine_assistant/application/ask_cuisine_question.py"
    "src/cuisine_assistant/application/search_recipes.py"
    "src/cuisine_assistant/application/explain_semantic_inference.py"
    "src/cuisine_assistant/application/__init__.py"

    # -----------------------------------------------------------------
    # Recipe retrieval
    # -----------------------------------------------------------------
    "src/cuisine_assistant/retrieval/models.py"
    "src/cuisine_assistant/retrieval/ports.py"
    "src/cuisine_assistant/retrieval/csv_recipe_document_repository.py"
    "src/cuisine_assistant/retrieval/bm25_recipe_retriever.py"
    "src/cuisine_assistant/retrieval/embedding_recipe_retriever.py"
    "src/cuisine_assistant/retrieval/hybrid_recipe_retriever.py"
    "src/cuisine_assistant/retrieval/__init__.py"
    "src/cuisine_assistant/retrieval_factory.py"
    "src/cuisine_assistant/retrieval_strategy.py"

    # -----------------------------------------------------------------
    # Knowledge-base models, builders, loading, and validation
    # -----------------------------------------------------------------
    "src/cuisine_assistant/knowledge_base/models.py"
    "src/cuisine_assistant/knowledge_base/manifest_loader.py"
    "src/cuisine_assistant/knowledge_base/consistency_validator.py"
    "src/cuisine_assistant/knowledge_base/hybrid_builder.py"

    "scripts/package_curated_knowledge_base.py"
    "scripts/build_world_cuisines_bundle.py"
    "scripts/build_hybrid_knowledge_base.py"

    # -----------------------------------------------------------------
    # Semantic reasoning
    # -----------------------------------------------------------------
    "src/cuisine_assistant/reasoning/models.py"
    "src/cuisine_assistant/reasoning/ports.py"
    "src/cuisine_assistant/reasoning/default_rules.py"
    "src/cuisine_assistant/reasoning/rdflib_reasoner.py"
    "src/cuisine_assistant/reasoning/inference_report.py"
    "src/cuisine_assistant/reasoning/explainer.py"
    "src/cuisine_assistant/reasoning/noop_reasoner.py"
    "src/cuisine_assistant/reasoning/__init__.py"

    # -----------------------------------------------------------------
    # Knowledge graph adapters
    # -----------------------------------------------------------------
    "src/cuisine_assistant/knowledge_graph/rdflib_repository.py"

    # -----------------------------------------------------------------
    # RAG models, ports, grounding, and answer generation
    # -----------------------------------------------------------------
    "src/cuisine_assistant/rag/models.py"
    "src/cuisine_assistant/rag/ports.py"
    "src/cuisine_assistant/rag/answer_models.py"
    "src/cuisine_assistant/rag/answer_ports.py"
    "src/cuisine_assistant/rag/rdflib_fact_provider.py"
    "src/cuisine_assistant/rag/context_builder.py"
    "src/cuisine_assistant/rag/template_answer_generator.py"
    "src/cuisine_assistant/rag/__init__.py"

    # -----------------------------------------------------------------
    # CLI, bootstrap, and application entry point
    # -----------------------------------------------------------------
    "src/cuisine_assistant/cli/semantic_inference_formatter.py"
    "src/cuisine_assistant/cli/grounded_answer_formatter.py"
    "src/cuisine_assistant/cli/console.py"
    "src/cuisine_assistant/cli/__init__.py"
    "src/cuisine_assistant/bootstrap.py"
    "src/cuisine_assistant/main.py"

    # -----------------------------------------------------------------
    # Importing and NLP tests
    # -----------------------------------------------------------------
    "test/test_description_ingredient_extractor.py"
    "test/test_world_cuisines_record_mapper.py"
    "test/test_textual_import_models.py"
    "test/test_default_textual_knowledge_importer.py"
    "test/test_alias_extractor.py"
    "test/test_ingredient_extraction.py"
    "test/test_lexical_cuisine_preference_extractor.py"

    # -----------------------------------------------------------------
    # Catalog and domain tests
    # -----------------------------------------------------------------
    "test/test_csv_ingredient_catalog.py"
    "test/test_csv_cuisine_preference_catalog.py"
    "test/test_csv_dish_catalog.py"
    "test/test_domain_models.py"

    # -----------------------------------------------------------------
    # Bundle builder tests
    # -----------------------------------------------------------------
    "test/test_imported_knowledge_base_bundle_builder.py"
    "test/test_hybrid_knowledge_base_builder.py"
    "test/test_package_curated_knowledge_base.py"
    "test/test_build_world_cuisines_bundle_script.py"

    # -----------------------------------------------------------------
    # Manifest and validation tests
    # -----------------------------------------------------------------
    "test/test_knowledge_base_manifest_loader.py"
    "test/test_knowledge_base_consistency_validator.py"
    "test/test_knowledge_base_bundle.py"

    # -----------------------------------------------------------------
    # Reasoning tests
    # -----------------------------------------------------------------
    "test/test_rdflib_semantic_rule_reasoner.py"
    "test/test_semantic_inference_formatter.py"

    # -----------------------------------------------------------------
    # Search and retrieval tests
    # -----------------------------------------------------------------
    "test/test_search_recipes.py"
    "test/test_recipe_retriever_factory.py"
    "test/test_bm25_recipe_retriever.py"
    "test/test_embedding_recipe_retriever.py"
    "test/test_hybrid_recipe_retriever.py"
    "test/test_csv_recipe_document_repository.py"
    "test/test_recipe_search_bootstrap.py"

    # -----------------------------------------------------------------
    # RAG and CLI tests
    # -----------------------------------------------------------------
    "test/test_ask_cuisine_question.py"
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

# Remove duplicate paths while preserving the original order.
$UniqueRelativePaths = @(
    $RelativePaths |
        Select-Object -Unique
)

$ResolvedProjectRoot = (
    Resolve-Path -LiteralPath $ProjectRoot
).Path

if ([System.IO.Path]::IsPathRooted($OutputFile)) {
    $ResolvedOutputFile = $OutputFile
}
else {
    $ResolvedOutputFile = Join-Path `
        $ResolvedProjectRoot `
        $OutputFile
}

$OutputDirectory = Split-Path `
    -Parent `
    $ResolvedOutputFile

if (
    $OutputDirectory -and
    -not (
        Test-Path `
            -LiteralPath $OutputDirectory `
            -PathType Container
    )
) {
    New-Item `
        -ItemType Directory `
        -Path $OutputDirectory `
        -Force |
        Out-Null
}

$Utf8WithoutBom = [System.Text.UTF8Encoding]::new(
    $false
)

$Builder = [System.Text.StringBuilder]::new()
$MissingFiles = [System.Collections.Generic.List[string]]::new()
$ReadErrors = [System.Collections.Generic.List[string]]::new()

$FoundCount = 0
$ExportedCharacterCount = 0

[void]$Builder.AppendLine(
    "CuisineClassifier semantic typing and semantic RAG source export"
)
[void]$Builder.AppendLine(
    "Generated at: $([DateTime]::Now.ToString('yyyy-MM-dd HH:mm:ss'))"
)
[void]$Builder.AppendLine(
    "Project root: $ResolvedProjectRoot"
)
[void]$Builder.AppendLine(
    "Requested unique files: $($UniqueRelativePaths.Count)"
)
[void]$Builder.AppendLine("")

foreach ($RelativePath in $UniqueRelativePaths) {
    $NormalizedRelativePath = $RelativePath.Replace(
        "/",
        [System.IO.Path]::DirectorySeparatorChar
    )

    $AbsolutePath = Join-Path `
        $ResolvedProjectRoot `
        $NormalizedRelativePath

    [void]$Builder.AppendLine(
        "================================================================================"
    )
    [void]$Builder.AppendLine(
        "[FILE]: $RelativePath"
    )
    [void]$Builder.AppendLine(
        "[ABSOLUTE PATH]: $AbsolutePath"
    )
    [void]$Builder.AppendLine(
        "================================================================================"
    )

    if (
        Test-Path `
            -LiteralPath $AbsolutePath `
            -PathType Leaf
    ) {
        try {
            $Content = [System.IO.File]::ReadAllText(
                $AbsolutePath,
                [System.Text.Encoding]::UTF8
            )

            [void]$Builder.AppendLine($Content)

            if (
                $Content.Length -gt 0 -and
                -not $Content.EndsWith("`n")
            ) {
                [void]$Builder.AppendLine("")
            }

            $FoundCount++
            $ExportedCharacterCount += $Content.Length
        }
        catch {
            $ErrorMessage = $_.Exception.Message

            [void]$Builder.AppendLine(
                "[READ ERROR]: $ErrorMessage"
            )

            $ReadErrors.Add(
                "$RelativePath :: $ErrorMessage"
            )
        }
    }
    else {
        [void]$Builder.AppendLine(
            "[MISSING FILE]: $RelativePath"
        )

        $MissingFiles.Add($RelativePath)
    }

    [void]$Builder.AppendLine(
        "================================================================================"
    )
    [void]$Builder.AppendLine(
        "[END FILE]: $RelativePath"
    )
    [void]$Builder.AppendLine(
        "================================================================================"
    )
    [void]$Builder.AppendLine("")
}

[void]$Builder.AppendLine(
    "################################################################################"
)
[void]$Builder.AppendLine(
    "[EXPORT SUMMARY]"
)
[void]$Builder.AppendLine(
    "################################################################################"
)
[void]$Builder.AppendLine(
    "Requested unique files: $($UniqueRelativePaths.Count)"
)
[void]$Builder.AppendLine(
    "Successfully exported: $FoundCount"
)
[void]$Builder.AppendLine(
    "Missing files: $($MissingFiles.Count)"
)
[void]$Builder.AppendLine(
    "Read errors: $($ReadErrors.Count)"
)
[void]$Builder.AppendLine(
    "Exported source characters: $ExportedCharacterCount"
)

if ($MissingFiles.Count -gt 0) {
    [void]$Builder.AppendLine("")
    [void]$Builder.AppendLine(
        "[MISSING FILES]"
    )

    foreach ($MissingFile in $MissingFiles) {
        [void]$Builder.AppendLine(
            "- $MissingFile"
        )
    }
}

if ($ReadErrors.Count -gt 0) {
    [void]$Builder.AppendLine("")
    [void]$Builder.AppendLine(
        "[READ ERRORS]"
    )

    foreach ($ReadError in $ReadErrors) {
        [void]$Builder.AppendLine(
            "- $ReadError"
        )
    }
}

[System.IO.File]::WriteAllText(
    $ResolvedOutputFile,
    $Builder.ToString(),
    $Utf8WithoutBom
)

Write-Host ""
Write-Host "Source export completed."
Write-Host "Project root: $ResolvedProjectRoot"
Write-Host "Output file: $ResolvedOutputFile"
Write-Host "Requested unique files: $($UniqueRelativePaths.Count)"
Write-Host "Successfully exported: $FoundCount"
Write-Host "Missing files: $($MissingFiles.Count)"
Write-Host "Read errors: $($ReadErrors.Count)"
Write-Host ""

if ($MissingFiles.Count -gt 0) {
    Write-Host "Missing files:"

    foreach ($MissingFile in $MissingFiles) {
        Write-Host " - $MissingFile"
    }

    Write-Host ""
}

if ($ReadErrors.Count -gt 0) {
    Write-Host "Read errors:"

    foreach ($ReadError in $ReadErrors) {
        Write-Host " - $ReadError"
    }

    Write-Host ""
}