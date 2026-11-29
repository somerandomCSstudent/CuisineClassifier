
---

## File: `test\__init__.py`

``python

``

---

## File: `test\test_ask_cuisine_question.py`

``python
from __future__ import annotations

from types import SimpleNamespace

import pytest

from cuisine_assistant.application.ask_cuisine_question import (
    AskCuisineQuestionUseCase,
)
from cuisine_assistant.rag import GroundedAnswer, RagContext


class StubSearchRecipesUseCase:
    """Returns a configured recipe-search result and captures the question."""

    def __init__(self, result) -> None:
        self._result = result
        self.received_question: str | None = None

    def execute(self, question: str):
        self.received_question = question
        return self._result


class StubRagContextBuilder:
    """Returns a configured RAG context and captures the search result."""

    def __init__(self, context: RagContext) -> None:
        self._context = context
        self.received_search_result = None

    def build(self, search_result):
        self.received_search_result = search_result
        return self._context


class StubGroundedAnswerGenerator:
    """Returns a configured answer and captures the supplied RAG context."""

    def __init__(self, answer: GroundedAnswer) -> None:
        self._answer = answer
        self.received_context: RagContext | None = None

    def generate(self, context: RagContext) -> GroundedAnswer:
        self.received_context = context
        return self._answer


def test_executes_search_context_and_answer_pipeline() -> None:
    """Verifies the question moves through retrieval, grounding, and generation."""
    search_result = SimpleNamespace(query_text="question")
    context = RagContext(question="What Hungarian dish uses paprika?")
    answer = GroundedAnswer(
        "Chicken Paprikash is supported by the retrieved evidence. [D1]",
        source_recipe_ids=("r001",),
    )
    search = StubSearchRecipesUseCase(search_result)
    builder = StubRagContextBuilder(context)
    generator = StubGroundedAnswerGenerator(answer)
    use_case = AskCuisineQuestionUseCase(search, builder, generator)

    result = use_case.execute(
        "  What Hungarian dish uses paprika?  "
    )

    assert result.question == "What Hungarian dish uses paprika?"
    assert search.received_question == result.question
    assert builder.received_search_result is search_result
    assert generator.received_context is context
    assert result.search_result is search_result
    assert result.context is context
    assert result.answer is answer
    assert result.has_grounded_answer is True


def test_preserves_insufficient_evidence_answer() -> None:
    """Verifies the use case exposes generator abstention without inventing facts."""
    search_result = SimpleNamespace(query_text="unknown")
    context = RagContext(question="Unknown dish question")
    answer = GroundedAnswer(
        "I could not find enough grounded evidence to answer the question.",
        insufficient_evidence=True,
    )
    use_case = AskCuisineQuestionUseCase(
        StubSearchRecipesUseCase(search_result),
        StubRagContextBuilder(context),
        StubGroundedAnswerGenerator(answer),
    )

    result = use_case.execute("Unknown dish question")

    assert result.answer.insufficient_evidence is True
    assert result.has_grounded_answer is False


def test_rejects_blank_question_before_running_dependencies() -> None:
    """Verifies an empty question cannot invoke retrieval or generation."""
    search = StubSearchRecipesUseCase(SimpleNamespace())
    builder = StubRagContextBuilder(RagContext(question="placeholder"))
    generator = StubGroundedAnswerGenerator(GroundedAnswer("placeholder"))
    use_case = AskCuisineQuestionUseCase(search, builder, generator)

    with pytest.raises(ValueError, match="question"):
        use_case.execute("   ")

    assert search.received_question is None
    assert builder.received_search_result is None
    assert generator.received_context is None
``

---

## File: `test\test_baseline.py`

``python
from pathlib import Path

from cuisine_assistant.application.extract_ingredients import ExtractIngredientsUseCase
from cuisine_assistant.nlp.alias_extractor import AliasIngredientExtractor
from cuisine_assistant.nlp.normalizer import EnglishTextNormalizer
from cuisine_assistant.search.lexical_search import CsvLexicalEntitySearch


def build_use_case() -> ExtractIngredientsUseCase:
    root = Path(__file__).resolve().parents[1]
    normalizer = EnglishTextNormalizer()
    search = CsvLexicalEntitySearch(
        root / "data" / "processed" / "ingredient_aliases.csv",
        normalizer,
    )
    return ExtractIngredientsUseCase(AliasIngredientExtractor(normalizer, search))


def test_extracts_longest_aliases() -> None:
    result = build_use_case().execute(
        "Fresh tomatoes, mozzarella and basil with extra virgin olive oil."
    )
    assert [item.matched_ingredient_id for item in result] == [
        "tomato", "mozzarella", "basil", "olive_oil"
    ]
    assert result[0].surface_form == "fresh tomatoes"
    assert result[-1].surface_form == "extra virgin olive oil"


def test_empty_input_returns_empty_list() -> None:
    assert build_use_case().execute("   ") == []
``

---

## File: `test\test_bm25_recipe_retriever.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.retrieval import (
    Bm25RecipeRetriever,
    RecipeDocument,
    RecipeDocumentRepository,
    RecipeSearchQuery,
)


class InMemoryRecipeDocumentRepository(RecipeDocumentRepository):
    """Provides deterministic recipe documents for BM25 retriever tests"""

    def __init__(self) -> None:
        self._documents = (
            RecipeDocument(
                "r1",
                "chicken_paprikash",
                "Traditional Chicken Paprikash",
                "Cook chicken with onion paprika and sour cream.",
                "chicken; onion; paprika; sour cream",
                "Simmer and finish with sour cream.",
                "hungarian",
                "manual",
            ),
            RecipeDocument(
                "r2",
                "thai_chicken_curry",
                "Thai Chicken Curry",
                "Cook chicken with coconut milk and lemongrass.",
                "chicken; coconut milk; lemongrass",
                "Simmer the curry.",
                "thai",
                "manual",
            ),
            RecipeDocument(
                "r3",
                "caprese_salad",
                "Caprese Salad",
                "Combine tomato mozzarella and basil.",
                "tomato; mozzarella; basil",
                "Serve fresh.",
                "italian",
                "manual",
            ),
        )

    def get_by_id(self, recipe_id: str):
        return next(
            (item for item in self._documents if item.recipe_id == recipe_id),
            None,
        )

    def list_all(self):
        return self._documents


def create_retriever(**kwargs) -> Bm25RecipeRetriever:
    """Creates the BM25 retriever with a deterministic document collection"""
    return Bm25RecipeRetriever(
        InMemoryRecipeDocumentRepository(),
        **kwargs,
    )


def test_ranks_most_relevant_recipe_first() -> None:
    """Verifies rare matching terms and title matches influence ranking"""
    result = create_retriever().search(
        RecipeSearchQuery("chicken paprika sour cream", maximum_results=3)
    )

    assert result.best_hit is not None
    assert result.best_hit.document.recipe_id == "r1"
    assert result.best_hit.evidence.matched_terms == (
        "chicken",
        "paprika",
        "sour",
        "cream",
    )


def test_applies_cuisine_filter() -> None:
    """Verifies explicit cuisine constraints exclude other cuisines"""
    result = create_retriever().search(
        RecipeSearchQuery(
            "chicken",
            maximum_results=3,
            cuisine_id="thai",
        )
    )

    assert tuple(hit.document.recipe_id for hit in result.hits) == ("r2",)
    assert result.hits[0].evidence.cuisine_match_score == 1.0


def test_boosts_required_ingredient_coverage() -> None:
    """Verifies semantic ingredient evidence is included in final ranking"""
    result = create_retriever().search(
        RecipeSearchQuery(
            "chicken recipe",
            maximum_results=3,
            required_ingredient_ids=("chicken", "paprika"),
        )
    )

    assert result.best_hit is not None
    assert result.best_hit.document.recipe_id == "r1"
    assert result.best_hit.evidence.matched_ingredient_ids == (
        "chicken",
        "paprika",
    )


def test_returns_only_requested_number_of_hits() -> None:
    """Verifies the retriever respects the query's top-k limit"""
    result = create_retriever().search(
        RecipeSearchQuery("chicken", maximum_results=1)
    )

    assert len(result.hits) == 1
    assert result.hits[0].rank == 1


def test_returns_empty_result_for_unknown_terms() -> None:
    """Verifies unrelated queries do not produce zero-score documents"""
    result = create_retriever().search(
        RecipeSearchQuery("sushi seaweed wasabi")
    )

    assert result.hits == ()


def test_tie_breaking_is_deterministic_by_recipe_id() -> None:
    """Verifies equal-score documents are ordered by stable recipe ID"""
    first = RecipeDocument(
        "r2", "dish_two", "Same", "shared token", "", "", None, "manual"
    )
    second = RecipeDocument(
        "r1", "dish_one", "Same", "shared token", "", "", None, "manual"
    )

    class EqualScoreRepository(RecipeDocumentRepository):
        """Provides equal-score documents in reverse identifier order"""

        def get_by_id(self, recipe_id: str):
            return next(
                (item for item in (first, second) if item.recipe_id == recipe_id),
                None,
            )

        def list_all(self):
            return (first, second)

    result = Bm25RecipeRetriever(EqualScoreRepository()).search(
        RecipeSearchQuery("shared", maximum_results=2)
    )

    assert tuple(hit.document.recipe_id for hit in result.hits) == ("r1", "r2")


def test_rejects_invalid_bm25_configuration() -> None:
    """Verifies BM25 and boost parameters stay within valid ranges"""
    with pytest.raises(ValueError, match="k1"):
        create_retriever(k1=0)
    with pytest.raises(ValueError, match="b"):
        create_retriever(b=1.5)
    with pytest.raises(ValueError, match="title_weight"):
        create_retriever(title_weight=-0.1)
        
def test_tokenizer_ignores_common_query_stop_words() -> None:
    """Verifies generic English query words are excluded from retrieval."""
    tokens = Bm25RecipeRetriever._tokenize(
        "find a dish with chicken and paprika"
    )

    assert tokens == (
        "chicken",
        "paprika",
    )
    
def test_search_evidence_excludes_common_query_stop_words() -> None:
    """Verifies stop words do not appear in BM25 match evidence."""
    result = create_retriever().search(
        RecipeSearchQuery(
            "find a dish with chicken and paprika",
            maximum_results=3,
        )
    )

    assert result.best_hit is not None
    assert result.best_hit.document.recipe_id == "r1"
    assert result.best_hit.evidence.matched_terms == (
        "chicken",
        "paprika",
    )
``

---

## File: `test\test_build_world_cuisines_bundle_script.py`

``python
from __future__ import annotations

from pathlib import Path

from scripts.build_world_cuisines_bundle import parse_arguments


def test_script_module_has_valid_default_record_limit(monkeypatch) -> None:
    """Verifies the explicit build command defaults to the approved 500 records."""
    monkeypatch.setattr(
        "sys.argv",
        ["build_world_cuisines_bundle.py"],
    )

    arguments = parse_arguments()

    assert arguments.maximum_records == 500
    assert arguments.curated_knowledge_base_id == "curated"
    assert arguments.ontology_base_iri.endswith("#")


def test_script_is_present_in_expected_location() -> None:
    """Verifies the deliverable provides the documented executable script."""
    project_root = Path(__file__).resolve().parents[1]

    assert (project_root / "scripts/build_world_cuisines_bundle.py").is_file()
``

---

## File: `test\test_bundle_based_bootstrap.py`

``python
from __future__ import annotations

import csv
import json
from logging import root
from pathlib import Path

from rdflib import Graph, Namespace, OWL, RDF

from cuisine_assistant.bootstrap import (
    ApplicationSettings,
    build_application_container,
)
from cuisine_assistant.knowledge_base import JsonKnowledgeBaseManifestLoader


BASE_IRI = "http://example.org/cuisine#"
CUISINE = Namespace(BASE_IRI)


def write_csv(
    path: Path,
    fieldnames: list[str],
    rows: list[dict[str, object]],
) -> None:
    """Writes one bundle CSV fixture with a deterministic schema."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def create_complete_bundle(root: Path):
    """Creates a complete bundle used by bootstrap integration tests."""
    root.mkdir(parents=True)
    manifest = {
        "knowledge_base_id": "test_bundle",
        "name": "Test Bundle",
        "version": "1.0",
        "source": "test",
        "language": "en",
        "ontology_base_iri": BASE_IRI,
    }
    (root / "knowledge_base.json").write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )

    write_csv(
        root / "ingredients.csv",
        [
            "ingredient_id",
            "canonical_name",
            "ingredient_category",
            "description",
            "ontology_id",
        ],
        [
            {
                "ingredient_id": "tomato",
                "canonical_name": "tomato",
                "ingredient_category": "Vegetable",
                "description": "",
                "ontology_id": "Tomato",
            }
        ],
    )
    write_csv(
        root / "ingredient_aliases.csv",
        [
            "alias_id",
            "ingredient_id",
            "alias",
            "alias_type",
            "language",
            "match_priority",
            "verified",
        ],
        [
            {
                "alias_id": "tomato_1",
                "ingredient_id": "tomato",
                "alias": "tomatoes",
                "alias_type": "plural",
                "language": "en",
                "match_priority": 95,
                "verified": "true",
            }
        ],
    )
    write_csv(
        root / "cuisines.csv",
        [
            "cuisine_id",
            "name",
            "cuisine_group",
            "origin_place_id",
            "description",
            "ontology_id",
        ],
        [
            {
                "cuisine_id": "italian",
                "name": "Italian cuisine",
                "cuisine_group": "EuropeanCuisine",
                "origin_place_id": "italy",
                "description": "",
                "ontology_id": "ItalianCuisine",
            }
        ],
    )
    write_csv(
        root / "cuisine_aliases.csv",
        [
            "alias_id",
            "cuisine_id",
            "alias",
            "alias_type",
            "language",
            "match_priority",
            "verified",
        ],
        [
            {
                "alias_id": "italian_1",
                "cuisine_id": "italian",
                "alias": "italian food",
                "alias_type": "phrase",
                "language": "en",
                "match_priority": 95,
                "verified": "true",
            }
        ],
    )
    write_csv(
        root / "cuisine_ingredients.csv",
        ["cuisine_id", "ingredient_id", "typicality_score"],
        [
            {
                "cuisine_id": "italian",
                "ingredient_id": "tomato",
                "typicality_score": 0.9,
            }
        ],
    )
    write_csv(
        root / "dishes.csv",
        [
            "dish_id",
            "name",
            "dish_category",
            "cuisine_id",
            "description",
            "ontology_id",
        ],
        [
            {
                "dish_id": "tomato_dish",
                "name": "Tomato Dish",
                "dish_category": "MainCourse",
                "cuisine_id": "italian",
                "description": "",
                "ontology_id": "TomatoDish",
            }
        ],
    )
    write_csv(
        root / "dish_ingredients.csv",
        ["dish_id", "ingredient_id"],
        [{"dish_id": "tomato_dish", "ingredient_id": "tomato"}],
    )
    write_csv(
        root / "recipes.csv",
        [
        "recipe_id", "dish_id", "title", "raw_text", "ingredient_text",
        "instruction_text",
        "cuisine_id",
        "data_split",
        "source",
        "source_url",
        "license",
        ],
        [
            {
            "recipe_id": "r1",
            "dish_id": "tomato_dish",
            "title": "Tomato Dish",
            "raw_text": "Cook tomatoes.",
            "ingredient_text": "tomato",
            "instruction_text": "Cook the tomatoes.",
            "cuisine_id": "italian",
            "data_split": "test",
            "source": "test",
            "source_url": "",
            "license": "",
            }
        ],
    )
    write_csv(
        root / "search_index.csv",
        ["normalized_term", "entity_type", "entity_id"],
        [
            {
                "normalized_term": "tomatoes",
                "entity_type": "ingredient",
                "entity_id": "tomato",
            }
        ],
    )

    graph = Graph()
    graph.add((CUISINE.Vegetable, RDF.type, OWL.Class))
    graph.add((CUISINE.Tomato, RDF.type, CUISINE.Vegetable))
    graph.add((CUISINE.TomatoDish, RDF.type, CUISINE.MainCourse))
    graph.add((CUISINE.TomatoDish, CUISINE.hasIngredient, CUISINE.Tomato))
    graph.add(
        (
            CUISINE.TomatoDish,
            CUISINE.belongsToCuisine,
            CUISINE.ItalianCuisine,
        )
    )
    graph.serialize(root / "cuisine.rdf", format="xml")

    return JsonKnowledgeBaseManifestLoader().load(
        root / "knowledge_base.json"
    )


def test_builds_all_use_cases_from_selected_bundle(tmp_path: Path) -> None:
    """Verifies linking, classification, and recommendation use one bundle."""
    bundle = create_complete_bundle(tmp_path / "bundle")

    container = build_application_container(bundle)
    result = container.recommend_dishes.execute(
        "I have tomatoes and I would like Italian food."
    )

    assert container.knowledge_base is bundle
    assert result.recommendation.best_recommendation is not None
    assert (
        result.recommendation.best_recommendation.dish.dish_id
        == "tomato_dish"
    )


def test_settings_validate_scoring_configuration() -> None:
    """Verifies bundle-independent scoring settings reject invalid values."""
    try:
        ApplicationSettings(maximum_recommendations=0)
    except ValueError as error:
        assert "maximum_recommendations" in str(error)
    else:
        raise AssertionError("Expected invalid settings to raise ValueError")

def test_settings_keep_top_three_results_by_default() -> None:
    """Verifies the default result limits remain three."""
    settings = ApplicationSettings()

    assert settings.maximum_predictions == 3
    assert settings.maximum_recommendations == 3
``

---

## File: `test\test_classification_dataset_loader.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.evaluation import JsonClassificationDatasetLoader


def test_loads_labeled_recipe_dataset(tmp_path: Path) -> None:
    """Verifies JSON records are converted into immutable labeled recipes."""
    path = tmp_path / "examples.json"
    path.write_text(
        '[{"recipe_id":"r1","text":"Tomato and basil",'
        '"expected_cuisine_id":"italian"}]',
        encoding="utf-8",
    )

    examples = JsonClassificationDatasetLoader().load(path)

    assert len(examples) == 1
    assert examples[0].expected_cuisine_id == "italian"


def test_rejects_missing_required_field(tmp_path: Path) -> None:
    """Verifies malformed evaluation examples fail with a clear message."""
    path = tmp_path / "examples.json"
    path.write_text('[{"recipe_id":"r1","text":"Tomato"}]', encoding="utf-8")

    with pytest.raises(ValueError, match="expected_cuisine_id"):
        JsonClassificationDatasetLoader().load(path)
``

---

## File: `test\test_classification_result_formatter.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.application import (
    ClassifyRecipeResult,
    LinkIngredientsResult,
)
from cuisine_assistant.cli.classification_result_formatter import (
    ClassificationResultFormatter,
)
from cuisine_assistant.domain.models import (
    ClassificationResult,
    Cuisine,
    CuisinePrediction,
    IngredientEvidence,
)


def create_cuisine(cuisine_id: str, name: str) -> Cuisine:
    """Creates a cuisine fixture for formatter tests."""
    return Cuisine(
        cuisine_id=cuisine_id,
        name=name,
        ontology_id=f"{cuisine_id.title()}Cuisine",
        cuisine_group="TestCuisine",
    )


def create_result() -> ClassifyRecipeResult:
    """Creates three ranked cuisine predictions for formatter tests."""
    return ClassifyRecipeResult(
        linking=LinkIngredientsResult(()),
        classification=ClassificationResult(
            predictions=(
                CuisinePrediction(
                    cuisine=create_cuisine("hungarian", "Hungarian cuisine"),
                    score=0.6833,
                    rank=1,
                    evidence=(
                        IngredientEvidence(
                            ingredient_id="paprika",
                            ingredient_ontology_id="Paprika",
                            weight=0.95,
                            explanation="Paprika supports Hungarian cuisine.",
                        ),
                        IngredientEvidence(
                            ingredient_id="sour_cream",
                            ingredient_ontology_id="SourCream",
                            weight=0.80,
                            explanation="Sour cream supports Hungarian cuisine.",
                        ),
                    ),
                ),
                CuisinePrediction(
                    cuisine=create_cuisine("thai", "Thai cuisine"),
                    score=0.1167,
                    rank=2,
                ),
                CuisinePrediction(
                    cuisine=create_cuisine("italian", "Italian cuisine"),
                    score=0.05,
                    rank=3,
                ),
            ),
            unmatched_ingredients=("gochujang",),
        ),
    )


def test_formats_best_prediction_and_top_three_matches() -> None:
    """Verifies the best answer is highlighted before the top-three ranking."""
    output = ClassificationResultFormatter().format(create_result())

    assert "Most likely cuisine:\nHungarian cuisine" in output
    assert "Classification score: 68.33%" in output
    assert "Top 3 cuisine matches:" in output
    assert "1. Hungarian cuisine: 68.33%" in output
    assert "2. Thai cuisine: 11.67%" in output
    assert "3. Italian cuisine: 5.00%" in output
    assert "Supporting ingredients:" in output
    assert "- paprika: 0.95" in output
    assert "- sour cream: 0.80" in output
    assert "Unmatched ingredients:" in output
    assert "- gochujang" in output


def test_formats_only_available_positive_matches() -> None:
    """Verifies the formatter does not invent missing ranked predictions."""
    result = create_result()
    shortened = ClassifyRecipeResult(
        linking=result.linking,
        classification=ClassificationResult(
            predictions=result.classification.predictions[:2],
        ),
    )

    output = ClassificationResultFormatter().format(shortened)

    assert "Top 2 cuisine matches:" in output
    assert "3. Italian cuisine" not in output


def test_formats_missing_prediction_and_unmatched_ingredients() -> None:
    """Verifies useful output when classification produces no prediction."""
    result = ClassifyRecipeResult(
        linking=LinkIngredientsResult(()),
        classification=ClassificationResult(
            unmatched_ingredients=("unknown ingredient",),
        ),
    )

    output = ClassificationResultFormatter().format(result)

    assert "No cuisine prediction is available." in output
    assert "- unknown ingredient" in output


def test_rejects_invalid_maximum_matches() -> None:
    """Verifies formatter configuration rejects a non-positive result limit."""
    with pytest.raises(ValueError, match="maximum_matches"):
        ClassificationResultFormatter(maximum_matches=0)
``

---

## File: `test\test_classify_recipe.py`

``python
from __future__ import annotations

from collections.abc import Iterable

from cuisine_assistant.application import (
    ClassifyRecipeUseCase,
    LinkIngredientsResult,
)
from cuisine_assistant.domain.models import (
    ClassificationResult,
    Cuisine,
    CuisinePrediction,
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    LinkedIngredient,
    MatchMethod,
)
from cuisine_assistant.domain.ports import CuisineClassifier


class StubLinkIngredientsUseCase:
    """Returns deterministic linking results for use-case tests."""

    def __init__(self, result: LinkIngredientsResult) -> None:
        self._result = result
        self.received_text: str | None = None

    def execute(self, recipe_text: str) -> LinkIngredientsResult:
        self.received_text = recipe_text
        return self._result


class StubCuisineClassifier(CuisineClassifier):
    """Returns deterministic cuisine predictions for use-case tests."""

    def __init__(self, result: ClassificationResult) -> None:
        self._result = result
        self.received_ingredients: tuple[LinkedIngredient, ...] = ()

    def classify(
        self,
        linked_ingredients: Iterable[LinkedIngredient],
    ) -> ClassificationResult:
        self.received_ingredients = tuple(linked_ingredients)
        return self._result


def create_linked_tomato() -> LinkedIngredient:
    """Creates a catalog-linked tomato fixture."""
    extracted = ExtractedIngredient(
        surface_form="tomatoes",
        normalized_text="tomatoes",
        start_char=0,
        end_char=8,
        matched_ingredient_id="tomato",
        match_method=MatchMethod.ALIAS,
        match_score=1.0,
        candidate_ids=("tomato",),
    )
    ingredient = Ingredient(
        ingredient_id="tomato",
        canonical_name="tomato",
        category=IngredientCategory.VEGETABLE,
        ontology_id="Tomato",
    )
    return LinkedIngredient(extracted, ingredient, None)


def create_prediction_result() -> ClassificationResult:
    """Creates a deterministic Italian cuisine prediction."""
    cuisine = Cuisine(
        cuisine_id="italian",
        name="Italian cuisine",
        ontology_id="ItalianCuisine",
        cuisine_group="EuropeanCuisine",
    )
    return ClassificationResult(
        predictions=(
            CuisinePrediction(
                cuisine=cuisine,
                score=0.88,
                rank=1,
            ),
        )
    )


def test_executes_linking_before_classification() -> None:
    linked_tomato = create_linked_tomato()
    linker = StubLinkIngredientsUseCase(
        LinkIngredientsResult(linked_ingredients=(linked_tomato,))
    )
    classifier = StubCuisineClassifier(create_prediction_result())
    use_case = ClassifyRecipeUseCase(linker, classifier)

    result = use_case.execute("Tomatoes with basil")

    assert linker.received_text == "Tomatoes with basil"
    assert classifier.received_ingredients == (linked_tomato,)
    assert result.classification.best_prediction is not None
    assert result.classification.best_prediction.cuisine.cuisine_id == "italian"
    assert result.has_predictions is True


def test_preserves_linking_result_for_explanations() -> None:
    linked_tomato = create_linked_tomato()
    linking_result = LinkIngredientsResult(linked_ingredients=(linked_tomato,))
    use_case = ClassifyRecipeUseCase(
        StubLinkIngredientsUseCase(linking_result),
        StubCuisineClassifier(create_prediction_result()),
    )

    result = use_case.execute("Tomatoes")

    assert result.linking is linking_result
    assert result.linking.catalog_only_count == 1


def test_returns_empty_classification_when_classifier_has_no_prediction() -> None:
    use_case = ClassifyRecipeUseCase(
        StubLinkIngredientsUseCase(LinkIngredientsResult(())),
        StubCuisineClassifier(ClassificationResult()),
    )

    result = use_case.execute("")

    assert result.linking.linked_ingredients == ()
    assert result.classification.predictions == ()
    assert result.has_predictions is False
``

---

## File: `test\test_cuisine_classification_evaluation.py`

``python
from __future__ import annotations

from types import SimpleNamespace

import pytest

from cuisine_assistant.domain.models import (
    ClassificationResult,
    Cuisine,
    CuisinePrediction,
)
from cuisine_assistant.evaluation import (
    ClassificationEvaluationFormatter,
    CuisineClassificationEvaluator,
    LabeledRecipe,
)


class StubRecipeClassifier:
    """Returns deterministic ranked predictions for evaluation tests."""

    def __init__(self, predictions_by_text: dict[str, tuple[str, ...]]) -> None:
        self._predictions_by_text = predictions_by_text

    def execute(self, recipe_text: str):
        cuisine_ids = self._predictions_by_text.get(recipe_text, ())
        predictions = tuple(
            CuisinePrediction(
                cuisine=Cuisine(
                    cuisine_id=cuisine_id,
                    name=f"{cuisine_id.title()} cuisine",
                    ontology_id=f"{cuisine_id.title()}Cuisine",
                    cuisine_group="TestCuisine",
                ),
                score=max(0.0, 1.0 - (rank - 1) * 0.2),
                rank=rank,
            )
            for rank, cuisine_id in enumerate(cuisine_ids, start=1)
        )
        return SimpleNamespace(
            classification=ClassificationResult(predictions=predictions)
        )


def test_calculates_accuracy_macro_f1_and_top_k_accuracy() -> None:
    """Verifies aggregate metrics with correct and incorrect predictions."""
    classifier = StubRecipeClassifier(
        {
            "recipe one": ("hungarian", "italian"),
            "recipe two": ("italian", "hungarian"),
            "recipe three": ("italian", "thai"),
        }
    )
    examples = (
        LabeledRecipe("r1", "recipe one", "hungarian"),
        LabeledRecipe("r2", "recipe two", "hungarian"),
        LabeledRecipe("r3", "recipe three", "thai"),
    )

    result = CuisineClassificationEvaluator(classifier, top_k=2).evaluate(examples)

    assert result.accuracy == pytest.approx(1 / 3)
    assert result.top_k_accuracy == pytest.approx(1.0)
    assert result.no_prediction_count == 0
    assert 0.0 <= result.macro_f1 <= 1.0


def test_tracks_missing_predictions() -> None:
    """Verifies no-prediction accounting in the confusion matrix."""
    result = CuisineClassificationEvaluator(
        StubRecipeClassifier({}),
        top_k=3,
    ).evaluate((LabeledRecipe("r1", "unknown", "italian"),))

    assert result.no_prediction_count == 1
    assert result.accuracy == 0.0
    assert result.confusion_matrix["italian"]["__no_prediction__"] == 1


def test_formatter_includes_metrics_and_confusion_matrix() -> None:
    """Verifies evaluation output required for the written report."""
    evaluation = CuisineClassificationEvaluator(
        StubRecipeClassifier({"recipe": ("italian",)}),
        top_k=3,
    ).evaluate((LabeledRecipe("r1", "recipe", "italian"),))

    output = ClassificationEvaluationFormatter().format(evaluation)

    assert "Accuracy: 100.00%" in output
    assert "Macro F1: 100.00%" in output
    assert "Confusion matrix:" in output
``

---

## File: `test\test_cuisine_domain_models.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.domain.models import (
    ClassificationResult,
    Cuisine,
    CuisinePrediction,
    IngredientEvidence,
)


def create_cuisine(cuisine_id: str, name: str, ontology_id: str) -> Cuisine:
    """Creates a cuisine fixture for domain-model tests."""
    return Cuisine(
        cuisine_id=cuisine_id,
        name=name,
        ontology_id=ontology_id,
        cuisine_group="EuropeanCuisine",
    )


def test_cuisine_stores_canonical_and_ontology_identifiers() -> None:
    cuisine = create_cuisine("hungarian", "Hungarian cuisine", "HungarianCuisine")
    assert cuisine.cuisine_id == "hungarian"
    assert cuisine.ontology_id == "HungarianCuisine"


def test_ingredient_evidence_validates_weight() -> None:
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        IngredientEvidence(
            ingredient_id="paprika",
            ingredient_ontology_id="Paprika",
            weight=1.2,
            explanation="Paprika is typical of Hungarian cuisine.",
        )


def test_prediction_requires_positive_rank() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        CuisinePrediction(
            cuisine=create_cuisine("italian", "Italian cuisine", "ItalianCuisine"),
            score=0.8,
            rank=0,
        )


def test_classification_result_returns_best_prediction() -> None:
    hungarian = create_cuisine("hungarian", "Hungarian cuisine", "HungarianCuisine")
    italian = create_cuisine("italian", "Italian cuisine", "ItalianCuisine")
    result = ClassificationResult(
        predictions=(
            CuisinePrediction(
                cuisine=hungarian,
                score=0.85,
                rank=1,
                evidence=(
                    IngredientEvidence(
                        ingredient_id="paprika",
                        ingredient_ontology_id="Paprika",
                        weight=0.95,
                        explanation="Paprika strongly supports Hungarian cuisine.",
                    ),
                ),
            ),
            CuisinePrediction(cuisine=italian, score=0.35, rank=2),
        ),
        unmatched_ingredients=("gochujang",),
    )
    assert result.best_prediction is not None
    assert result.best_prediction.cuisine.cuisine_id == "hungarian"
    assert result.unmatched_ingredients == ("gochujang",)


def test_classification_result_rejects_non_consecutive_ranks() -> None:
    cuisine = create_cuisine("hungarian", "Hungarian cuisine", "HungarianCuisine")
    with pytest.raises(ValueError, match="consecutive"):
        ClassificationResult(
            predictions=(CuisinePrediction(cuisine=cuisine, score=0.8, rank=2),)
        )


def test_classification_result_rejects_unsorted_scores() -> None:
    hungarian = create_cuisine("hungarian", "Hungarian cuisine", "HungarianCuisine")
    italian = create_cuisine("italian", "Italian cuisine", "ItalianCuisine")
    with pytest.raises(ValueError, match="descending score"):
        ClassificationResult(
            predictions=(
                CuisinePrediction(cuisine=hungarian, score=0.4, rank=1),
                CuisinePrediction(cuisine=italian, score=0.8, rank=2),
            )
        )


def test_empty_classification_has_no_best_prediction() -> None:
    assert ClassificationResult().best_prediction is None
``

---

## File: `test\test_csv_cuisine_catalog.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.catalog import CsvCuisineCatalog


def write_csv(tmp_path: Path, content: str) -> Path:
    """Writes a cuisine CSV fixture for adapter tests."""
    path = tmp_path / "cuisines.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_loads_cuisines_and_optional_fields(tmp_path: Path) -> None:
    catalog = CsvCuisineCatalog(
        write_csv(
            tmp_path,
            "cuisine_id,name,cuisine_group,origin_place_id,description,ontology_id\n"
            "hungarian,Hungarian cuisine,EuropeanCuisine,hungary,Central European cuisine,HungarianCuisine\n"
            "thai,Thai cuisine,AsianCuisine,thailand,,ThaiCuisine\n",
        )
    )
    hungarian = catalog.get_by_id("hungarian")
    assert hungarian is not None
    assert hungarian.ontology_id == "HungarianCuisine"
    assert hungarian.origin_place_id == "hungary"
    assert catalog.get_by_ontology_id("ThaiCuisine").cuisine_id == "thai"
    assert len(catalog.list_all()) == 2


def test_rejects_missing_required_column(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "cuisine_id,name,cuisine_group\nhungarian,Hungarian cuisine,EuropeanCuisine\n")
    with pytest.raises(ValueError, match="ontology_id"):
        CsvCuisineCatalog(path)


def test_rejects_duplicate_identifiers(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "cuisine_id,name,cuisine_group,ontology_id\n"
        "hungarian,Hungarian cuisine,EuropeanCuisine,HungarianCuisine\n"
        "hungarian,Other name,EuropeanCuisine,OtherCuisine\n",
    )
    with pytest.raises(ValueError, match="Duplicate cuisine_id"):
        CsvCuisineCatalog(path)
``

---

## File: `test\test_csv_cuisine_preference_catalog.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.domain.models import Cuisine
from cuisine_assistant.domain.ports import CuisineCatalog
from cuisine_assistant.catalog.csv_cuisine_preference_catalog import (
    CsvCuisinePreferenceCatalog,
)


class InMemoryCuisineCatalog(CuisineCatalog):
    """Provides deterministic cuisines for preference-catalog tests."""

    def __init__(self) -> None:
        self._cuisines = (
            Cuisine(
                cuisine_id="hungarian",
                name="Hungarian cuisine",
                ontology_id="HungarianCuisine",
                cuisine_group="EuropeanCuisine",
            ),
            Cuisine(
                cuisine_id="italian",
                name="Italian cuisine",
                ontology_id="ItalianCuisine",
                cuisine_group="EuropeanCuisine",
            ),
        )

    def get_by_id(self, cuisine_id: str) -> Cuisine | None:
        return next((item for item in self._cuisines if item.cuisine_id == cuisine_id), None)

    def get_by_ontology_id(self, ontology_id: str) -> Cuisine | None:
        return next((item for item in self._cuisines if item.ontology_id == ontology_id), None)

    def list_all(self) -> tuple[Cuisine, ...]:
        return self._cuisines


def write_csv(tmp_path: Path, content: str) -> Path:
    """Writes a cuisine alias CSV fixture for adapter tests."""
    path = tmp_path / "cuisine_aliases.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_maps_normalized_aliases_to_cuisines(tmp_path: Path) -> None:
    catalog = CsvCuisinePreferenceCatalog(
        write_csv(
            tmp_path,
            "alias_id,cuisine_id,alias,alias_type,language,match_priority,verified\n"
            "hu1,hungarian,Hungarian,canonical,en,100,true\n"
            "hu2,hungarian,Hungarian food,phrase,en,95,true\n"
            "it1,italian,Italian cuisine,phrase,en,95,true\n",
        ),
        InMemoryCuisineCatalog(),
    )
    assert catalog.find_by_alias("  HUNGARIAN   FOOD ").cuisine_id == "hungarian"
    assert catalog.find_by_alias("italian cuisine").cuisine_id == "italian"
    assert "hungarian" in tuple(catalog.aliases())


def test_rejects_unknown_cuisine_id(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "cuisine_id,alias\nunknown,unknown food\n",
    )
    with pytest.raises(ValueError, match="Unknown cuisine_id"):
        CsvCuisinePreferenceCatalog(path, InMemoryCuisineCatalog())


def test_rejects_conflicting_alias_mapping(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "cuisine_id,alias\nhungarian,european food\nitalian,european food\n",
    )
    with pytest.raises(ValueError, match="multiple cuisines"):
        CsvCuisinePreferenceCatalog(path, InMemoryCuisineCatalog())
``

---

## File: `test\test_csv_cuisine_typicality_repository.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.catalog import CsvCuisineTypicalityRepository


def write_csv(tmp_path: Path, content: str) -> Path:
    """Writes a typicality CSV fixture for adapter tests."""
    path = tmp_path / "cuisine_ingredients.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_loads_weights_and_typical_ingredient_ids(tmp_path: Path) -> None:
    repository = CsvCuisineTypicalityRepository(
        write_csv(
            tmp_path,
            "cuisine_id,ingredient_id,typicality_score,evidence_count,source\n"
            "hungarian,paprika,0.95,18,manual\n"
            "hungarian,sour_cream,0.78,12,manual\n"
            "italian,basil,0.76,14,manual\n",
        )
    )
    assert repository.get_weight("hungarian", "paprika") == pytest.approx(0.95)
    assert repository.get_weight("hungarian", "unknown") == 0.0
    assert repository.get_typical_ingredient_ids("hungarian") == ("paprika", "sour_cream")


def test_rejects_out_of_range_score(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "cuisine_id,ingredient_id,typicality_score\n"
        "hungarian,paprika,1.20\n",
    )
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        CsvCuisineTypicalityRepository(path)


def test_rejects_duplicate_relation(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "cuisine_id,ingredient_id,typicality_score\n"
        "hungarian,paprika,0.95\n"
        "hungarian,paprika,0.90\n",
    )
    with pytest.raises(ValueError, match="Duplicate cuisine-ingredient"):
        CsvCuisineTypicalityRepository(path)


def test_rejects_invalid_numeric_score(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "cuisine_id,ingredient_id,typicality_score\n"
        "hungarian,paprika,high\n",
    )
    with pytest.raises(ValueError, match="Invalid typicality_score"):
        CsvCuisineTypicalityRepository(path)
``

---

## File: `test\test_csv_dish_catalog.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.catalog.csv_dish_catalog import CsvDishCatalog


def write_csv(tmp_path: Path, content: str) -> Path:
    """Writes a dish CSV fixture for adapter tests."""
    path = tmp_path / "dishes.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_loads_dishes_and_optional_description(tmp_path: Path) -> None:
    catalog = CsvDishCatalog(
        write_csv(
            tmp_path,
            "dish_id,name,dish_category,cuisine_id,description,ontology_id\n"
            "chicken_paprikash,Chicken Paprikash,MainCourse,hungarian,"
            "Chicken with paprika and sour cream,ChickenPaprikash\n",
        )
    )
    dish = catalog.get_by_id("chicken_paprikash")
    assert dish is not None
    assert dish.ontology_id == "ChickenPaprikash"
    assert catalog.get_by_ontology_id("ChickenPaprikash") is dish
    assert len(catalog.list_all()) == 1


def test_rejects_missing_required_column(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "dish_id,name,dish_category,cuisine_id\n"
        "dish,Dish,MainCourse,hungarian\n",
    )
    with pytest.raises(ValueError, match="ontology_id"):
        CsvDishCatalog(path)


def test_rejects_duplicate_dish_id(tmp_path: Path) -> None:
    path = write_csv(
        tmp_path,
        "dish_id,name,dish_category,cuisine_id,ontology_id\n"
        "dish,Dish One,MainCourse,hungarian,DishOne\n"
        "dish,Dish Two,Soup,hungarian,DishTwo\n",
    )
    with pytest.raises(ValueError, match="Duplicate dish_id"):
        CsvDishCatalog(path)
``

---

## File: `test\test_csv_ingredient_catalog.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.catalog.csv_ingredient_catalog import CsvIngredientCatalog
from cuisine_assistant.domain.models import IngredientCategory


def write_csv(tmp_path: Path, content: str) -> Path:
    csv_path = tmp_path / "ingredients.csv"
    csv_path.write_text(content, encoding="utf-8")
    return csv_path


def test_loads_and_maps_ingredients(tmp_path: Path) -> None:
    csv_path = write_csv(
        tmp_path,
        "ingredient_id,canonical_name,ingredient_category,description,ontology_id\n"
        "tomato,tomato,Vegetable,Fresh or processed tomato,Tomato\n"
        "paprika,paprika,Spice,,Paprika\n",
    )

    catalog = CsvIngredientCatalog(csv_path)

    tomato = catalog.get_by_id("tomato")
    assert tomato is not None
    assert tomato.category is IngredientCategory.VEGETABLE
    assert tomato.description == "Fresh or processed tomato"
    assert catalog.get_by_ontology_id("Paprika").ingredient_id == "paprika"
    assert len(catalog.list_all()) == 2


def test_supports_utf8_bom(tmp_path: Path) -> None:
    csv_path = tmp_path / "ingredients.csv"
    csv_path.write_text(
        "ingredient_id,canonical_name,ingredient_category,ontology_id\n"
        "sour_cream,sour cream,DairyProduct,SourCream\n",
        encoding="utf-8-sig",
    )

    catalog = CsvIngredientCatalog(csv_path)

    assert catalog.get_by_id("sour_cream").ontology_id == "SourCream"


def test_rejects_missing_required_column(tmp_path: Path) -> None:
    csv_path = write_csv(
        tmp_path,
        "ingredient_id,canonical_name,ingredient_category\n"
        "tomato,tomato,Vegetable\n",
    )

    with pytest.raises(ValueError, match="ontology_id"):
        CsvIngredientCatalog(csv_path)


def test_rejects_unknown_category(tmp_path: Path) -> None:
    csv_path = write_csv(
        tmp_path,
        "ingredient_id,canonical_name,ingredient_category,ontology_id\n"
        "tomato,tomato,UnknownCategory,Tomato\n",
    )

    with pytest.raises(ValueError, match="CSV line 2"):
        CsvIngredientCatalog(csv_path)


def test_rejects_duplicate_ingredient_id(tmp_path: Path) -> None:
    csv_path = write_csv(
        tmp_path,
        "ingredient_id,canonical_name,ingredient_category,ontology_id\n"
        "tomato,tomato,Vegetable,Tomato\n"
        "tomato,red tomato,Vegetable,RedTomato\n",
    )

    with pytest.raises(ValueError, match="Duplicate ingredient_id"):
        CsvIngredientCatalog(csv_path)


def test_rejects_duplicate_ontology_id(tmp_path: Path) -> None:
    csv_path = write_csv(
        tmp_path,
        "ingredient_id,canonical_name,ingredient_category,ontology_id\n"
        "tomato,tomato,Vegetable,Tomato\n"
        "red_tomato,red tomato,Vegetable,Tomato\n",
    )

    with pytest.raises(ValueError, match="Duplicate ontology_id"):
        CsvIngredientCatalog(csv_path)


def test_missing_file_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        CsvIngredientCatalog(tmp_path / "missing.csv")
``

---

## File: `test\test_csv_recipe_document_repository.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.retrieval import CsvRecipeDocumentRepository


def write_csv(tmp_path: Path, content: str, *, bom: bool = False) -> Path:
    """Writes one recipe CSV fixture for repository tests."""
    path = tmp_path / "recipes.csv"
    path.write_text(
        content,
        encoding="utf-8-sig" if bom else "utf-8",
    )
    return path


def test_loads_complete_recipe_document(tmp_path: Path) -> None:
    """Verifies all searchable and provenance fields are mapped correctly."""
    path = write_csv(
        tmp_path,
        "recipe_id,dish_id,title,raw_text,ingredient_text,instruction_text,"
        "cuisine_id,data_split,source,source_url,license\n"
        "r001,chicken_paprikash,Traditional Chicken Paprikash,"
        "Cook chicken with paprika,chicken; paprika,Finish with sour cream,"
        "hungarian,train,manual,https://example.org/r001,CC BY 4.0\n",
    )

    repository = CsvRecipeDocumentRepository(path)
    document = repository.get_by_id("r001")

    assert document is not None
    assert document.dish_id == "chicken_paprikash"
    assert document.ingredient_text == "chicken; paprika"
    assert document.instruction_text == "Finish with sour cream"
    assert document.cuisine_id == "hungarian"
    assert document.source_url == "https://example.org/r001"
    assert document.license_name == "CC BY 4.0"
    assert repository.list_all() == (document,)


def test_supports_utf8_bom_and_unicode_content(tmp_path: Path) -> None:
    """Verifies Windows-compatible UTF-8 CSV files preserve Unicode text."""
    path = write_csv(
        tmp_path,
        "recipe_id,dish_id,title,raw_text,source\n"
        "r1,goulash,Gulyás,Gulyás paprikával,manual\n",
        bom=True,
    )

    document = CsvRecipeDocumentRepository(path).get_by_id("r1")

    assert document is not None
    assert document.title == "Gulyás"


def test_maps_missing_optional_columns_to_empty_or_none(tmp_path: Path) -> None:
    """Verifies the minimal supported recipe schema remains searchable."""
    path = write_csv(
        tmp_path,
        "recipe_id,dish_id,title,raw_text,source\n"
        "r1,tomato_dish,Tomato Dish,Cook tomatoes,manual\n",
    )

    document = CsvRecipeDocumentRepository(path).get_by_id("r1")

    assert document is not None
    assert document.ingredient_text == ""
    assert document.instruction_text == ""
    assert document.cuisine_id is None
    assert document.source_url is None
    assert document.license_name is None


def test_rejects_missing_required_column(tmp_path: Path) -> None:
    """Verifies malformed bundle recipe schemas fail immediately."""
    path = write_csv(
        tmp_path,
        "recipe_id,dish_id,title,source\n"
        "r1,dish,Dish,manual\n",
    )

    with pytest.raises(ValueError, match="raw_text"):
        CsvRecipeDocumentRepository(path)


def test_rejects_empty_required_value_with_line_number(tmp_path: Path) -> None:
    """Verifies invalid rows identify the source CSV line."""
    path = write_csv(
        tmp_path,
        "recipe_id,dish_id,title,raw_text,source\n"
        "r1,dish,,Recipe text,manual\n",
    )

    with pytest.raises(ValueError, match="CSV line 2"):
        CsvRecipeDocumentRepository(path)


def test_rejects_duplicate_recipe_identifier(tmp_path: Path) -> None:
    """Verifies stable document identifiers are unique within a bundle."""
    path = write_csv(
        tmp_path,
        "recipe_id,dish_id,title,raw_text,source\n"
        "r1,dish_one,Dish One,Text one,manual\n"
        "r1,dish_two,Dish Two,Text two,manual\n",
    )

    with pytest.raises(ValueError, match="Duplicate recipe_id"):
        CsvRecipeDocumentRepository(path)


def test_missing_file_raises_file_not_found(tmp_path: Path) -> None:
    """Verifies a bundle without recipes.csv cannot construct the repository."""
    with pytest.raises(FileNotFoundError, match="Recipe CSV file"):
        CsvRecipeDocumentRepository(tmp_path / "missing.csv")
``

---

## File: `test\test_default_textual_knowledge_importer.py`

``python
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from cuisine_assistant.importing import (
    DefaultTextualKnowledgeImporter,
    ImportedDishRecord,
    ImportSourceType,
    TextualImportOptions,
    TextualImportSource,
)
from cuisine_assistant.importing.ports import (
    TextualRecordMapper,
    TextualRecordSource,
)


class InMemoryTextualRecordSource(TextualRecordSource):
    """Streams deterministic raw records for importer tests."""

    def __init__(self, records: list[Any]) -> None:
        self._records = records

    def read(
        self,
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> Iterable[Mapping[str, Any]]:
        return iter(self._records)


class CapturingTextualRecordMapper(TextualRecordMapper):
    """Maps basic dish fields and captures sanitized records for assertions."""

    def __init__(self) -> None:
        self.received_records: list[Mapping[str, Any]] = []

    def map_record(
        self,
        raw_record: Mapping[str, Any],
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> ImportedDishRecord | None:
        self.received_records.append(raw_record)
        if raw_record.get("skip"):
            return None
        return ImportedDishRecord(
            external_id=str(raw_record["id"]),
            name=str(raw_record["name"]),
            description=str(raw_record.get("description") or "") or None,
            aliases=(),
            categories=(),
            cuisines=(),
            places=(),
            ingredients=(),
            source_url=str(raw_record.get("source_url") or "") or None,
        )


def source() -> TextualImportSource:
    """Creates a Hugging Face textual source fixture."""
    return TextualImportSource(
        ImportSourceType.HUGGING_FACE,
        "worldcuisines/food-kb",
        "food-kb",
    )


def test_imports_mapped_records_and_honors_limit() -> None:
    mapper = CapturingTextualRecordMapper()
    importer = DefaultTextualKnowledgeImporter(
        InMemoryTextualRecordSource(
            [
                {"id": "1", "name": "Dish One"},
                {"id": "2", "name": "Dish Two"},
                {"id": "3", "name": "Dish Three"},
            ]
        ),
        mapper,
    )

    batch = importer.import_records(
        source(),
        TextualImportOptions(maximum_records=2),
    )

    assert tuple(item.external_id for item in batch.records) == ("1", "2")
    assert len(mapper.received_records) == 2


def test_removes_image_fields_recursively_before_mapping() -> None:
    mapper = CapturingTextualRecordMapper()
    importer = DefaultTextualKnowledgeImporter(
        InMemoryTextualRecordSource(
            [
                {
                    "id": "1",
                    "name": "Dish",
                    "image_url": "https://example.invalid/dish.jpg",
                    "nested": {
                        "thumbnail": "https://example.invalid/thumb.png",
                        "description": "Text remains available",
                    },
                    "items": [
                        {
                            "images": ["ignored.jpg"],
                            "value": "kept",
                        }
                    ],
                }
            ]
        ),
        mapper,
    )

    importer.import_records(source(), TextualImportOptions())

    sanitized = mapper.received_records[0]
    assert "image_url" not in sanitized
    assert "thumbnail" not in sanitized["nested"]
    assert sanitized["nested"]["description"] == "Text remains available"
    assert "images" not in sanitized["items"][0]
    assert sanitized["items"][0]["value"] == "kept"


def test_deduplicates_records_by_external_identifier() -> None:
    importer = DefaultTextualKnowledgeImporter(
        InMemoryTextualRecordSource(
            [
                {"id": "same", "name": "Dish One"},
                {"id": "same", "name": "Dish Duplicate"},
            ]
        ),
        CapturingTextualRecordMapper(),
    )

    batch = importer.import_records(source(), TextualImportOptions())

    assert len(batch.records) == 1
    assert batch.duplicate_record_count == 1


def test_can_preserve_duplicates_when_disabled() -> None:
    importer = DefaultTextualKnowledgeImporter(
        InMemoryTextualRecordSource(
            [
                {"id": "same", "name": "Dish One"},
                {"id": "same", "name": "Dish Duplicate"},
            ]
        ),
        CapturingTextualRecordMapper(),
    )

    batch = importer.import_records(
        source(),
        TextualImportOptions(deduplicate_records=False),
    )

    assert len(batch.records) == 2
    assert batch.duplicate_record_count == 0


def test_counts_skipped_and_invalid_records() -> None:
    importer = DefaultTextualKnowledgeImporter(
        InMemoryTextualRecordSource(
            [
                "not a mapping",
                {"id": "skip", "name": "Skipped", "skip": True},
                {"id": "invalid"},
                {"id": "valid", "name": "Valid Dish"},
            ]
        ),
        CapturingTextualRecordMapper(),
    )

    batch = importer.import_records(source(), TextualImportOptions())

    assert tuple(item.external_id for item in batch.records) == ("valid",)
    assert batch.skipped_record_count == 3
``

---

## File: `test\test_dish_recommendation_evaluation.py`

``python
from __future__ import annotations

from types import SimpleNamespace

import pytest

from cuisine_assistant.domain.recommendation_models import (
    Dish,
    DishRecommendation,
    RecommendationEvidence,
)
from cuisine_assistant.evaluation import (
    DishRecommendationEvaluator,
    LabeledRecommendationExample,
    RecommendationEvaluationFormatter,
)


class StubRecommendationUseCase:
    """Returns deterministic ranked dish recommendations for evaluation tests."""

    def __init__(self, results_by_text: dict[str, tuple[str, ...]]) -> None:
        self._results_by_text = results_by_text

    def execute(self, user_text: str):
        dish_ids = self._results_by_text.get(user_text, ())
        recommendations = tuple(
            DishRecommendation(
                dish=Dish(
                    dish_id=dish_id,
                    name=dish_id.replace("_", " ").title(),
                    ontology_id=dish_id.title().replace("_", ""),
                    dish_category="MainCourse",
                    cuisine_id="test",
                ),
                score=max(0.1, 1.0 - (rank - 1) * 0.2),
                rank=rank,
                evidence=RecommendationEvidence(
                    matched_ingredient_ids=("test",),
                    missing_ingredient_ids=(),
                    ingredient_match_score=0.75,
                    cuisine_match_score=1.0,
                ),
            )
            for rank, dish_id in enumerate(dish_ids, start=1)
        )
        return SimpleNamespace(
            recommendation=SimpleNamespace(recommendations=recommendations)
        )


def test_calculates_top_k_and_reciprocal_rank_metrics() -> None:
    """Verifies top-one, top-three, and reciprocal-rank calculations."""
    evaluator = DishRecommendationEvaluator(
        StubRecommendationUseCase(
            {
                "one": ("dish_a", "dish_b"),
                "two": ("dish_x", "dish_b"),
                "three": (),
            }
        ),
        top_k=3,
    )
    examples = (
        LabeledRecommendationExample("e1", "one", ("dish_a",)),
        LabeledRecommendationExample("e2", "two", ("dish_b",)),
        LabeledRecommendationExample("e3", "three", ("dish_c",)),
    )

    result = evaluator.evaluate(examples)

    assert result.top_1_hit_rate == pytest.approx(1 / 3)
    assert result.top_3_hit_rate == pytest.approx(2 / 3)
    assert result.mean_reciprocal_rank == pytest.approx(0.5)
    assert result.examples_with_recommendations == 2
    assert result.mean_top_ingredient_match == pytest.approx(0.75)


def test_formatter_produces_report_ready_output() -> None:
    """Verifies recommendation metrics can be copied into the report."""
    evaluation = DishRecommendationEvaluator(
        StubRecommendationUseCase({"one": ("dish_a",)}),
    ).evaluate(
        (LabeledRecommendationExample("e1", "one", ("dish_a",)),)
    )

    output = RecommendationEvaluationFormatter().format(evaluation)

    assert "Top-1 hit rate: 100.00%" in output
    assert "Top-3 hit rate: 100.00%" in output
    assert "Mean reciprocal rank: 1.0000" in output
``

---

## File: `test\test_domain_models.py`

``python
import pytest

from cuisine_assistant.domain.models import (
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    LinkedIngredient,
    MatchMethod,
    OntologyEntityReference,
)


def test_linked_ingredient_reports_existing_graph_entity() -> None:
    extracted = ExtractedIngredient(
        surface_form="fresh tomatoes",
        normalized_text="fresh tomatoes",
        start_char=0,
        end_char=14,
        matched_ingredient_id="tomato",
        match_method=MatchMethod.ALIAS,
        match_score=1.0,
        candidate_ids=("tomato",),
    )
    ingredient = Ingredient(
        ingredient_id="tomato",
        canonical_name="tomato",
        category=IngredientCategory.VEGETABLE,
        ontology_id="Tomato",
    )
    reference = OntologyEntityReference(
        ontology_id="Tomato",
        iri="http://example.org/cuisine#Tomato",
        rdf_types=("Vegetable",),
        exists_in_knowledge_graph=True,
    )

    linked = LinkedIngredient(extracted, ingredient, reference)

    assert linked.is_linked_to_knowledge_graph is True


def test_unmatched_extraction_cannot_have_ingredient_link() -> None:
    extracted = ExtractedIngredient(
        surface_form="gochujang",
        normalized_text="gochujang",
        start_char=0,
        end_char=9,
        matched_ingredient_id=None,
        match_method=MatchMethod.UNMATCHED,
        match_score=0.0,
    )
    ingredient = Ingredient(
        ingredient_id="gochujang",
        canonical_name="gochujang",
        category=IngredientCategory.OTHER,
        ontology_id="Gochujang",
    )

    with pytest.raises(ValueError):
        LinkedIngredient(extracted, ingredient, None)


def test_rejects_mismatched_ontology_reference() -> None:
    extracted = ExtractedIngredient(
        surface_form="tomato",
        normalized_text="tomato",
        start_char=0,
        end_char=6,
        matched_ingredient_id="tomato",
        match_method=MatchMethod.EXACT,
        match_score=1.0,
    )
    ingredient = Ingredient(
        ingredient_id="tomato",
        canonical_name="tomato",
        category=IngredientCategory.VEGETABLE,
        ontology_id="Tomato",
    )
    wrong_reference = OntologyEntityReference(
        ontology_id="Potato",
        iri="http://example.org/cuisine#Potato",
        exists_in_knowledge_graph=True,
    )

    with pytest.raises(ValueError):
        LinkedIngredient(extracted, ingredient, wrong_reference)
``

---

## File: `test\test_embedding_recipe_retriever.py`

``python
import pytest
from cuisine_assistant.retrieval import EmbeddingRecipeRetriever, RecipeDocument, RecipeDocumentRepository, RecipeSearchQuery, TextEmbedder
class Repo(RecipeDocumentRepository):
    """Provides deterministic documents."""
    def __init__(self): self.docs=(RecipeDocument("r1","d1","Paprikash","Hungarian paprika chicken","chicken; paprika","Cook","hungarian","manual"),RecipeDocument("r2","d2","Curry","Thai coconut chicken","chicken; coconut milk","Cook","thai","manual"),RecipeDocument("r3","d3","Caprese","Italian cheese salad","tomato; mozzarella","Serve","italian","manual"))
    def get_by_id(self,r): return next((d for d in self.docs if d.recipe_id==r),None)
    def list_all(self): return self.docs
class Embedder(TextEmbedder):
    """Returns controlled vectors."""
    def embed_documents(self,texts): return ((1.,0.,0.),(.8,.2,0.),(0.,0.,1.))
    def embed_query(self,text): return (0.,0.,1.) if "italian" in text.lower() else (1.,0.,0.)
def test_semantic_ranking():
    result=EmbeddingRecipeRetriever(Repo(),Embedder()).search(RecipeSearchQuery("creamy poultry"))
    assert result.best_hit.document.recipe_id=="r1"
def test_without_shared_words():
    result=EmbeddingRecipeRetriever(Repo(),Embedder()).search(RecipeSearchQuery("Italian fresh starter"))
    assert result.best_hit.document.recipe_id=="r3"
def test_filters_and_boosts():
    result=EmbeddingRecipeRetriever(Repo(),Embedder()).search(RecipeSearchQuery("curry",cuisine_id="thai",required_ingredient_ids=("chicken","coconut_milk")))
    assert tuple(h.document.recipe_id for h in result.hits)==("r2",)
    assert result.hits[0].evidence.matched_ingredient_ids==("chicken","coconut_milk")
def test_minimum_similarity_and_top_k():
    result=EmbeddingRecipeRetriever(Repo(),Embedder(),minimum_similarity=.9).search(RecipeSearchQuery("poultry",maximum_results=1))
    assert len(result.hits)==1 and result.hits[0].document.recipe_id=="r1"
def test_dimension_validation():
    class Bad(Embedder):
        """Returns incompatible query dimensions."""
        def embed_query(self,text): return (1.,0.)
    with pytest.raises(ValueError,match="dimension"): EmbeddingRecipeRetriever(Repo(),Bad()).search(RecipeSearchQuery("x"))
def test_invalid_configuration():
    with pytest.raises(ValueError,match="minimum_similarity"): EmbeddingRecipeRetriever(Repo(),Embedder(),minimum_similarity=1.1)
    with pytest.raises(ValueError,match="must not exceed"): EmbeddingRecipeRetriever(Repo(),Embedder(),cuisine_weight=.7,ingredient_weight=.5)
``

---

## File: `test\test_file_knowledge_base_registry.py`

``python
from __future__ import annotations

import json
from pathlib import Path

import pytest

from cuisine_assistant.knowledge_base import (
    FileKnowledgeBaseRegistry,
    FileKnowledgeBaseValidator,
    JsonKnowledgeBaseManifestLoader,
    KnowledgeBasePaths,
)


def create_bundle(
    registry_root: Path,
    directory_name: str,
    knowledge_base_id: str,
    display_name: str,
    *,
    complete: bool = True,
) -> Path:
    """Creates a local bundle fixture with a valid JSON manifest."""
    bundle_root = registry_root / directory_name
    bundle_root.mkdir(parents=True)
    manifest = {
        "knowledge_base_id": knowledge_base_id,
        "name": display_name,
        "version": "1.0",
        "source": "manual",
        "language": "en",
        "ontology_base_iri": f"http://example.org/{knowledge_base_id}#",
    }
    manifest_path = bundle_root / "knowledge_base.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    if complete:
        paths = KnowledgeBasePaths.from_root(bundle_root)
        for path in paths.required_files():
            if path == manifest_path:
                continue
            path.write_text("header\n", encoding="utf-8")
    return manifest_path


def create_registry(root: Path, *, strict: bool = False) -> FileKnowledgeBaseRegistry:
    """Creates the file registry with production loader and validator components."""
    return FileKnowledgeBaseRegistry(
        root,
        JsonKnowledgeBaseManifestLoader(),
        FileKnowledgeBaseValidator(),
        strict=strict,
    )


def test_discovers_valid_bundles_and_sorts_by_name(tmp_path: Path) -> None:
    create_bundle(tmp_path, "world", "world", "World Cuisines")
    create_bundle(tmp_path, "curated", "curated", "Curated Demo")

    bundles = create_registry(tmp_path).list_available()

    assert tuple(item.metadata.knowledge_base_id for item in bundles) == (
        "curated",
        "world",
    )


def test_get_by_id_returns_only_valid_bundle(tmp_path: Path) -> None:
    create_bundle(tmp_path, "curated", "curated", "Curated Demo")
    registry = create_registry(tmp_path)

    assert registry.get_by_id("curated") is not None
    assert registry.get_by_id("missing") is None


def test_non_strict_registry_skips_incomplete_bundle(tmp_path: Path) -> None:
    create_bundle(
        tmp_path,
        "incomplete",
        "incomplete",
        "Incomplete Bundle",
        complete=False,
    )

    assert create_registry(tmp_path).list_available() == ()


def test_strict_registry_rejects_incomplete_bundle(tmp_path: Path) -> None:
    create_bundle(
        tmp_path,
        "incomplete",
        "incomplete",
        "Incomplete Bundle",
        complete=False,
    )

    with pytest.raises(ValueError, match="Incomplete knowledge base bundle"):
        create_registry(tmp_path, strict=True)


def test_rejects_duplicate_identifiers_in_strict_mode(tmp_path: Path) -> None:
    create_bundle(tmp_path, "first", "duplicate", "First Bundle")
    create_bundle(tmp_path, "second", "duplicate", "Second Bundle")

    with pytest.raises(ValueError, match="Duplicate knowledge_base_id"):
        create_registry(tmp_path, strict=True)


def test_refresh_discovers_new_bundle(tmp_path: Path) -> None:
    registry = create_registry(tmp_path)
    assert registry.list_available() == ()

    create_bundle(tmp_path, "curated", "curated", "Curated Demo")

    refreshed = registry.refresh()
    assert len(refreshed) == 1
    assert refreshed[0].metadata.knowledge_base_id == "curated"


def test_missing_registry_root_returns_empty_collection(tmp_path: Path) -> None:
    registry = create_registry(tmp_path / "missing")

    assert registry.list_available() == ()


def test_rejects_registry_root_that_is_a_file(tmp_path: Path) -> None:
    root_file = tmp_path / "knowledge_bases"
    root_file.write_text("not a directory", encoding="utf-8")

    with pytest.raises(NotADirectoryError):
        create_registry(root_file)
``

---

## File: `test\test_grounded_answer_formatter.py`

``python
from __future__ import annotations

from types import SimpleNamespace

from cuisine_assistant.cli.grounded_answer_formatter import (
    GroundedAnswerFormatter,
)
from cuisine_assistant.rag import (
    GroundedAnswer,
    GroundedCitation,
    RagContext,
    RagDocumentEvidence,
    RagSourceReference,
)


def grounded_result():
    """Creates one complete grounded answer result for formatter tests."""
    context = RagContext(
        question="What Hungarian dish uses paprika?",
        documents=(
            RagDocumentEvidence(
                recipe_id="r001",
                title="Traditional Chicken Paprikash",
                excerpt="Chicken with paprika and sour cream.",
                ingredients=("chicken", "paprika", "sour cream"),
                cuisine_id="hungarian",
                retrieval_score=0.95,
            ),
        ),
        sources=(
            RagSourceReference(
                recipe_id="r001",
                dish_id="chicken_paprikash",
                title="Traditional Chicken Paprikash",
                source="manual",
                source_url="https://example.org/r001",
                license_name="CC BY 4.0",
                retrieval_score=0.95,
            ),
        ),
        linked_ingredient_ids=("chicken", "paprika"),
        cuisine_id="hungarian",
    )
    answer = GroundedAnswer(
        text="Chicken Paprikash is supported by the evidence. [D1] [G1]",
        citations=(
            GroundedCitation(
                "D1",
                "document",
                "Traditional Chicken Paprikash",
            ),
            GroundedCitation(
                "G1",
                "graph_fact",
                "ChickenPaprikash belongsToCuisine Hungarian cuisine",
            ),
        ),
        source_recipe_ids=("r001",),
    )
    return SimpleNamespace(answer=answer, context=context)


def test_formats_answer_evidence_sources_and_entities() -> None:
    """Verifies the CLI report exposes all grounded output sections."""
    output = GroundedAnswerFormatter().format(grounded_result())

    assert "Grounded cuisine answer:" in output
    assert "[D1] document: Traditional Chicken Paprikash" in output
    assert "[G1] graph_fact:" in output
    assert "[S1] Traditional Chicken Paprikash" in output
    assert "License: CC BY 4.0" in output
    assert "chicken, paprika" in output
    assert "Detected cuisine preference:\nhungarian" in output


def test_formats_insufficient_evidence_without_fake_sources() -> None:
    """Verifies abstaining answers do not display nonexistent evidence."""
    result = SimpleNamespace(
        answer=GroundedAnswer(
            "I could not find enough grounded evidence to answer the question.",
            insufficient_evidence=True,
        ),
        context=RagContext(question="Unknown question"),
    )

    output = GroundedAnswerFormatter().format(result)

    assert "insufficient grounded evidence" in output
    assert "Evidence:" not in output
    assert "Sources:" not in output
``

---

## File: `test\test_grounded_answer_models.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.rag import GroundedAnswer, GroundedCitation


def test_rejects_duplicate_citation_identifiers() -> None:
    """Verifies each evidence marker identifies one unique citation."""
    citation = GroundedCitation("D1", "document", "Recipe")

    with pytest.raises(ValueError, match="unique"):
        GroundedAnswer("Answer [D1]", (citation, citation))


def test_rejects_citations_for_insufficient_evidence() -> None:
    """Verifies abstaining answers cannot cite nonexistent evidence."""
    citation = GroundedCitation("D1", "document", "Recipe")

    with pytest.raises(ValueError, match="must not contain citations"):
        GroundedAnswer(
            "Insufficient evidence",
            (citation,),
            insufficient_evidence=True,
        )


def test_rejects_unknown_citation_type() -> None:
    """Verifies citation types stay within supported grounded evidence kinds."""
    with pytest.raises(ValueError, match="reference_type"):
        GroundedCitation("X1", "unknown", "Unsupported")
``

---

## File: `test\test_grounded_qa_dataset_loader.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.evaluation.grounded_qa_dataset import (
    JsonGroundedQaDatasetLoader,
)


def test_loads_answerable_and_unanswerable_questions(tmp_path: Path) -> None:
    """Verifies labeled grounded QA questions load from JSON."""
    path = tmp_path / "qa.json"
    path.write_text(
        '[{"example_id":"q1","question":"Question?",'
        '"expected_answerable":true,"relevant_recipe_ids":["r1"]},'
        '{"example_id":"q2","question":"Unknown?",'
        '"expected_answerable":false,"relevant_recipe_ids":[]}]',
        encoding="utf-8",
    )

    examples = JsonGroundedQaDatasetLoader().load(path)

    assert len(examples) == 2
    assert examples[0].relevant_recipe_ids == ("r1",)
    assert examples[1].expected_answerable is False


def test_rejects_answerable_question_without_relevant_recipe(tmp_path: Path) -> None:
    """Verifies answerable labels include at least one supporting recipe."""
    path = tmp_path / "qa.json"
    path.write_text(
        '[{"example_id":"q1","question":"Question?",'
        '"expected_answerable":true,"relevant_recipe_ids":[]}]',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="relevant_recipe_ids"):
        JsonGroundedQaDatasetLoader().load(path)
``

---

## File: `test\test_grounded_qa_evaluation.py`

``python
from __future__ import annotations

from types import SimpleNamespace

import pytest

from cuisine_assistant.evaluation.grounded_qa import (
    GroundedQaEvaluator,
    LabeledCuisineQuestion,
)
from cuisine_assistant.rag import GroundedAnswer, GroundedCitation


class StubQuestionOperation:
    """Returns configured grounded QA outcomes for evaluation tests."""

    def __init__(self, outcomes: dict[str, object]) -> None:
        self._outcomes = outcomes

    def execute(self, question: str):
        return self._outcomes[question]


def context(document_count=1, graph_count=1, source_count=1):
    """Creates context collections with deterministic reference counts."""
    return SimpleNamespace(
        documents=tuple(object() for _ in range(document_count)),
        graph_facts=tuple(object() for _ in range(graph_count)),
        sources=tuple(object() for _ in range(source_count)),
    )


def test_calculates_grounded_answer_and_abstention_metrics() -> None:
    """Verifies citation, source, unsupported-answer, and abstention metrics."""
    answerable = SimpleNamespace(
        answer=GroundedAnswer(
            "Supported answer [D1] [G1]",
            citations=(
                GroundedCitation("D1", "document", "Recipe"),
                GroundedCitation("G1", "graph_fact", "Fact"),
            ),
            source_recipe_ids=("r1",),
        ),
        context=context(),
    )
    unanswerable = SimpleNamespace(
        answer=GroundedAnswer(
            "I could not find enough grounded evidence.",
            insufficient_evidence=True,
        ),
        context=context(0, 0, 0),
    )
    evaluator = GroundedQaEvaluator(
        StubQuestionOperation(
            {"answerable": answerable, "unanswerable": unanswerable}
        )
    )

    result = evaluator.evaluate(
        (
            LabeledCuisineQuestion("e1", "answerable", True, ("r1",)),
            LabeledCuisineQuestion("e2", "unanswerable", False),
        )
    )

    assert result.answerability_accuracy == pytest.approx(1.0)
    assert result.citation_validity == pytest.approx(1.0)
    assert result.citation_coverage == pytest.approx(1.0)
    assert result.source_recipe_recall == pytest.approx(1.0)
    assert result.unsupported_answer_rate == pytest.approx(0.0)


def test_detects_invalid_and_unsupported_answer() -> None:
    """Verifies nonexistent references and uncited answers reduce metrics."""
    invalid = SimpleNamespace(
        answer=GroundedAnswer(
            "Unsupported answer [G9]",
            source_recipe_ids=("wrong",),
        ),
        context=context(),
    )
    evaluator = GroundedQaEvaluator(
        StubQuestionOperation({"question": invalid})
    )

    result = evaluator.evaluate(
        (LabeledCuisineQuestion("e1", "question", True, ("r1",)),)
    )

    assert result.citation_validity == 0.0
    assert result.citation_coverage == 1.0
    assert result.source_recipe_recall == 0.0


def test_rejects_empty_evaluation_set() -> None:
    """Verifies grounded QA evaluation requires at least one example."""
    with pytest.raises(ValueError, match="at least one"):
        GroundedQaEvaluator(StubQuestionOperation({})).evaluate(())
``

---

## File: `test\test_hugging_face_retry.py`

``python
from __future__ import annotations

import io
import json
from email.message import Message
from urllib.error import HTTPError, URLError

import pytest

from cuisine_assistant.importing.hugging_face_source import (
    HuggingFaceDatasetServerClient,
)


class FakeResponse:
    """Provides a successful JSON response after transient test failures."""

    def __init__(self, document: dict) -> None:
        self._payload = json.dumps(document).encode("utf-8")
        self.headers = Message()
        self.headers["Content-Type"] = "application/json"

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None


def successful_document() -> dict:
    """Returns one valid Dataset Viewer page."""
    return {
        "rows": [{"row": {"id": "1", "name": "Dish"}}],
        "num_rows_total": 1,
        "num_rows_per_page": 1,
        "partial": False,
    }


def test_retries_http_502_then_returns_rows(monkeypatch) -> None:
    """Verifies an intermittent gateway failure does not abort the build."""
    calls = 0
    delays: list[float] = []

    def fake_urlopen(request, timeout):
        nonlocal calls
        calls += 1
        if calls < 3:
            raise HTTPError(request.full_url, 502, "Bad Gateway", None, io.BytesIO())
        return FakeResponse(successful_document())

    monkeypatch.setattr(
        "cuisine_assistant.importing.hugging_face_source.urlopen",
        fake_urlopen,
    )
    monkeypatch.setattr(
        "cuisine_assistant.importing.hugging_face_source.time.sleep",
        delays.append,
    )
    client = HuggingFaceDatasetServerClient(
        maximum_retries=3,
        retry_base_delay_seconds=1.0,
        page_size=10,
    )

    rows = tuple(
        client.iter_rows(
            dataset="owner/data",
            config="default",
            split="main",
            revision=None,
            maximum_rows=1,
        )
    )

    assert rows == ({"id": "1", "name": "Dish"},)
    assert calls == 3
    assert delays == [1.0, 2.0]


def test_does_not_retry_non_transient_http_error(monkeypatch) -> None:
    """Verifies authorization and request errors fail immediately."""
    calls = 0

    def fake_urlopen(request, timeout):
        nonlocal calls
        calls += 1
        raise HTTPError(request.full_url, 404, "Not Found", None, io.BytesIO())

    monkeypatch.setattr(
        "cuisine_assistant.importing.hugging_face_source.urlopen",
        fake_urlopen,
    )
    client = HuggingFaceDatasetServerClient(
        maximum_retries=3,
        retry_base_delay_seconds=0,
    )

    with pytest.raises(RuntimeError, match="HTTP 404"):
        tuple(
            client.iter_rows(
                dataset="owner/data",
                config="default",
                split="main",
                revision=None,
                maximum_rows=1,
            )
        )
    assert calls == 1


def test_retries_url_error_until_limit(monkeypatch) -> None:
    """Verifies transient connection errors respect the configured retry limit."""
    calls = 0

    def fake_urlopen(request, timeout):
        nonlocal calls
        calls += 1
        raise URLError("temporary DNS failure")

    monkeypatch.setattr(
        "cuisine_assistant.importing.hugging_face_source.urlopen",
        fake_urlopen,
    )
    client = HuggingFaceDatasetServerClient(
        maximum_retries=2,
        retry_base_delay_seconds=0,
    )

    with pytest.raises(RuntimeError, match="temporary DNS failure"):
        tuple(
            client.iter_rows(
                dataset="owner/data",
                config="default",
                split="main",
                revision=None,
                maximum_rows=1,
            )
        )
    assert calls == 3


def test_validates_retry_configuration() -> None:
    """Verifies invalid retry settings fail before network access."""
    with pytest.raises(ValueError, match="maximum_retries"):
        HuggingFaceDatasetServerClient(maximum_retries=-1)
    with pytest.raises(ValueError, match="retry_base_delay_seconds"):
        HuggingFaceDatasetServerClient(retry_base_delay_seconds=-1)
``

---

## File: `test\test_hugging_face_textual_record_source.py`

``python
from __future__ import annotations

import json
from email.message import Message
from urllib.parse import parse_qs, urlparse

import pytest

from cuisine_assistant.importing import (
    HuggingFaceDatasetServerClient,
    HuggingFaceTextualRecordSource,
    ImportSourceType,
    TextualImportOptions,
    TextualImportSource,
)


class FakeResponse:
    """Provides a context-managed JSON HTTP response for adapter tests."""

    def __init__(self, document: dict) -> None:
        self._payload = json.dumps(document).encode("utf-8")
        self.headers = Message()
        self.headers["Content-Type"] = "application/json"

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None


def test_paginates_rows_and_honors_maximum_record_limit(monkeypatch) -> None:
    """Verifies bounded Dataset Viewer pagination without asset retrieval."""
    requested_urls: list[str] = []

    def fake_urlopen(request, timeout):
        requested_urls.append(request.full_url)
        query = parse_qs(urlparse(request.full_url).query)
        offset = int(query["offset"][0])
        length = int(query["length"][0])
        rows = [
            {"row_idx": index, "row": {"id": str(index), "name": f"Dish {index}"}}
            for index in range(offset, offset + length)
        ]
        return FakeResponse(
            {
                "rows": rows,
                "num_rows_total": 250,
                "num_rows_per_page": length,
                "partial": False,
            }
        )

    monkeypatch.setattr(
        "cuisine_assistant.importing.hugging_face_source.urlopen",
        fake_urlopen,
    )
    client = HuggingFaceDatasetServerClient(page_size=100)

    rows = tuple(
        client.iter_rows(
            dataset="worldcuisines/food-kb",
            config="food-kb",
            split="train",
            revision="main",
            maximum_rows=150,
        )
    )

    assert len(rows) == 150
    assert len(requested_urls) == 2
    assert "length=100" in requested_urls[0]
    assert "offset=100" in requested_urls[1]
    assert "length=50" in requested_urls[1]


def test_returns_only_nested_row_payload(monkeypatch) -> None:
    """Verifies Dataset Viewer metadata is not exposed as an imported record."""

    def fake_urlopen(request, timeout):
        return FakeResponse(
            {
                "features": [{"feature_idx": 0, "name": "name"}],
                "rows": [
                    {
                        "row_idx": 7,
                        "truncated_cells": [],
                        "row": {"id": "rawon", "name": "Rawon"},
                    }
                ],
                "num_rows_total": 1,
                "num_rows_per_page": 1,
                "partial": False,
            }
        )

    monkeypatch.setattr(
        "cuisine_assistant.importing.hugging_face_source.urlopen",
        fake_urlopen,
    )
    client = HuggingFaceDatasetServerClient(page_size=10)

    rows = tuple(
        client.iter_rows(
            dataset="worldcuisines/food-kb",
            config="food-kb",
            split="train",
            revision=None,
            maximum_rows=10,
        )
    )

    assert rows == ({"id": "rawon", "name": "Rawon"},)


def test_adds_optional_bearer_token(monkeypatch) -> None:
    """Verifies gated datasets can use an explicit Hugging Face token."""
    authorization_headers: list[str | None] = []

    def fake_urlopen(request, timeout):
        authorization_headers.append(request.get_header("Authorization"))
        return FakeResponse(
            {
                "rows": [],
                "num_rows_total": 0,
                "num_rows_per_page": 0,
                "partial": False,
            }
        )

    monkeypatch.setattr(
        "cuisine_assistant.importing.hugging_face_source.urlopen",
        fake_urlopen,
    )
    client = HuggingFaceDatasetServerClient(token="hf_test", page_size=10)
    tuple(
        client.iter_rows(
            dataset="owner/dataset",
            config="default",
            split="train",
            revision=None,
            maximum_rows=1,
        )
    )

    assert authorization_headers == ["Bearer hf_test"]


def test_source_rejects_non_hugging_face_source() -> None:
    """Verifies the adapter cannot accidentally handle local source types."""
    adapter = HuggingFaceTextualRecordSource(
        HuggingFaceDatasetServerClient(page_size=10)
    )
    source = TextualImportSource(
        ImportSourceType.LOCAL_JSON,
        "local.json",
        "local",
    )

    with pytest.raises(ValueError, match="requires a Hugging Face source"):
        tuple(adapter.read(source, TextualImportOptions(maximum_records=1)))


def test_client_validates_timeout_and_page_size() -> None:
    """Verifies Dataset Viewer limits fail before any network request."""
    with pytest.raises(ValueError, match="timeout_seconds"):
        HuggingFaceDatasetServerClient(timeout_seconds=0)
    with pytest.raises(ValueError, match="page_size"):
        HuggingFaceDatasetServerClient(page_size=101)
``

---

## File: `test\test_hybrid_knowledge_base_builder.py`

``python
from __future__ import annotations

import csv
import json
from pathlib import Path
from types import SimpleNamespace

from cuisine_assistant.knowledge_base.hybrid_builder import HybridKnowledgeBaseBuilder


def write_csv(path: Path, headers, rows) -> None:
    """Writes one bundle CSV fixture."""
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(headers)
        writer.writerows(rows)


def create_bundle(root: Path, identifier: str, curated_name: str):
    """Creates the minimal complete bundle consumed by the hybrid builder."""
    root.mkdir(parents=True)
    write_csv(root / "ingredients.csv", ("ingredient_id", "canonical_name", "ontology_id"), (("tomato", curated_name, "Tomato"),))
    write_csv(root / "ingredient_aliases.csv", ("alias_id", "ingredient_id", "alias"), ((f"{identifier}_a", "tomato", "tomatoes"),))
    write_csv(root / "cuisines.csv", ("cuisine_id", "name", "ontology_id"), (("italian", "Italian cuisine", "ItalianCuisine"),))
    write_csv(root / "cuisine_aliases.csv", ("alias_id", "cuisine_id", "alias"), ((f"{identifier}_c", "italian", "Italian food"),))
    write_csv(root / "cuisine_ingredients.csv", ("cuisine_id", "ingredient_id", "typicality_score"), (("italian", "tomato", "1.0"),))
    write_csv(root / "dishes.csv", ("dish_id", "name", "cuisine_id", "ontology_id"), ((f"{identifier}_dish", f"{identifier} Dish", "italian", f"{identifier.title()}Dish"),))
    write_csv(root / "dish_ingredients.csv", ("dish_id", "ingredient_id"), ((f"{identifier}_dish", "tomato"),))
    write_csv(root / "recipes.csv", ("recipe_id", "dish_id", "cuisine_id"), ((f"{identifier}_r", f"{identifier}_dish", "italian"),))
    write_csv(root / "search_index.csv", ("normalized_term", "entity_type", "entity_id"), (("tomato", "ingredient", "tomato"),))
    (root / "cuisine.rdf").write_text("<rdf:RDF xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'/>", encoding="utf-8")
    (root / "knowledge_base.json").write_text("{}", encoding="utf-8")
    paths = SimpleNamespace(root=root)
    return SimpleNamespace(metadata=SimpleNamespace(knowledge_base_id=identifier), paths=paths)


def test_curated_records_override_imported_records(tmp_path: Path) -> None:
    """Verifies stable IDs use curated values while imported new records remain."""
    curated = create_bundle(tmp_path / "curated", "curated", "curated tomato")
    imported = create_bundle(tmp_path / "world", "world", "imported tomato")
    destination = tmp_path / "hybrid"

    HybridKnowledgeBaseBuilder().build(
        curated,
        imported,
        destination,
        ontology_base_iri="urn:cuisine:hybrid#",
    )

    with (destination / "ingredients.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    assert rows[0]["canonical_name"] == "curated tomato"
    with (destination / "dishes.csv").open(encoding="utf-8", newline="") as source:
        dishes = list(csv.DictReader(source))
    assert {row["dish_id"] for row in dishes} == {"curated_dish", "world_dish"}


def test_creates_complete_image_free_hybrid_bundle(tmp_path: Path) -> None:
    """Verifies the full bundle and merge metadata are generated."""
    curated = create_bundle(tmp_path / "curated", "curated", "tomato")
    imported = create_bundle(tmp_path / "world", "world_cuisines", "tomato")
    destination = tmp_path / "hybrid"
    HybridKnowledgeBaseBuilder().build(
        curated,
        imported,
        destination,
        ontology_base_iri="urn:cuisine:hybrid#",
    )
    assert len(tuple(destination.iterdir())) == 11
    manifest = json.loads((destination / "knowledge_base.json").read_text(encoding="utf-8"))
    assert manifest["knowledge_base_id"] == "hybrid"
    assert manifest["merge"]["conflict_policy"] == "curated_wins"
    assert manifest["merge"]["images_included"] is False
    assert manifest["counts"]["dish_count"] == 2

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
        ontology_base_iri="urn:cuisine:hybrid#",
    )

    path = destination / "cuisine_ingredients.csv"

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
    assert keys == [("italian", "tomato")]
``

---

## File: `test\test_hybrid_recipe_retriever.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.retrieval.hybrid_retriever import HybridRecipeRetriever
from cuisine_assistant.retrieval.models import (
    RecipeDocument,
    RecipeSearchEvidence,
    RecipeSearchHit,
    RecipeSearchQuery,
    RecipeSearchResult,
)
from cuisine_assistant.retrieval.ports import RecipeRetriever


def document(recipe_id: str) -> RecipeDocument:
    """Creates one recipe document fixture."""
    return RecipeDocument(
        recipe_id,
        f"dish_{recipe_id}",
        recipe_id.upper(),
        f"Text for {recipe_id}",
        "chicken; paprika",
        "Cook.",
        "hungarian",
        "test",
    )


def evidence(term: str, content_score: float) -> RecipeSearchEvidence:
    """Creates one retriever-specific evidence fixture."""
    return RecipeSearchEvidence(
        matched_terms=(term,) if term else (),
        matched_ingredient_ids=("chicken",),
        title_match_score=0.5,
        content_match_score=content_score,
        cuisine_match_score=1.0,
    )


class StubRetriever(RecipeRetriever):
    """Returns a configured ranking and records the requested candidate limit."""

    def __init__(self, recipe_ids: tuple[str, ...], term: str) -> None:
        self._recipe_ids = recipe_ids
        self._term = term
        self.received_limit: int | None = None

    def search(self, query: RecipeSearchQuery) -> RecipeSearchResult:
        self.received_limit = query.maximum_results
        hits = tuple(
            RecipeSearchHit(
                document(recipe_id),
                1.0 - index * 0.1,
                index + 1,
                evidence(self._term, 1.0 - index * 0.1),
            )
            for index, recipe_id in enumerate(self._recipe_ids)
        )
        return RecipeSearchResult(query=query, hits=hits)


def test_consensus_document_ranks_first() -> None:
    """Verifies a document present in both rankings receives both RRF scores."""
    lexical = StubRetriever(("r1", "r2"), "lexical")
    embedding = StubRetriever(("r2", "r3"), "semantic")
    retriever = HybridRecipeRetriever(lexical, embedding)

    result = retriever.search(
        RecipeSearchQuery("chicken paprika", maximum_results=3)
    )

    assert result.best_hit is not None
    assert result.best_hit.document.recipe_id == "r2"
    assert result.best_hit.score == pytest.approx(1.0)
    assert result.best_hit.evidence.matched_terms == (
        "lexical",
        "semantic",
    )


def test_weighted_fusion_can_prefer_embedding_ranking() -> None:
    """Verifies strategy weights control the fused ranking."""
    retriever = HybridRecipeRetriever(
        StubRetriever(("r1", "r2"), "lexical"),
        StubRetriever(("r3", "r2"), "semantic"),
        lexical_weight=0.0,
        embedding_weight=1.0,
    )

    result = retriever.search(
        RecipeSearchQuery("conceptual query", maximum_results=3)
    )

    assert result.best_hit is not None
    assert result.best_hit.document.recipe_id == "r3"


def test_requests_expanded_candidate_pool_and_returns_top_k() -> None:
    """Verifies fusion retrieves more candidates before truncating the result."""
    lexical = StubRetriever(("r1", "r2", "r3"), "lexical")
    embedding = StubRetriever(("r3", "r4", "r5"), "semantic")
    retriever = HybridRecipeRetriever(
        lexical,
        embedding,
        candidate_multiplier=4,
    )

    result = retriever.search(
        RecipeSearchQuery("query", maximum_results=2)
    )

    assert lexical.received_limit == 8
    assert embedding.received_limit == 8
    assert len(result.hits) == 2
    assert tuple(hit.rank for hit in result.hits) == (1, 2)


def test_returns_empty_result_when_both_retrievers_are_empty() -> None:
    """Verifies fusion preserves an empty retrieval outcome."""
    result = HybridRecipeRetriever(
        StubRetriever((), "lexical"),
        StubRetriever((), "semantic"),
    ).search(RecipeSearchQuery("unknown"))

    assert result.hits == ()


def test_tie_breaking_is_deterministic() -> None:
    """Verifies equal RRF scores are ordered by stable recipe ID."""
    result = HybridRecipeRetriever(
        StubRetriever(("r2",), "lexical"),
        StubRetriever(("r1",), "semantic"),
    ).search(RecipeSearchQuery("query", maximum_results=2))

    assert tuple(hit.document.recipe_id for hit in result.hits) == (
        "r1",
        "r2",
    )


def test_rejects_invalid_fusion_configuration() -> None:
    """Verifies RRF parameters and weights remain valid."""
    lexical = StubRetriever((), "lexical")
    embedding = StubRetriever((), "semantic")
    with pytest.raises(ValueError, match="rrf_constant"):
        HybridRecipeRetriever(lexical, embedding, rrf_constant=0)
    with pytest.raises(ValueError, match="lexical_weight"):
        HybridRecipeRetriever(lexical, embedding, lexical_weight=-1)
    with pytest.raises(ValueError, match="at least one"):
        HybridRecipeRetriever(
            lexical,
            embedding,
            lexical_weight=0,
            embedding_weight=0,
        )
    with pytest.raises(ValueError, match="candidate_multiplier"):
        HybridRecipeRetriever(
            lexical,
            embedding,
            candidate_multiplier=0,
        )
``

---

## File: `test\test_imported_knowledge_base_bundle_builder.py`

``python
from __future__ import annotations

import csv
import json
from pathlib import Path

from cuisine_assistant.importing import (
    BundleBuildConfiguration,
    ImportedCuisine,
    ImportedDishRecord,
    ImportedIngredientMention,
    ImportedKnowledgeBaseBundleBuilder,
    ImportSourceType,
    TextualImportBatch,
    TextualImportOptions,
    TextualImportSource,
    WorldCuisinesBundleBuilder,
)


def create_batch() -> TextualImportBatch:
    """Creates normalized World Cuisines records for bundle-builder tests."""
    cuisine = ImportedCuisine(
        cuisine_id="indonesian",
        name="Indonesian cuisine",
        ontology_id="IndonesianCuisine",
        aliases=("Indonesian", "Indonesian food"),
        origin_place_id="indonesia",
    )
    record = ImportedDishRecord(
        external_id="rawon__indonesian",
        name="Rawon",
        description="Beef soup with garlic and ginger.",
        aliases=("Nasi Rawon",),
        categories=("soup",),
        cuisines=(cuisine,),
        places=(),
        ingredients=(
            ImportedIngredientMention("beef", "beef", 1.0),
            ImportedIngredientMention("garlic", "garlic", 0.95),
            ImportedIngredientMention("ginger", "ginger", 0.95),
        ),
        source_url="https://huggingface.co/datasets/worldcuisines/food-kb",
        source_license="CC BY-SA 4.0",
    )
    return TextualImportBatch(
        source=TextualImportSource(
            ImportSourceType.HUGGING_FACE,
            "worldcuisines/food-kb",
            "default",
            split="main",
            license_name="CC BY-SA 4.0",
        ),
        options=TextualImportOptions(maximum_records=500),
        records=(record,),
    )


def test_builds_complete_image_free_bundle(tmp_path: Path) -> None:
    """Verifies all required CSV, RDF, index, and manifest files are generated."""
    destination = tmp_path / "knowledge_bases" / "world_cuisines"
    WorldCuisinesBundleBuilder(
        ImportedKnowledgeBaseBundleBuilder()
    ).build(
        create_batch(),
        destination,
        "http://example.org/world-cuisines#",
    )

    expected = {
        "knowledge_base.json", "cuisine.rdf", "ingredients.csv",
        "ingredient_aliases.csv", "cuisines.csv", "cuisine_aliases.csv",
        "cuisine_ingredients.csv", "dishes.csv", "dish_ingredients.csv",
        "recipes.csv", "search_index.csv",
    }
    assert {path.name for path in destination.iterdir()} == expected
    assert not any(
        path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif"}
        for path in destination.rglob("*")
    )

    manifest = json.loads(
        (destination / "knowledge_base.json").read_text(encoding="utf-8")
    )
    assert manifest["knowledge_base_id"] == "world_cuisines"
    assert manifest["counts"]["dish_count"] == 1
    assert manifest["counts"]["ingredient_count"] == 3
    assert manifest["counts"]["cuisine_count"] == 1
    assert manifest["counts"]["triple_count"] > 0
    assert manifest["import"]["images_included"] is False


def test_writes_consistent_csv_relations_and_rdf_links(tmp_path: Path) -> None:
    """Verifies generated identifiers agree across catalogs and RDF/XML."""
    destination = tmp_path / "world"
    ImportedKnowledgeBaseBundleBuilder().build(
        create_batch(),
        BundleBuildConfiguration(
            knowledge_base_id="world",
            name="World",
            version="1.0",
            ontology_base_iri="http://example.org/world#",
            destination=destination,
            source_name="worldcuisines/food-kb",
        ),
    )

    with (destination / "dish_ingredients.csv").open(
        encoding="utf-8", newline=""
    ) as source:
        relations = list(csv.DictReader(source))
    assert {item["ingredient_id"] for item in relations} == {
        "beef", "garlic", "ginger"
    }

    rdf_text = (destination / "cuisine.rdf").read_text(encoding="utf-8")
    assert "RawonDish" in rdf_text
    assert "IndonesianCuisine" in rdf_text
    assert "hasIngredient" in rdf_text
    assert "belongsToCuisine" in rdf_text


def test_rebuild_replaces_previous_bundle_atomically(tmp_path: Path) -> None:
    """Verifies a successful rebuild replaces old bundle files as one unit."""
    destination = tmp_path / "world"
    destination.mkdir(parents=True)
    (destination / "old.txt").write_text("old", encoding="utf-8")

    WorldCuisinesBundleBuilder(
        ImportedKnowledgeBaseBundleBuilder()
    ).build(
        create_batch(),
        destination,
        "http://example.org/world#",
    )

    assert not (destination / "old.txt").exists()
    assert (destination / "knowledge_base.json").is_file()
``

---

## File: `test\test_ingredient_catalog_port.py`

``python
from __future__ import annotations

from cuisine_assistant.domain.models import Ingredient, IngredientCategory
from cuisine_assistant.domain.ports import IngredientCatalog


class InMemoryIngredientCatalog(IngredientCatalog):
    def __init__(self, ingredients: tuple[Ingredient, ...]) -> None:
        self._ingredients = ingredients
        self._by_id = {
            ingredient.ingredient_id: ingredient for ingredient in ingredients
        }
        self._by_ontology_id = {
            ingredient.ontology_id: ingredient for ingredient in ingredients
        }

    def get_by_id(self, ingredient_id: str) -> Ingredient | None:
        return self._by_id.get(ingredient_id)

    def get_by_ontology_id(self, ontology_id: str) -> Ingredient | None:
        return self._by_ontology_id.get(ontology_id)

    def list_all(self) -> tuple[Ingredient, ...]:
        return self._ingredients


def create_catalog() -> IngredientCatalog:
    return InMemoryIngredientCatalog(
        (
            Ingredient(
                ingredient_id="tomato",
                canonical_name="tomato",
                category=IngredientCategory.VEGETABLE,
                ontology_id="Tomato",
            ),
            Ingredient(
                ingredient_id="paprika",
                canonical_name="paprika",
                category=IngredientCategory.SPICE,
                ontology_id="Paprika",
            ),
        )
    )


def test_get_by_id_returns_matching_ingredient() -> None:
    ingredient = create_catalog().get_by_id("tomato")

    assert ingredient is not None
    assert ingredient.ontology_id == "Tomato"


def test_get_by_ontology_id_returns_matching_ingredient() -> None:
    ingredient = create_catalog().get_by_ontology_id("Paprika")

    assert ingredient is not None
    assert ingredient.ingredient_id == "paprika"


def test_unknown_identifier_returns_none() -> None:
    catalog = create_catalog()

    assert catalog.get_by_id("unknown") is None
    assert catalog.get_by_ontology_id("Unknown") is None


def test_list_all_returns_immutable_collection() -> None:
    ingredients = create_catalog().list_all()

    assert isinstance(ingredients, tuple)
    assert [item.ingredient_id for item in ingredients] == ["tomato", "paprika"]
``

---

## File: `test\test_ingredient_entity_linker.py`

``python
from __future__ import annotations

from collections.abc import Iterable

import pytest

from cuisine_assistant.domain.models import (
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    MatchMethod,
    OntologyEntityReference,
)
from cuisine_assistant.domain.ports import (
    IngredientCatalog,
    KnowledgeGraphRepository,
)
from cuisine_assistant.linking import IngredientEntityLinker


class InMemoryIngredientCatalog(IngredientCatalog):
    def __init__(self) -> None:
        self._ingredients = (
            Ingredient(
                ingredient_id="tomato",
                canonical_name="tomato",
                category=IngredientCategory.VEGETABLE,
                ontology_id="Tomato",
            ),
            Ingredient(
                ingredient_id="paprika",
                canonical_name="paprika",
                category=IngredientCategory.SPICE,
                ontology_id="Paprika",
            ),
        )
        self._by_id = {
            ingredient.ingredient_id: ingredient
            for ingredient in self._ingredients
        }
        self._by_ontology_id = {
            ingredient.ontology_id: ingredient
            for ingredient in self._ingredients
        }

    def get_by_id(self, ingredient_id: str) -> Ingredient | None:
        return self._by_id.get(ingredient_id)

    def get_by_ontology_id(self, ontology_id: str) -> Ingredient | None:
        return self._by_ontology_id.get(ontology_id)

    def list_all(self) -> tuple[Ingredient, ...]:
        return self._ingredients


class InMemoryKnowledgeGraphRepository(KnowledgeGraphRepository):
    def __init__(self, existing_entities: set[str]) -> None:
        self._existing_entities = existing_entities

    def get_entity_reference(
        self,
        ontology_id: str,
    ) -> OntologyEntityReference | None:
        if ontology_id not in self._existing_entities:
            return None
        return OntologyEntityReference(
            ontology_id=ontology_id,
            iri=f"http://example.org/cuisine#{ontology_id}",
            rdf_types=("Ingredient",),
            exists_in_knowledge_graph=True,
        )

    def get_entity_types(self, ontology_id: str) -> tuple[str, ...]:
        return ("Ingredient",) if ontology_id in self._existing_entities else ()

    def find_dish_ids_by_ingredient_ids(
        self,
        ingredient_ontology_ids: Iterable[str],
    ) -> tuple[str, ...]:
        return ()

    def get_dish_ingredient_ids(self, dish_ontology_id: str) -> tuple[str, ...]:
        return ()

    def get_dish_cuisine_id(self, dish_ontology_id: str) -> str | None:
        return None


def matched_tomato() -> ExtractedIngredient:
    return ExtractedIngredient(
        surface_form="fresh tomatoes",
        normalized_text="fresh tomatoes",
        start_char=0,
        end_char=14,
        matched_ingredient_id="tomato",
        match_method=MatchMethod.ALIAS,
        match_score=1.0,
        candidate_ids=("tomato",),
    )


def unmatched_gochujang() -> ExtractedIngredient:
    return ExtractedIngredient(
        surface_form="gochujang",
        normalized_text="gochujang",
        start_char=0,
        end_char=9,
        matched_ingredient_id=None,
        match_method=MatchMethod.UNMATCHED,
        match_score=0.0,
    )


def create_linker(existing_entities: set[str]) -> IngredientEntityLinker:
    return IngredientEntityLinker(
        InMemoryIngredientCatalog(),
        InMemoryKnowledgeGraphRepository(existing_entities),
    )


def test_links_extraction_to_catalog_and_knowledge_graph() -> None:
    linked = create_linker({"Tomato"}).link(matched_tomato())

    assert linked.ingredient is not None
    assert linked.ingredient.ingredient_id == "tomato"
    assert linked.ontology_entity is not None
    assert linked.ontology_entity.ontology_id == "Tomato"
    assert linked.is_linked_to_knowledge_graph is True


def test_preserves_catalog_match_when_ontology_entity_is_missing() -> None:
    linked = create_linker(set()).link(matched_tomato())

    assert linked.ingredient is not None
    assert linked.ingredient.ontology_id == "Tomato"
    assert linked.ontology_entity is None
    assert linked.is_linked_to_knowledge_graph is False


def test_preserves_unmatched_extraction_without_links() -> None:
    linked = create_linker({"Tomato"}).link(unmatched_gochujang())

    assert linked.ingredient is None
    assert linked.ontology_entity is None
    assert linked.is_linked_to_knowledge_graph is False


def test_missing_catalog_record_raises_lookup_error() -> None:
    extracted = ExtractedIngredient(
        surface_form="unknown spice",
        normalized_text="unknown spice",
        start_char=0,
        end_char=13,
        matched_ingredient_id="unknown_spice",
        match_method=MatchMethod.ALIAS,
        match_score=0.9,
        candidate_ids=("unknown_spice",),
    )

    with pytest.raises(LookupError, match="unknown_spice"):
        create_linker(set()).link(extracted)


def test_link_all_preserves_input_order() -> None:
    paprika = ExtractedIngredient(
        surface_form="paprika",
        normalized_text="paprika",
        start_char=16,
        end_char=23,
        matched_ingredient_id="paprika",
        match_method=MatchMethod.EXACT,
        match_score=1.0,
        candidate_ids=("paprika",),
    )

    linked = create_linker({"Tomato", "Paprika"}).link_all(
        (matched_tomato(), paprika)
    )

    assert tuple(
        item.ingredient.ingredient_id
        for item in linked
        if item.ingredient is not None
    ) == ("tomato", "paprika")
``

---

## File: `test\test_ingredient_extraction.py`

``python
from __future__ import annotations

from cuisine_assistant.domain.models import SearchCandidate
from cuisine_assistant.domain.ports import EntitySearch
from cuisine_assistant.evaluation.metrics import calculate_metrics
from cuisine_assistant.nlp.ingredient_line_parser import EnglishIngredientLineParser
from cuisine_assistant.nlp.normalizer import EnglishTextNormalizer
from cuisine_assistant.nlp.spacy_extractor import SpacyPhraseIngredientExtractor
from cuisine_assistant.nlp.structured_extractor import StructuredIngredientExtractor


class InMemorySearch(EntitySearch):
    def __init__(self) -> None:
        self._values = {
            "tomato": "tomato",
            "tomatoes": "tomato",
            "fresh tomatoes": "tomato",
            "tomato paste": "tomato_paste",
            "olive oil": "olive_oil",
            "extra virgin olive oil": "olive_oil",
            "chickpeas": "chickpea",
            "garbanzo beans": "chickpea",
            "onion": "onion",
        }

    def find(self, normalized_text: str) -> list[SearchCandidate]:
        entity_id = self._values.get(normalized_text)
        if entity_id is None:
            return []
        return [SearchCandidate(entity_id, normalized_text, "alias", 1.0)]

    def known_terms(self):
        return self._values.keys()


def build_structured_extractor():
    normalizer = EnglishTextNormalizer()
    return StructuredIngredientExtractor(
        EnglishIngredientLineParser(normalizer),
        InMemorySearch(),
    )


def test_parser_removes_quantity_unit_and_preparation() -> None:
    result = build_structured_extractor().extract("2 cups freshly chopped tomatoes")
    assert result[0].normalized_text == "tomatoes"
    assert result[0].matched_ingredient_id == "tomato"


def test_parser_handles_fraction_and_hyphenated_unit_line() -> None:
    result = build_structured_extractor().extract("1/2 tbsp extra virgin olive oil")
    assert result[0].normalized_text == "extra virgin olive oil"
    assert result[0].matched_ingredient_id == "olive_oil"


def test_parser_preserves_unknown_ingredient() -> None:
    result = build_structured_extractor().extract("2 tbsp gochujang")
    assert result[0].normalized_text == "gochujang"
    assert result[0].matched_ingredient_id is None
    assert result[0].match_method == "unmatched"
    assert result[0].match_score == 0.0


def test_parser_handles_multiple_lines() -> None:
    result = build_structured_extractor().extract("400 g chickpeas\n1 medium onion")
    assert [item.matched_ingredient_id for item in result] == ["chickpea", "onion"]


def test_spacy_prefers_longest_overlapping_phrase() -> None:
    normalizer = EnglishTextNormalizer()
    extractor = SpacyPhraseIngredientExtractor(normalizer, InMemorySearch())
    result = extractor.extract("Use tomato paste, not tomato.")
    assert [item.matched_ingredient_id for item in result] == ["tomato_paste", "tomato"]


def test_spacy_is_case_insensitive() -> None:
    normalizer = EnglishTextNormalizer()
    extractor = SpacyPhraseIngredientExtractor(normalizer, InMemorySearch())
    result = extractor.extract("Add EXTRA VIRGIN OLIVE OIL.")
    assert result[0].matched_ingredient_id == "olive_oil"


def test_metrics_are_calculated_correctly() -> None:
    metrics = calculate_metrics({"a", "b", "c"}, {"b", "c", "d"})
    assert metrics.true_positive == 2
    assert metrics.false_positive == 1
    assert metrics.false_negative == 1
    assert round(metrics.f1, 3) == 0.667
``

---

## File: `test\test_knowledge_base_bundle.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.knowledge_base import (
    FileKnowledgeBaseValidator,
    KnowledgeBaseBundle,
    KnowledgeBaseMetadata,
    KnowledgeBasePaths,
)


def create_bundle(root: Path) -> KnowledgeBaseBundle:
    """Creates a complete bundle descriptor for foundation tests."""
    return KnowledgeBaseBundle(
        metadata=KnowledgeBaseMetadata(
            knowledge_base_id="curated",
            name="Curated Demo",
            version="1.0",
            source="manual",
            language="en",
            ontology_base_iri="http://example.org/cuisine#",
        ),
        paths=KnowledgeBasePaths.from_root(root),
    )


def test_standard_paths_include_the_complete_bundle(tmp_path: Path) -> None:
    bundle = create_bundle(tmp_path)

    assert bundle.paths.ontology == tmp_path / "cuisine.rdf"
    assert bundle.paths.ingredients == tmp_path / "ingredients.csv"
    assert bundle.paths.cuisine_aliases == tmp_path / "cuisine_aliases.csv"
    assert bundle.paths.search_index == tmp_path / "search_index.csv"
    assert bundle.paths.manifest == tmp_path / "knowledge_base.json"
    assert len(bundle.paths.required_files()) == 11


def test_validator_reports_every_missing_file(tmp_path: Path) -> None:
    bundle = create_bundle(tmp_path)

    result = FileKnowledgeBaseValidator().validate(bundle)

    assert result.is_valid is False
    assert set(result.missing_files) == set(bundle.paths.required_files())


def test_validator_accepts_only_a_complete_bundle(tmp_path: Path) -> None:
    bundle = create_bundle(tmp_path)
    for path in bundle.paths.required_files():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}" if path.suffix == ".json" else "header\n", encoding="utf-8")

    result = FileKnowledgeBaseValidator().validate(bundle)

    assert result.is_valid is True
    assert result.missing_files == ()
``

---

## File: `test\test_knowledge_base_consistency_validator.py`

``python
from __future__ import annotations

import csv
import json
from pathlib import Path

from rdflib import Graph, Namespace, RDF

from cuisine_assistant.knowledge_base import (
    JsonKnowledgeBaseManifestLoader,
    KnowledgeBaseConsistencyValidator,
)


BASE_IRI = "http://example.org/test#"
NS = Namespace(BASE_IRI)


def write_csv(path: Path, headers: tuple[str, ...], rows: tuple[tuple, ...]) -> None:
    """Writes one deterministic bundle CSV fixture."""
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(headers)
        writer.writerows(rows)


def create_valid_bundle(root: Path):
    """Creates a cross-file consistent bundle for validator tests."""
    root.mkdir(parents=True)
    write_csv(
        root / "ingredients.csv",
        ("ingredient_id", "canonical_name", "ontology_id"),
        (("tomato", "tomato", "Tomato"),),
    )
    write_csv(
        root / "ingredient_aliases.csv",
        ("alias_id", "ingredient_id", "alias"),
        (("a1", "tomato", "tomatoes"),),
    )
    write_csv(
        root / "cuisines.csv",
        ("cuisine_id", "name", "ontology_id"),
        (("italian", "Italian cuisine", "ItalianCuisine"),),
    )
    write_csv(
        root / "cuisine_aliases.csv",
        ("alias_id", "cuisine_id", "alias"),
        (("c1", "italian", "Italian food"),),
    )
    write_csv(
        root / "cuisine_ingredients.csv",
        ("cuisine_id", "ingredient_id", "typicality_score"),
        (("italian", "tomato", "1.0"),),
    )
    write_csv(
        root / "dishes.csv",
        ("dish_id", "name", "cuisine_id", "ontology_id"),
        (("tomato_dish", "Tomato Dish", "italian", "TomatoDish"),),
    )
    write_csv(
        root / "dish_ingredients.csv",
        ("dish_id", "ingredient_id"),
        (("tomato_dish", "tomato"),),
    )
    write_csv(
        root / "recipes.csv",
        ("recipe_id", "dish_id", "cuisine_id"),
        (("r1", "tomato_dish", "italian"),),
    )
    write_csv(
        root / "search_index.csv",
        ("normalized_term", "entity_type", "entity_id"),
        (("tomato", "ingredient", "tomato"),),
    )

    graph = Graph()
    graph.add((NS.Tomato, RDF.type, NS.Ingredient))
    graph.add((NS.ItalianCuisine, RDF.type, NS.Cuisine))
    graph.add((NS.TomatoDish, RDF.type, NS.Dish))
    graph.serialize(root / "cuisine.rdf", format="xml")

    manifest = {
        "knowledge_base_id": "test",
        "name": "Test",
        "version": "1.0",
        "source": "test",
        "language": "en",
        "ontology_base_iri": BASE_IRI,
        "counts": {
            "dish_count": 1,
            "ingredient_count": 1,
            "cuisine_count": 1,
            "triple_count": len(graph),
        },
    }
    (root / "knowledge_base.json").write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )
    return JsonKnowledgeBaseManifestLoader().load(root / "knowledge_base.json")


def test_accepts_cross_file_consistent_bundle(tmp_path: Path) -> None:
    """Verifies valid foreign keys, RDF entities, and counts produce no issue."""
    bundle = create_valid_bundle(tmp_path / "bundle")

    report = KnowledgeBaseConsistencyValidator().validate(bundle)

    assert report.is_valid is True
    assert report.issues == ()


def test_reports_unknown_foreign_key(tmp_path: Path) -> None:
    """Verifies an orphan dish-ingredient relation is detected."""
    bundle = create_valid_bundle(tmp_path / "bundle")
    write_csv(
        bundle.paths.dish_ingredients,
        ("dish_id", "ingredient_id"),
        (("tomato_dish", "missing"),),
    )

    report = KnowledgeBaseConsistencyValidator().validate(bundle)

    assert report.is_valid is False
    assert any(issue.code == "UNKNOWN_FOREIGN_KEY" for issue in report.issues)


def test_reports_missing_rdf_entity(tmp_path: Path) -> None:
    """Verifies CSV ontology IDs must exist as RDF subjects."""
    bundle = create_valid_bundle(tmp_path / "bundle")
    write_csv(
        bundle.paths.ingredients,
        ("ingredient_id", "canonical_name", "ontology_id"),
        (("garlic", "garlic", "Garlic"),),
    )

    report = KnowledgeBaseConsistencyValidator().validate(bundle)

    assert any(issue.code == "MISSING_RDF_ENTITY" for issue in report.issues)


def test_reports_manifest_count_mismatch(tmp_path: Path) -> None:
    """Verifies generated manifest counts must equal actual bundle contents."""
    bundle = create_valid_bundle(tmp_path / "bundle")
    manifest_path = bundle.paths.manifest
    document = json.loads(manifest_path.read_text(encoding="utf-8"))
    document["counts"]["triple_count"] = 999
    manifest_path.write_text(json.dumps(document), encoding="utf-8")
    bundle = JsonKnowledgeBaseManifestLoader().load(manifest_path)

    report = KnowledgeBaseConsistencyValidator().validate(bundle)

    assert any(
        issue.code == "MANIFEST_COUNT_MISMATCH"
        for issue in report.issues
    )
``

---

## File: `test\test_knowledge_base_manifest_loader.py`

``python
from __future__ import annotations

import json
from pathlib import Path

import pytest

from cuisine_assistant.knowledge_base import JsonKnowledgeBaseManifestLoader


def write_manifest(tmp_path: Path, document: dict) -> Path:
    """Writes a JSON knowledge base manifest fixture."""
    path = tmp_path / "knowledge_base.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def valid_document() -> dict:
    """Returns a valid curated knowledge base manifest."""
    return {
        "knowledge_base_id": "curated",
        "name": "Curated Demo",
        "version": "1.0",
        "source": "manual",
        "language": "en",
        "ontology_base_iri": "http://example.org/cuisine#",
        "counts": {
            "dish_count": 4,
            "ingredient_count": 13,
            "cuisine_count": 5,
            "triple_count": 120,
        },
    }


def test_loads_metadata_and_default_bundle_paths(tmp_path: Path) -> None:
    loader = JsonKnowledgeBaseManifestLoader()

    bundle = loader.load(write_manifest(tmp_path, valid_document()))

    assert bundle.metadata.knowledge_base_id == "curated"
    assert bundle.metadata.dish_count == 4
    assert bundle.paths.root == tmp_path
    assert bundle.paths.ontology == tmp_path / "cuisine.rdf"
    assert bundle.paths.manifest == tmp_path / "knowledge_base.json"


def test_supports_safe_relative_file_overrides(tmp_path: Path) -> None:
    document = valid_document()
    document["files"] = {
        "ontology": "ontology/generated.rdf",
        "recipes": "documents/recipes.csv",
        "manifest": "knowledge_base.json",
    }

    bundle = JsonKnowledgeBaseManifestLoader().load(
        write_manifest(tmp_path, document)
    )

    assert bundle.paths.ontology == tmp_path / "ontology/generated.rdf"
    assert bundle.paths.recipes == tmp_path / "documents/recipes.csv"


def test_rejects_missing_required_field(tmp_path: Path) -> None:
    document = valid_document()
    del document["ontology_base_iri"]

    with pytest.raises(ValueError, match="ontology_base_iri"):
        JsonKnowledgeBaseManifestLoader().load(
            write_manifest(tmp_path, document)
        )


def test_rejects_negative_or_non_integer_counts(tmp_path: Path) -> None:
    negative = valid_document()
    negative["counts"]["dish_count"] = -1
    with pytest.raises(ValueError, match="dish_count"):
        JsonKnowledgeBaseManifestLoader().load(
            write_manifest(tmp_path, negative)
        )

    invalid = valid_document()
    invalid["counts"]["triple_count"] = "120"
    with pytest.raises(ValueError, match="triple_count"):
        JsonKnowledgeBaseManifestLoader().load(
            write_manifest(tmp_path, invalid)
        )


def test_rejects_path_traversal_and_absolute_paths(tmp_path: Path) -> None:
    traversal = valid_document()
    traversal["files"] = {
        "ontology": "../outside.rdf",
        "manifest": "knowledge_base.json",
    }
    with pytest.raises(ValueError, match="escapes"):
        JsonKnowledgeBaseManifestLoader().load(
            write_manifest(tmp_path, traversal)
        )

    absolute = valid_document()
    absolute["files"] = {
        "ontology": str((tmp_path / "outside.rdf").resolve()),
        "manifest": "knowledge_base.json",
    }
    with pytest.raises(ValueError, match="relative"):
        JsonKnowledgeBaseManifestLoader().load(
            write_manifest(tmp_path, absolute)
        )


def test_rejects_image_related_fields_anywhere(tmp_path: Path) -> None:
    document = valid_document()
    document["import_options"] = {
        "image_urls": ["https://example.invalid/food.jpg"]
    }

    with pytest.raises(ValueError, match="Image-related"):
        JsonKnowledgeBaseManifestLoader().load(
            write_manifest(tmp_path, document)
        )


def test_rejects_manifest_mapping_to_another_file(tmp_path: Path) -> None:
    document = valid_document()
    document["files"] = {"manifest": "different.json"}

    with pytest.raises(ValueError, match="loaded manifest itself"):
        JsonKnowledgeBaseManifestLoader().load(
            write_manifest(tmp_path, document)
        )


def test_rejects_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "knowledge_base.json"
    path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid knowledge base JSON"):
        JsonKnowledgeBaseManifestLoader().load(path)

def test_supports_utf8_bom(tmp_path: Path) -> None:
    """Verifies Windows PowerShell generated UTF-8 manifests are supported."""
    path = tmp_path / "knowledge_base.json"
    path.write_text(
        json.dumps(valid_document()),
        encoding="utf-8-sig",
    )

    bundle = JsonKnowledgeBaseManifestLoader().load(path)

    assert bundle.metadata.knowledge_base_id == "curated"
``

---

## File: `test\test_knowledge_base_selector.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.application import (
    KnowledgeBaseSummary,
    SelectKnowledgeBaseResult,
)
from cuisine_assistant.cli.knowledge_base_selector import KnowledgeBaseSelector
from cuisine_assistant.knowledge_base.models import (
    KnowledgeBaseBundle,
    KnowledgeBaseMetadata,
    KnowledgeBasePaths,
)


class StubSelectionUseCase:
    """Provides deterministic summaries and selections for CLI selector tests."""

    def __init__(self, summaries, result) -> None:
        self._summaries = summaries
        self._result = result
        self.received_id: str | None = None

    def list_available(self):
        return self._summaries

    def execute(self, knowledge_base_id: str):
        self.received_id = knowledge_base_id
        return self._result


def create_result(tmp_path: Path) -> SelectKnowledgeBaseResult:
    """Creates one selected bundle result for selector tests."""
    metadata = KnowledgeBaseMetadata(
        knowledge_base_id="curated",
        name="Curated Demo",
        version="1.0",
        source="manual",
        language="en",
        ontology_base_iri="http://example.org/cuisine#",
    )
    return SelectKnowledgeBaseResult(
        KnowledgeBaseBundle(
            metadata=metadata,
            paths=KnowledgeBasePaths.from_root(tmp_path / "curated"),
        )
    )


def test_selects_bundle_by_numeric_choice(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """Verifies a displayed bundle can be selected by its menu number."""
    summary = KnowledgeBaseSummary(
        knowledge_base_id="curated",
        name="Curated Demo",
        version="1.0",
        source="manual",
        language="en",
        dish_count=4,
        ingredient_count=13,
        cuisine_count=5,
        triple_count=120,
    )
    use_case = StubSelectionUseCase((summary,), create_result(tmp_path))
    monkeypatch.setattr("builtins.input", lambda _: "1")

    result = KnowledgeBaseSelector(use_case).select()

    assert result.knowledge_base_id == "curated"
    assert use_case.received_id == "curated"


def test_rejects_empty_registry(tmp_path: Path) -> None:
    """Verifies the CLI fails clearly when no complete bundle is available."""
    use_case = StubSelectionUseCase((), create_result(tmp_path))

    try:
        KnowledgeBaseSelector(use_case).select()
    except RuntimeError as error:
        assert "No valid knowledge base bundle" in str(error)
    else:
        raise AssertionError("Expected empty registry to raise RuntimeError")
``

---

## File: `test\test_knowledge_based_dish_recommender.py`

``python
from __future__ import annotations

from collections.abc import Iterable

import pytest

from cuisine_assistant.domain.models import (
    Cuisine,
    CuisinePrediction,
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    LinkedIngredient,
    MatchMethod,
)
from cuisine_assistant.domain.ports import IngredientCatalog, KnowledgeGraphRepository
from cuisine_assistant.domain.recommendation_models import (
    CuisinePreference,
    Dish,
    RecommendationRequest,
)
from cuisine_assistant.domain.recommendation_ports import DishCatalog
from cuisine_assistant.recommendation import KnowledgeBasedDishRecommender


class InMemoryDishCatalog(DishCatalog):
    """Provides deterministic dishes for recommender tests."""

    def __init__(self) -> None:
        self._dishes = (
            Dish("chicken_paprikash", "Chicken Paprikash", "ChickenPaprikash", "MainCourse", "hungarian"),
            Dish("thai_chicken_curry", "Thai Chicken Curry", "ThaiChickenCurry", "MainCourse", "thai"),
        )

    def get_by_id(self, dish_id: str) -> Dish | None:
        return next((item for item in self._dishes if item.dish_id == dish_id), None)

    def get_by_ontology_id(self, ontology_id: str) -> Dish | None:
        return next((item for item in self._dishes if item.ontology_id == ontology_id), None)

    def list_all(self) -> tuple[Dish, ...]:
        return self._dishes


class InMemoryIngredientCatalog(IngredientCatalog):
    """Provides ingredient identifier mappings for recommender tests."""

    def __init__(self) -> None:
        self._items = (
            Ingredient("chicken", "chicken", IngredientCategory.MEAT, "Chicken"),
            Ingredient("paprika", "paprika", IngredientCategory.SPICE, "Paprika"),
            Ingredient("onion", "onion", IngredientCategory.VEGETABLE, "Onion"),
            Ingredient("sour_cream", "sour cream", IngredientCategory.DAIRY_PRODUCT, "SourCream"),
            Ingredient("coconut_milk", "coconut milk", IngredientCategory.DAIRY_ALTERNATIVE, "CoconutMilk"),
            Ingredient("lemongrass", "lemongrass", IngredientCategory.HERB, "Lemongrass"),
        )

    def get_by_id(self, ingredient_id: str) -> Ingredient | None:
        return next((item for item in self._items if item.ingredient_id == ingredient_id), None)

    def get_by_ontology_id(self, ontology_id: str) -> Ingredient | None:
        return next((item for item in self._items if item.ontology_id == ontology_id), None)

    def list_all(self) -> tuple[Ingredient, ...]:
        return self._items


class InMemoryKnowledgeGraph(KnowledgeGraphRepository):
    """Provides dish and ingredient graph relations for recommender tests."""

    _dish_ingredients = {
        "ChickenPaprikash": ("Chicken", "Paprika", "Onion", "SourCream"),
        "ThaiChickenCurry": ("Chicken", "CoconutMilk", "Lemongrass"),
    }

    def get_entity_reference(self, ontology_id: str):
        return None

    def get_entity_types(self, ontology_id: str) -> tuple[str, ...]:
        return ()

    def find_dish_ids_by_ingredient_ids(self, ingredient_ontology_ids: Iterable[str]) -> tuple[str, ...]:
        requested = set(ingredient_ontology_ids)
        return tuple(sorted(dish for dish, ingredients in self._dish_ingredients.items() if requested.intersection(ingredients)))

    def get_dish_ingredient_ids(self, dish_ontology_id: str) -> tuple[str, ...]:
        return self._dish_ingredients.get(dish_ontology_id, ())

    def get_dish_cuisine_id(self, dish_ontology_id: str) -> str | None:
        return {"ChickenPaprikash": "HungarianCuisine", "ThaiChickenCurry": "ThaiCuisine"}.get(dish_ontology_id)


def linked(ingredient_id: str, ontology_id: str, category: IngredientCategory) -> LinkedIngredient:
    """Creates one linked ingredient fixture."""
    text = ingredient_id.replace("_", " ")
    extracted = ExtractedIngredient(text, text, 0, len(text), ingredient_id, MatchMethod.EXACT, 1.0, (ingredient_id,))
    ingredient = Ingredient(ingredient_id, text, category, ontology_id)
    return LinkedIngredient(extracted, ingredient, None)


def create_recommender(**kwargs) -> KnowledgeBasedDishRecommender:
    """Creates the recommender with deterministic in-memory adapters."""
    return KnowledgeBasedDishRecommender(
        InMemoryDishCatalog(),
        InMemoryIngredientCatalog(),
        InMemoryKnowledgeGraph(),
        **kwargs,
    )


def hungarian_prediction(score: float = 0.8) -> CuisinePrediction:
    """Creates a Hungarian cuisine prediction fixture."""
    cuisine = Cuisine("hungarian", "Hungarian cuisine", "HungarianCuisine", "EuropeanCuisine")
    return CuisinePrediction(cuisine, score, 1)


def test_ranks_full_ingredient_match_first() -> None:
    request = RecommendationRequest(
        linked_ingredients=(
            linked("chicken", "Chicken", IngredientCategory.MEAT),
            linked("paprika", "Paprika", IngredientCategory.SPICE),
            linked("onion", "Onion", IngredientCategory.VEGETABLE),
            linked("sour_cream", "SourCream", IngredientCategory.DAIRY_PRODUCT),
        ),
        cuisine_predictions=(hungarian_prediction(),),
    )
    result = create_recommender().recommend(request)
    assert result.best_recommendation is not None
    assert result.best_recommendation.dish.dish_id == "chicken_paprikash"
    assert result.best_recommendation.score == pytest.approx(0.94)
    assert result.best_recommendation.evidence.ingredient_match_score == 1.0


def test_explicit_preference_overrides_inferred_cuisine_score() -> None:
    request = RecommendationRequest(
        linked_ingredients=(linked("chicken", "Chicken", IngredientCategory.MEAT),),
        cuisine_predictions=(hungarian_prediction(),),
        preferred_cuisine=CuisinePreference("thai", "ThaiCuisine", "Thai food", 1.0),
    )
    result = create_recommender().recommend(request)
    assert result.best_recommendation is not None
    assert result.best_recommendation.dish.cuisine_id == "thai"
    assert result.best_recommendation.evidence.used_explicit_cuisine_preference is True


def test_strict_preference_filters_other_cuisines() -> None:
    request = RecommendationRequest(
        linked_ingredients=(linked("chicken", "Chicken", IngredientCategory.MEAT),),
        preferred_cuisine=CuisinePreference("thai", "ThaiCuisine", "only Thai", 1.0, strict=True),
    )
    result = create_recommender().recommend(request)
    assert tuple(item.dish.cuisine_id for item in result.recommendations) == ("thai",)


def test_empty_ingredient_request_returns_no_recommendation() -> None:
    result = create_recommender().recommend(RecommendationRequest(linked_ingredients=()))
    assert result.recommendations == ()


def test_rejects_invalid_weights() -> None:
    with pytest.raises(ValueError, match="add up"):
        create_recommender(ingredient_weight=0.8, inferred_cuisine_weight=0.3)
``

---

## File: `test\test_knowledge_graph_repository_port.py`

``python
from __future__ import annotations

from collections.abc import Iterable

from cuisine_assistant.domain.models import OntologyEntityReference
from cuisine_assistant.domain.ports import KnowledgeGraphRepository


class InMemoryKnowledgeGraphRepository(KnowledgeGraphRepository):
    def __init__(self) -> None:
        self._base_iri = "http://example.org/cuisine#"
        self._types = {
            "Tomato": ("Vegetable",),
            "Mozzarella": ("DairyProduct",),
            "MargheritaPizza": ("MainCourse", "Dish"),
            "ItalianCuisine": ("EuropeanCuisine",),
        }
        self._dish_ingredients = {
            "MargheritaPizza": ("Tomato", "Mozzarella", "Basil", "OliveOil"),
        }
        self._dish_cuisines = {
            "MargheritaPizza": "ItalianCuisine",
        }

    def get_entity_reference(
        self,
        ontology_id: str,
    ) -> OntologyEntityReference | None:
        types = self._types.get(ontology_id)
        if types is None:
            return None
        return OntologyEntityReference(
            ontology_id=ontology_id,
            iri=f"{self._base_iri}{ontology_id}",
            rdf_types=types,
            exists_in_knowledge_graph=True,
        )

    def get_entity_types(self, ontology_id: str) -> tuple[str, ...]:
        return self._types.get(ontology_id, ())

    def find_dish_ids_by_ingredient_ids(
        self,
        ingredient_ontology_ids: Iterable[str],
    ) -> tuple[str, ...]:
        requested = set(ingredient_ontology_ids)
        if not requested:
            return ()
        matches = [
            dish_id
            for dish_id, ingredient_ids in self._dish_ingredients.items()
            if requested.intersection(ingredient_ids)
        ]
        return tuple(sorted(matches))

    def get_dish_ingredient_ids(self, dish_ontology_id: str) -> tuple[str, ...]:
        return self._dish_ingredients.get(dish_ontology_id, ())

    def get_dish_cuisine_id(self, dish_ontology_id: str) -> str | None:
        return self._dish_cuisines.get(dish_ontology_id)


def create_repository() -> KnowledgeGraphRepository:
    return InMemoryKnowledgeGraphRepository()


def test_get_entity_reference_returns_technology_independent_reference() -> None:
    reference = create_repository().get_entity_reference("Tomato")

    assert reference is not None
    assert reference.iri == "http://example.org/cuisine#Tomato"
    assert reference.rdf_types == ("Vegetable",)
    assert reference.exists_in_knowledge_graph is True


def test_unknown_entity_returns_none_and_empty_types() -> None:
    repository = create_repository()

    assert repository.get_entity_reference("Unknown") is None
    assert repository.get_entity_types("Unknown") == ()


def test_find_dishes_by_ingredient_ids_returns_matching_dishes() -> None:
    dishes = create_repository().find_dish_ids_by_ingredient_ids(
        ("Tomato", "Mozzarella")
    )

    assert dishes == ("MargheritaPizza",)


def test_empty_ingredient_query_returns_no_dishes() -> None:
    assert create_repository().find_dish_ids_by_ingredient_ids(()) == ()


def test_get_dish_relations_returns_graph_identifiers() -> None:
    repository = create_repository()

    assert repository.get_dish_ingredient_ids("MargheritaPizza") == (
        "Tomato",
        "Mozzarella",
        "Basil",
        "OliveOil",
    )
    assert repository.get_dish_cuisine_id("MargheritaPizza") == "ItalianCuisine"


def test_unknown_dish_returns_empty_relations() -> None:
    repository = create_repository()

    assert repository.get_dish_ingredient_ids("UnknownDish") == ()
    assert repository.get_dish_cuisine_id("UnknownDish") is None
``

---

## File: `test\test_lexical_cuisine_preference_extractor.py`

``python
from __future__ import annotations

from collections.abc import Iterable

from cuisine_assistant.domain.models import Cuisine
from cuisine_assistant.domain.recommendation_ports import CuisinePreferenceCatalog
from cuisine_assistant.nlp.lexical_cuisine_preference_extractor import (
    LexicalCuisinePreferenceExtractor,
)


class InMemoryCuisinePreferenceCatalog(CuisinePreferenceCatalog):
    """Provides deterministic cuisine aliases for lexical extractor tests."""

    def __init__(self) -> None:
        hungarian = Cuisine(
            cuisine_id="hungarian",
            name="Hungarian cuisine",
            ontology_id="HungarianCuisine",
            cuisine_group="EuropeanCuisine",
        )
        italian = Cuisine(
            cuisine_id="italian",
            name="Italian cuisine",
            ontology_id="ItalianCuisine",
            cuisine_group="EuropeanCuisine",
        )
        self._aliases = {
            "hungarian": hungarian,
            "hungarian food": hungarian,
            "hungarian cuisine": hungarian,
            "italian": italian,
            "italian food": italian,
            "italian cuisine": italian,
        }

    def find_by_alias(self, normalized_alias: str) -> Cuisine | None:
        return self._aliases.get(normalized_alias)

    def aliases(self) -> Iterable[str]:
        return self._aliases.keys()


def create_extractor() -> LexicalCuisinePreferenceExtractor:
    """Creates the lexical cuisine preference extractor for tests."""
    return LexicalCuisinePreferenceExtractor(
        InMemoryCuisinePreferenceCatalog()
    )


def test_extracts_explicit_cuisine_preference() -> None:
    preference = create_extractor().extract(
        "I have chicken and paprika and I would like Hungarian food."
    )

    assert preference is not None
    assert preference.cuisine_id == "hungarian"
    assert preference.ontology_id == "HungarianCuisine"
    assert preference.source_text == "Hungarian food"
    assert preference.match_score == 1.0
    assert preference.strict is False


def test_prefers_longest_alias() -> None:
    preference = create_extractor().extract(
        "I would like Hungarian cuisine tonight."
    )

    assert preference is not None
    assert preference.source_text == "Hungarian cuisine"


def test_is_case_insensitive() -> None:
    preference = create_extractor().extract(
        "Please recommend ITALIAN FOOD."
    )

    assert preference is not None
    assert preference.cuisine_id == "italian"


def test_avoids_partial_word_matches() -> None:
    preference = create_extractor().extract(
        "This ingredient was prepared in an Italianate style."
    )

    assert preference is None


def test_returns_none_when_no_cuisine_is_mentioned() -> None:
    preference = create_extractor().extract(
        "I have chicken, paprika, onion and sour cream."
    )

    assert preference is None


def test_detects_strict_cuisine_request() -> None:
    preference = create_extractor().extract(
        "Only recommend Hungarian dishes."
    )

    assert preference is not None
    assert preference.cuisine_id == "hungarian"
    assert preference.strict is True


def test_empty_input_returns_none() -> None:
    assert create_extractor().extract("   ") is None
``

---

## File: `test\test_link_ingredients.py`

``python
from __future__ import annotations

from collections.abc import Iterable

from cuisine_assistant.application import LinkIngredientsUseCase
from cuisine_assistant.domain.models import (
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    MatchMethod,
    OntologyEntityReference,
)
from cuisine_assistant.domain.ports import (
    IngredientCatalog,
    IngredientExtractor,
    KnowledgeGraphRepository,
)
from cuisine_assistant.linking import IngredientEntityLinker


class StubIngredientExtractor(IngredientExtractor):
    def extract(self, recipe_text: str) -> list[ExtractedIngredient]:
        return [
            ExtractedIngredient(
                surface_form="tomatoes",
                normalized_text="tomatoes",
                start_char=0,
                end_char=8,
                matched_ingredient_id="tomato",
                match_method=MatchMethod.ALIAS,
                match_score=1.0,
                candidate_ids=("tomato",),
            ),
            ExtractedIngredient(
                surface_form="paprika",
                normalized_text="paprika",
                start_char=10,
                end_char=17,
                matched_ingredient_id="paprika",
                match_method=MatchMethod.EXACT,
                match_score=1.0,
                candidate_ids=("paprika",),
            ),
            ExtractedIngredient(
                surface_form="gochujang",
                normalized_text="gochujang",
                start_char=19,
                end_char=28,
                matched_ingredient_id=None,
                match_method=MatchMethod.UNMATCHED,
                match_score=0.0,
            ),
        ]


class FailingExtractor(IngredientExtractor):
    def extract(self, recipe_text: str) -> list[ExtractedIngredient]:
        raise AssertionError("Extractor must not run for blank input")


class InMemoryIngredientCatalog(IngredientCatalog):
    def __init__(self) -> None:
        self._ingredients = (
            Ingredient(
                ingredient_id="tomato",
                canonical_name="tomato",
                category=IngredientCategory.VEGETABLE,
                ontology_id="Tomato",
            ),
            Ingredient(
                ingredient_id="paprika",
                canonical_name="paprika",
                category=IngredientCategory.SPICE,
                ontology_id="Paprika",
            ),
        )
        self._by_id = {
            ingredient.ingredient_id: ingredient
            for ingredient in self._ingredients
        }

    def get_by_id(self, ingredient_id: str) -> Ingredient | None:
        return self._by_id.get(ingredient_id)

    def get_by_ontology_id(self, ontology_id: str) -> Ingredient | None:
        return next(
            (
                item
                for item in self._ingredients
                if item.ontology_id == ontology_id
            ),
            None,
        )

    def list_all(self) -> tuple[Ingredient, ...]:
        return self._ingredients


class InMemoryKnowledgeGraphRepository(KnowledgeGraphRepository):
    def get_entity_reference(
        self,
        ontology_id: str,
    ) -> OntologyEntityReference | None:
        if ontology_id != "Tomato":
            return None
        return OntologyEntityReference(
            ontology_id="Tomato",
            iri="http://example.org/cuisine#Tomato",
            rdf_types=("Vegetable",),
            exists_in_knowledge_graph=True,
        )

    def get_entity_types(self, ontology_id: str) -> tuple[str, ...]:
        return ("Vegetable",) if ontology_id == "Tomato" else ()

    def find_dish_ids_by_ingredient_ids(
        self,
        ingredient_ontology_ids: Iterable[str],
    ) -> tuple[str, ...]:
        return ()

    def get_dish_ingredient_ids(self, dish_ontology_id: str) -> tuple[str, ...]:
        return ()

    def get_dish_cuisine_id(self, dish_ontology_id: str) -> str | None:
        return None


def create_linker() -> IngredientEntityLinker:
    return IngredientEntityLinker(
        InMemoryIngredientCatalog(),
        InMemoryKnowledgeGraphRepository(),
    )


def test_executes_extraction_and_linking_pipeline() -> None:
    use_case = LinkIngredientsUseCase(
        StubIngredientExtractor(),
        create_linker(),
    )

    result = use_case.execute("tomatoes, paprika and gochujang")

    assert len(result.linked_ingredients) == 3
    assert result.linked_count == 1
    assert result.catalog_only_count == 1
    assert result.unmatched_count == 1


def test_preserves_extraction_order() -> None:
    use_case = LinkIngredientsUseCase(
        StubIngredientExtractor(),
        create_linker(),
    )

    result = use_case.execute("example")

    assert tuple(
        item.extracted.surface_form
        for item in result.linked_ingredients
    ) == ("tomatoes", "paprika", "gochujang")


def test_blank_input_returns_empty_result_without_running_extractor() -> None:
    use_case = LinkIngredientsUseCase(
        FailingExtractor(),
        create_linker(),
    )

    result = use_case.execute("   ")

    assert result.linked_ingredients == ()
    assert result.linked_count == 0
    assert result.catalog_only_count == 0
    assert result.unmatched_count == 0
``

---

## File: `test\test_link_result_formatter.py`

``python
from __future__ import annotations

from cuisine_assistant.application import LinkIngredientsResult
from cuisine_assistant.cli import LinkIngredientsResultFormatter
from cuisine_assistant.domain.models import (
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    LinkedIngredient,
    MatchMethod,
    OntologyEntityReference,
)


def create_linked_tomato() -> LinkedIngredient:
    """Creates a fully linked ingredient for formatter tests."""
    extracted = ExtractedIngredient(
        surface_form="fresh tomatoes",
        normalized_text="fresh tomatoes",
        start_char=0,
        end_char=14,
        matched_ingredient_id="tomato",
        match_method=MatchMethod.ALIAS,
        match_score=1.0,
        candidate_ids=("tomato",),
    )
    ingredient = Ingredient(
        ingredient_id="tomato",
        canonical_name="tomato",
        category=IngredientCategory.VEGETABLE,
        ontology_id="Tomato",
    )
    reference = OntologyEntityReference(
        ontology_id="Tomato",
        iri="http://example.org/cuisine#Tomato",
        rdf_types=("Vegetable",),
        exists_in_knowledge_graph=True,
    )
    return LinkedIngredient(extracted, ingredient, reference)


def create_unmatched_gochujang() -> LinkedIngredient:
    """Creates an unmatched ingredient for formatter tests."""
    extracted = ExtractedIngredient(
        surface_form="gochujang",
        normalized_text="gochujang",
        start_char=16,
        end_char=25,
        matched_ingredient_id=None,
        match_method=MatchMethod.UNMATCHED,
        match_score=0.0,
    )
    return LinkedIngredient(extracted, None, None)


def test_formats_linked_and_unmatched_ingredients() -> None:
    formatter = LinkIngredientsResultFormatter()
    result = LinkIngredientsResult(
        linked_ingredients=(
            create_linked_tomato(),
            create_unmatched_gochujang(),
        )
    )

    output = formatter.format(result)

    assert "Canonical ingredient: tomato" in output
    assert "OWL entity: Tomato" in output
    assert "RDF types: Vegetable" in output
    assert "Knowledge graph status: linked" in output
    assert "Status: unmatched" in output
    assert "Linked to knowledge graph: 1" in output
    assert "Unmatched: 1" in output


def test_formats_empty_result() -> None:
    formatter = LinkIngredientsResultFormatter()

    assert formatter.format(LinkIngredientsResult(())) == (
        "No ingredients were detected."
    )
``

---

## File: `test\test_package_curated_knowledge_base.py`

``python
from __future__ import annotations

import csv
import json
from pathlib import Path

from rdflib import Graph, Namespace, RDF

from scripts.package_curated_knowledge_base import (
    BundleSource,
    CuratedKnowledgeBasePackager,
)


def write_csv(path: Path, headers: list[str], rows: list[list[str]]) -> None:
    """Writes one source CSV fixture for packager tests."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(headers)
        writer.writerows(rows)


def create_source_project(root: Path) -> None:
    """Creates all required curated source files without any image content."""
    ontology = root / "ontology" / "cuisine.rdf"
    ontology.parent.mkdir(parents=True)
    graph = Graph()
    namespace = Namespace("http://example.org/cuisine#")
    graph.add((namespace.Tomato, RDF.type, namespace.Vegetable))
    graph.serialize(ontology, format="xml")

    processed = root / "data" / "processed"
    files = {
        "ingredients.csv": (["ingredient_id"], [["tomato"]]),
        "ingredient_aliases.csv": (["alias"], [["tomatoes"]]),
        "cuisines.csv": (["cuisine_id"], [["italian"]]),
        "cuisine_aliases.csv": (["alias"], [["italian food"]]),
        "cuisine_ingredients.csv": (["cuisine_id"], [["italian"]]),
        "dishes.csv": (["dish_id"], [["tomato_dish"]]),
        "dish_ingredients.csv": (["dish_id"], [["tomato_dish"]]),
        "recipes.csv": (["recipe_id"], [["r1"]]),
        "search_index.csv": (["normalized_term"], [["tomatoes"]]),
    }
    for name, (headers, rows) in files.items():
        write_csv(processed / name, headers, rows)


def test_packages_complete_bundle_and_generates_counts(tmp_path: Path) -> None:
    """Verifies all curated files switch together with generated metadata."""
    create_source_project(tmp_path)
    destination = tmp_path / "knowledge_bases" / "curated"

    CuratedKnowledgeBasePackager(
        BundleSource(tmp_path),
        destination,
        "http://example.org/cuisine#",
    ).package()

    expected = {
        "knowledge_base.json",
        "cuisine.rdf",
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
    assert {path.name for path in destination.iterdir()} == expected
    manifest = json.loads(
        (destination / "knowledge_base.json").read_text(encoding="utf-8")
    )
    assert manifest["counts"]["dish_count"] == 1
    assert manifest["counts"]["ingredient_count"] == 1
    assert manifest["counts"]["cuisine_count"] == 1
    assert manifest["counts"]["triple_count"] == 1


def test_fails_without_required_source_file(tmp_path: Path) -> None:
    """Verifies an incomplete source set never replaces the destination bundle."""
    create_source_project(tmp_path)
    (tmp_path / "data" / "processed" / "recipes.csv").unlink()
    destination = tmp_path / "knowledge_bases" / "curated"

    try:
        CuratedKnowledgeBasePackager(
            BundleSource(tmp_path),
            destination,
            "http://example.org/cuisine#",
        ).package()
    except FileNotFoundError as error:
        assert "recipes.csv" in str(error)
    else:
        raise AssertionError("Expected missing source file to stop packaging")
    assert not destination.exists()
``

---

## File: `test\test_question_answer_bootstrap.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.bootstrap import (
    ApplicationSettings,
    build_application_container,
)
from cuisine_assistant.knowledge_base import JsonKnowledgeBaseManifestLoader


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_settings_keep_bounded_rag_defaults() -> None:
    """Verifies default RAG limits remain small and deterministic."""
    settings = ApplicationSettings()

    assert settings.maximum_rag_documents == 3
    assert settings.maximum_rag_graph_facts == 20
    assert settings.maximum_rag_excerpt_characters == 700
    assert settings.maximum_answer_graph_facts == 4


def test_settings_reject_invalid_rag_limits() -> None:
    """Verifies invalid context bounds fail at bootstrap configuration."""
    with pytest.raises(ValueError, match="maximum_rag_documents"):
        ApplicationSettings(maximum_rag_documents=0)
    with pytest.raises(ValueError, match="maximum_rag_excerpt_characters"):
        ApplicationSettings(maximum_rag_excerpt_characters=49)


def test_curated_bundle_bootstrap_exposes_question_answering() -> None:
    """Verifies the selected bundle builds the complete grounded QA pipeline."""
    manifest = (
        PROJECT_ROOT
        / "knowledge_bases"
        / "curated"
        / "knowledge_base.json"
    )
    if not manifest.is_file():
        pytest.skip("Curated bundle is not available")

    bundle = JsonKnowledgeBaseManifestLoader().load(manifest)
    container = build_application_container(bundle, ApplicationSettings())
    result = container.ask_cuisine_question.execute(
        "What Hungarian dish uses chicken and paprika?"
    )

    assert container.ask_cuisine_question is not None
    assert result.question == (
        "What Hungarian dish uses chicken and paprika?"
    )
    assert result.context.question == result.question
    assert result.answer.text
    assert (
        result.has_grounded_answer
        or result.answer.insufficient_evidence
    )
``

---

## File: `test\test_question_answer_cli.py`

``python
from __future__ import annotations

from types import SimpleNamespace

from cuisine_assistant.cli.console import ConsoleApplication


class StubQuestionUseCase:
    """Captures the CLI question and returns a configured result."""

    def __init__(self, result) -> None:
        self.result = result
        self.received_question = None

    def execute(self, question: str):
        self.received_question = question
        return self.result


class StubFormatter:
    """Returns fixed text and captures the formatted result."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.received = None

    def format(self, result):
        self.received = result
        return self.text


def test_cli_option_five_runs_grounded_question_answering(
    monkeypatch,
    capsys,
) -> None:
    """Verifies menu option five sends the question through the QA pipeline."""
    qa_result = SimpleNamespace()
    qa_use_case = StubQuestionUseCase(qa_result)
    qa_formatter = StubFormatter("Grounded answer [D1]")
    inputs = iter(("5", "What dish uses paprika?", "6"))
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))

    application = ConsoleApplication(
        knowledge_base=SimpleNamespace(name="Test KB", version="1.0"),
        link_ingredients=SimpleNamespace(),
        classify_recipe=SimpleNamespace(),
        recommend_dishes=SimpleNamespace(),
        search_recipes=SimpleNamespace(),
        ask_cuisine_question=qa_use_case,
        link_formatter=SimpleNamespace(),
        classification_formatter=SimpleNamespace(),
        recommendation_formatter=SimpleNamespace(),
        recipe_search_formatter=SimpleNamespace(),
        grounded_answer_formatter=qa_formatter,
    )

    application.run()

    output = capsys.readouterr().out
    assert "5 - Ask a grounded cuisine question" in output
    assert "Grounded answer [D1]" in output
    assert qa_use_case.received_question == "What dish uses paprika?"
    assert qa_formatter.received is qa_result
``

---

## File: `test\test_rag_context_builder.py`

``python
from __future__ import annotations

from types import SimpleNamespace

from cuisine_assistant.rag import (
    RagContextBuilder,
    RagGraphFact,
    RagKnowledgeGraphFactProvider,
)


class StubFactProvider(RagKnowledgeGraphFactProvider):
    """Returns deterministic graph facts and captures requested dishes."""

    def __init__(self) -> None:
        self.received_dish_ids = ()
        self.received_limit = 0

    def facts_for_dishes(self, dish_ids, maximum_facts):
        self.received_dish_ids = dish_ids
        self.received_limit = maximum_facts
        return (
            RagGraphFact(
                "ChickenPaprikash",
                "belongsToCuisine",
                "Hungarian cuisine",
                "urn:test#ChickenPaprikash",
            ),
            RagGraphFact(
                "ChickenPaprikash",
                "hasIngredient",
                "Paprika",
                "urn:test#ChickenPaprikash",
            ),
        )


def search_result():
    """Creates one application search result compatible with the builder."""
    document = SimpleNamespace(
        recipe_id="r001",
        dish_id="chicken_paprikash",
        title="Traditional Chicken Paprikash",
        searchable_text=(
            "Traditional Chicken Paprikash. Cook chicken with paprika, "
            "onion and sour cream."
        ),
        ingredient_text="chicken; paprika; onion; sour cream",
        cuisine_id="hungarian",
        source="manual",
        source_url="https://example.org/r001",
        license_name="CC BY 4.0",
    )
    hit = SimpleNamespace(document=document, score=0.93)
    ingredient = SimpleNamespace(ingredient_id="paprika")
    linked = SimpleNamespace(ingredient=ingredient)
    return SimpleNamespace(
        query_text="Find Hungarian chicken with paprika.",
        search=SimpleNamespace(hits=(hit,)),
        linking=SimpleNamespace(linked_ingredients=(linked,)),
        cuisine_preference=SimpleNamespace(cuisine_id="hungarian"),
    )


def test_builds_grounded_bounded_rag_context() -> None:
    """Verifies documents, RDF facts, sources, and query entities are combined."""
    provider = StubFactProvider()
    builder = RagContextBuilder(
        provider,
        maximum_documents=1,
        maximum_graph_facts=10,
    )

    context = builder.build(search_result())

    assert context.question == "Find Hungarian chicken with paprika."
    assert context.documents[0].recipe_id == "r001"
    assert context.documents[0].ingredients == (
        "chicken",
        "paprika",
        "onion",
        "sour cream",
    )
    assert context.sources[0].source_url == "https://example.org/r001"
    assert context.linked_ingredient_ids == ("paprika",)
    assert context.cuisine_id == "hungarian"
    assert provider.received_dish_ids == ("chicken_paprikash",)
    assert provider.received_limit == 10
    assert len(context.graph_facts) == 2


def test_renders_prompt_context_with_document_graph_and_source_ids() -> None:
    """Verifies deterministic labels can be referenced by an answer generator."""
    context = RagContextBuilder(StubFactProvider()).build(search_result())

    rendered = context.to_prompt_context()

    assert "[D1] Traditional Chicken Paprikash" in rendered
    assert "[G1] ChickenPaprikash belongsToCuisine" in rendered
    assert "[S1] Traditional Chicken Paprikash" in rendered
    assert "Linked ingredients: paprika" in rendered
    assert "Cuisine preference: hungarian" in rendered


def test_truncates_long_excerpt_at_word_boundary() -> None:
    """Verifies document context stays bounded for later model prompts."""
    result = search_result()
    long_document = SimpleNamespace(
        **{
            **vars(result.search.hits[0].document),
            "searchable_text": "ingredient " * 100,
        }
    )
    result.search = SimpleNamespace(
        hits=(SimpleNamespace(document=long_document, score=0.9),)
    )

    context = RagContextBuilder(
        StubFactProvider(),
        maximum_excerpt_characters=80,
    ).build(result)

    assert len(context.documents[0].excerpt) <= 83
    assert context.documents[0].excerpt.endswith("...")
``

---

## File: `test\test_rdflib_rag_fact_provider.py`

``python
from __future__ import annotations

import csv
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, RDFS

from cuisine_assistant.rag import RdfLibRagFactProvider


def test_returns_deterministic_dish_graph_facts(tmp_path: Path) -> None:
    """Verifies CSV dish IDs are resolved to labeled RDF facts."""
    base = "http://example.org/cuisine#"
    ns = Namespace(base)
    graph = Graph()
    graph.add((ns.ChickenPaprikash, RDF.type, ns.Dish))
    graph.add((ns.ChickenPaprikash, ns.belongsToCuisine, ns.HungarianCuisine))
    graph.add((ns.ChickenPaprikash, ns.hasIngredient, ns.Paprika))
    graph.add((ns.HungarianCuisine, RDFS.label, Literal("Hungarian cuisine")))
    graph.add((ns.Paprika, RDFS.label, Literal("paprika")))
    ontology = tmp_path / "cuisine.rdf"
    graph.serialize(ontology, format="xml")
    dishes = tmp_path / "dishes.csv"
    with dishes.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(
            target,
            fieldnames=("dish_id", "ontology_id"),
        )
        writer.writeheader()
        writer.writerow(
            {
                "dish_id": "chicken_paprikash",
                "ontology_id": "ChickenPaprikash",
            }
        )

    provider = RdfLibRagFactProvider(ontology, dishes, base)
    facts = provider.facts_for_dishes(("chicken_paprikash",), 10)

    assert any(
        fact.predicate == "belongsToCuisine"
        and fact.object_value == "Hungarian cuisine"
        for fact in facts
    )
    assert any(
        fact.predicate == "hasIngredient"
        and fact.object_value == "paprika"
        for fact in facts
    )
    assert any(
        fact.predicate == "type"
        and fact.object_value == "Dish"
        for fact in facts
    )
    
def test_skips_empty_rdf_literal_values(
    tmp_path: Path,
) -> None:
    """Verifies empty RDF labels do not create invalid RAG facts."""
    base_iri = "http://example.org/cuisine#"
    namespace = Namespace(base_iri)

    graph = Graph()
    graph.add(
        (
            namespace.TestDish,
            RDF.type,
            namespace.Dish,
        )
    )
    graph.add(
        (
            namespace.TestDish,
            RDFS.label,
            Literal(""),
        )
    )

    ontology_path = tmp_path / "cuisine.rdf"
    graph.serialize(
        ontology_path,
        format="xml",
    )

    dishes_path = tmp_path / "dishes.csv"

    with dishes_path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as target:
        writer = csv.DictWriter(
            target,
            fieldnames=(
                "dish_id",
                "ontology_id",
            ),
        )
        writer.writeheader()
        writer.writerow(
            {
                "dish_id": "test_dish",
                "ontology_id": "TestDish",
            }
        )

    provider = RdfLibRagFactProvider(
        ontology_path=ontology_path,
        dishes_csv=dishes_path,
        ontology_base_iri=base_iri,
    )

    facts = provider.facts_for_dishes(
        ("test_dish",),
        maximum_facts=10,
    )

    assert all(
        fact.object_value.strip()
        for fact in facts
    )
    assert not any(
        fact.predicate == "label"
        for fact in facts
    )
``

---

## File: `test\test_rdflib_repository.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest
from rdflib import Graph, Namespace, OWL, RDF

from cuisine_assistant.knowledge_graph.rdflib_repository import (
    RdfLibKnowledgeGraphRepository,
)


BASE_IRI = "http://example.org/cuisine#"
CUISINE = Namespace(BASE_IRI)


def create_ontology(tmp_path: Path) -> Path:
    graph = Graph()
    graph.add((CUISINE.Vegetable, RDF.type, OWL.Class))
    graph.add((CUISINE.DairyProduct, RDF.type, OWL.Class))
    graph.add((CUISINE.MainCourse, RDF.type, OWL.Class))
    graph.add((CUISINE.EuropeanCuisine, RDF.type, OWL.Class))
    graph.add((CUISINE.hasIngredient, RDF.type, OWL.ObjectProperty))
    graph.add((CUISINE.belongsToCuisine, RDF.type, OWL.ObjectProperty))
    graph.add((CUISINE.Tomato, RDF.type, CUISINE.Vegetable))
    graph.add((CUISINE.Mozzarella, RDF.type, CUISINE.DairyProduct))
    graph.add((CUISINE.Basil, RDF.type, CUISINE.Herb))
    graph.add((CUISINE.OliveOil, RDF.type, CUISINE.Oil))
    graph.add((CUISINE.ItalianCuisine, RDF.type, CUISINE.EuropeanCuisine))
    graph.add((CUISINE.MargheritaPizza, RDF.type, CUISINE.MainCourse))

    for ingredient in (
        CUISINE.Tomato,
        CUISINE.Mozzarella,
        CUISINE.Basil,
        CUISINE.OliveOil,
    ):
        graph.add((CUISINE.MargheritaPizza, CUISINE.hasIngredient, ingredient))
    graph.add(
        (
            CUISINE.MargheritaPizza,
            CUISINE.belongsToCuisine,
            CUISINE.ItalianCuisine,
        )
    )

    ontology_path = tmp_path / "cuisine.owl"
    graph.serialize(ontology_path, format="xml")
    return ontology_path


def create_repository(tmp_path: Path) -> RdfLibKnowledgeGraphRepository:
    return RdfLibKnowledgeGraphRepository(create_ontology(tmp_path), BASE_IRI)


def test_returns_entity_reference_and_rdf_types(tmp_path: Path) -> None:
    reference = create_repository(tmp_path).get_entity_reference("Tomato")
    assert reference is not None
    assert reference.iri == f"{BASE_IRI}Tomato"
    assert reference.rdf_types == ("Vegetable",)


def test_unknown_entity_returns_none(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    assert repository.get_entity_reference("Unknown") is None
    assert repository.get_entity_types("Unknown") == ()


def test_finds_dishes_by_any_requested_ingredient(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    assert repository.find_dish_ids_by_ingredient_ids(
        ("Tomato", "Mozzarella")
    ) == ("MargheritaPizza",)


def test_returns_dish_relations(tmp_path: Path) -> None:
    repository = create_repository(tmp_path)
    assert repository.get_dish_ingredient_ids("MargheritaPizza") == (
        "Basil",
        "Mozzarella",
        "OliveOil",
        "Tomato",
    )
    assert repository.get_dish_cuisine_id("MargheritaPizza") == "ItalianCuisine"


def test_missing_ontology_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        RdfLibKnowledgeGraphRepository(tmp_path / "missing.owl", BASE_IRI)


def test_multiple_cuisine_relations_are_rejected(tmp_path: Path) -> None:
    ontology_path = create_ontology(tmp_path)
    graph = Graph().parse(ontology_path, format="xml")
    graph.add(
        (
            CUISINE.MargheritaPizza,
            CUISINE.belongsToCuisine,
            CUISINE.OtherCuisine,
        )
    )
    graph.serialize(ontology_path, format="xml")
    repository = RdfLibKnowledgeGraphRepository(ontology_path, BASE_IRI)

    with pytest.raises(ValueError, match="multiple cuisine"):
        repository.get_dish_cuisine_id("MargheritaPizza")
``

---

## File: `test\test_real_project_integration.py`

``python
from __future__ import annotations

import os
from pathlib import Path

import pytest

from cuisine_assistant.bootstrap import (
    ApplicationSettings,
    build_application_container,
)
from cuisine_assistant.knowledge_base import (
    JsonKnowledgeBaseManifestLoader,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.integration
def test_real_project_links_known_ingredients() -> None:
    """Verifies the real curated bundle links known ingredients."""
    if os.environ.get("RUN_REAL_INTEGRATION") != "1":
        pytest.skip(
            "Set RUN_REAL_INTEGRATION=1 to run real file integration"
        )

    bundle = JsonKnowledgeBaseManifestLoader().load(
        PROJECT_ROOT
        / "knowledge_bases"
        / "curated"
        / "knowledge_base.json"
    )
    container = build_application_container(
        bundle=bundle,
        settings=ApplicationSettings(),
    )

    result = container.link_ingredients.execute(
        "Tomatoes, mozzarella and basil"
    )

    assert result.linked_ingredients
    assert result.unmatched_count == 0
    assert result.catalog_only_count == 0
    assert result.linked_count == len(result.linked_ingredients)
    assert container.knowledge_base.metadata.knowledge_base_id == "curated"
``

---

## File: `test\test_real_recommendation_integration.py`

``python
from __future__ import annotations

import os
from pathlib import Path

import pytest

from cuisine_assistant.bootstrap import (
    ApplicationSettings,
    build_application_container,
)
from cuisine_assistant.knowledge_base import (
    JsonKnowledgeBaseManifestLoader,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.integration
def test_real_project_recommends_chicken_paprikash() -> None:
    """Verifies the curated bundle recommends Chicken Paprikash."""
    if os.environ.get("RUN_REAL_INTEGRATION") != "1":
        pytest.skip(
            "Set RUN_REAL_INTEGRATION=1 to run real file integration"
        )

    bundle = JsonKnowledgeBaseManifestLoader().load(
        PROJECT_ROOT
        / "knowledge_bases"
        / "curated"
        / "knowledge_base.json"
    )
    container = build_application_container(
        bundle=bundle,
        settings=ApplicationSettings(),
    )

    result = container.recommend_dishes.execute(
        "I have chicken, paprika, onion and sour cream "
        "and I would like Hungarian food."
    )

    best = result.recommendation.best_recommendation

    assert best is not None
    assert best.dish.dish_id == "chicken_paprikash"
    assert best.score == pytest.approx(1.0)
    assert container.knowledge_base.metadata.knowledge_base_id == "curated"
``

---

## File: `test\test_recipe_retrieval_dataset_loader.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.evaluation.recipe_retrieval_dataset import (
    JsonRecipeRetrievalDatasetLoader,
)


def test_loads_labeled_recipe_search_examples(tmp_path: Path) -> None:
    """Verifies JSON records become immutable labeled search examples."""
    path = tmp_path / "search.json"
    path.write_text(
        '[{"example_id":"e1","query_text":"chicken paprika",'
        '"relevant_recipe_ids":["r1"]}]',
        encoding="utf-8",
    )

    examples = JsonRecipeRetrievalDatasetLoader().load(path)

    assert examples[0].query_text == "chicken paprika"
    assert examples[0].relevant_recipe_ids == ("r1",)


def test_rejects_empty_relevant_recipe_ids(tmp_path: Path) -> None:
    """Verifies every search query has at least one relevant document."""
    path = tmp_path / "search.json"
    path.write_text(
        '[{"example_id":"e1","query_text":"chicken",'
        '"relevant_recipe_ids":[]}]',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="relevant_recipe_ids"):
        JsonRecipeRetrievalDatasetLoader().load(path)
``

---

## File: `test\test_recipe_retrieval_domain.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.retrieval import (
    RecipeDocument,
    RecipeSearchEvidence,
    RecipeSearchHit,
    RecipeSearchQuery,
    RecipeSearchResult,
)


def create_document(identifier: str = "r1") -> RecipeDocument:
    """Creates one searchable recipe fixture."""
    return RecipeDocument(
        recipe_id=identifier,
        dish_id="chicken_paprikash",
        title="Traditional Chicken Paprikash",
        raw_text="Cook chicken with onion and paprika.",
        ingredient_text="chicken; onion; paprika; sour cream",
        instruction_text="Finish with sour cream.",
        cuisine_id="hungarian",
        source="manual",
    )


def create_evidence() -> RecipeSearchEvidence:
    """Creates explainable lexical retrieval evidence."""
    return RecipeSearchEvidence(
        matched_terms=("chicken", "paprika"),
        matched_ingredient_ids=("chicken", "paprika"),
        title_match_score=0.5,
        content_match_score=0.75,
        cuisine_match_score=1.0,
    )


def test_document_builds_searchable_text_from_recipe_fields() -> None:
    """Verifies all relevant textual fields are exposed to retrieval."""
    document = create_document()

    assert "Traditional Chicken Paprikash" in document.searchable_text
    assert "sour cream" in document.searchable_text
    assert "hungarian" in document.searchable_text


def test_query_supports_optional_semantic_filters() -> None:
    """Verifies cuisine and ingredient constraints can guide retrieval."""
    query = RecipeSearchQuery(
        text="Hungarian chicken with paprika",
        maximum_results=3,
        cuisine_id="hungarian",
        required_ingredient_ids=("chicken", "paprika"),
    )

    assert query.maximum_results == 3
    assert query.cuisine_id == "hungarian"


def test_result_returns_best_ranked_hit() -> None:
    """Verifies ranked search results expose the highest-scoring document."""
    query = RecipeSearchQuery("chicken paprika", maximum_results=3)
    result = RecipeSearchResult(
        query=query,
        hits=(
            RecipeSearchHit(create_document(), 0.9, 1, create_evidence()),
        ),
    )

    assert result.best_hit is not None
    assert result.best_hit.document.recipe_id == "r1"


def test_result_rejects_non_consecutive_ranks() -> None:
    """Verifies retrieval ranks are deterministic and start at one."""
    query = RecipeSearchQuery("chicken")

    with pytest.raises(ValueError, match="consecutive"):
        RecipeSearchResult(
            query=query,
            hits=(
                RecipeSearchHit(create_document(), 0.9, 2, create_evidence()),
            ),
        )


def test_result_rejects_unsorted_scores() -> None:
    """Verifies retrieval results are sorted before reaching the application."""
    query = RecipeSearchQuery("chicken", maximum_results=2)

    with pytest.raises(ValueError, match="descending"):
        RecipeSearchResult(
            query=query,
            hits=(
                RecipeSearchHit(create_document("r1"), 0.4, 1, create_evidence()),
                RecipeSearchHit(create_document("r2"), 0.8, 2, create_evidence()),
            ),
        )


def test_rejects_invalid_query_limit_and_scores() -> None:
    """Verifies invalid retrieval configuration fails at the domain boundary."""
    with pytest.raises(ValueError, match="maximum_results"):
        RecipeSearchQuery("chicken", maximum_results=0)
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        RecipeSearchEvidence((), (), 1.1, 0.0, 0.0)
``

---

## File: `test\test_recipe_retrieval_evaluation.py`

``python
from __future__ import annotations

from types import SimpleNamespace

import pytest

from cuisine_assistant.evaluation.recipe_retrieval import (
    LabeledRecipeSearchExample,
    RecipeRetrievalEvaluator,
)


class StubRecipeSearchOperation:
    """Returns deterministic recipe rankings for evaluation tests."""

    def __init__(self, rankings: dict[str, tuple[str, ...]]) -> None:
        self._rankings = rankings

    def execute(self, query_text: str):
        hits = tuple(
            SimpleNamespace(
                document=SimpleNamespace(recipe_id=recipe_id)
            )
            for recipe_id in self._rankings.get(query_text, ())
        )
        return SimpleNamespace(
            search=SimpleNamespace(hits=hits)
        )


def test_calculates_ranked_retrieval_metrics() -> None:
    """Verifies precision, recall, MRR, nDCG, and coverage calculations."""
    evaluator = RecipeRetrievalEvaluator(
        StubRecipeSearchOperation(
            {
                "one": ("r1", "x"),
                "two": ("x", "r2", "r3"),
                "three": (),
            }
        )
    )
    examples = (
        LabeledRecipeSearchExample("e1", "one", ("r1",)),
        LabeledRecipeSearchExample("e2", "two", ("r2", "r3")),
        LabeledRecipeSearchExample("e3", "three", ("r4",)),
    )

    result = evaluator.evaluate(examples)

    assert result.precision_at_1 == pytest.approx(1 / 3)
    assert result.precision_at_3 == pytest.approx(1 / 3)
    assert result.recall_at_3 == pytest.approx(2 / 3)
    assert result.mean_reciprocal_rank == pytest.approx(0.5)
    assert result.examples_with_results == 2
    assert result.coverage == pytest.approx(2 / 3)
    assert 0.0 < result.ndcg_at_5 < 1.0


def test_rejects_empty_evaluation_set() -> None:
    """Verifies retrieval evaluation requires at least one labeled query."""
    evaluator = RecipeRetrievalEvaluator(
        StubRecipeSearchOperation({})
    )

    with pytest.raises(ValueError, match="at least one"):
        evaluator.evaluate(())
``

---

## File: `test\test_recipe_retriever_factory.py`

``python
from __future__ import annotations
from types import SimpleNamespace
import pytest
from cuisine_assistant.retrieval import (
    Bm25RecipeRetriever, EmbeddingRecipeRetriever, HybridRecipeRetriever, TextEmbedder,
)
from cuisine_assistant.retrieval_factory import RecipeRetrieverFactory

class Repository:
    """Provides an empty document collection for factory tests."""
    def list_all(self): return ()
    def get_by_id(self, recipe_id): return None
class Embedder(TextEmbedder):
    """Provides deterministic empty embeddings."""
    def embed_documents(self, texts): return ()
    def embed_query(self, text): return ()
def settings(strategy):
    """Creates settings accepted by the retriever factory."""
    return SimpleNamespace(
        recipe_retrieval_strategy=strategy, bm25_k1=1.5, bm25_b=.75,
        recipe_title_weight=.2, recipe_cuisine_weight=.15,
        recipe_ingredient_weight=.25, recipe_embedding_model_name="model",
        recipe_embedding_device=None, recipe_embedding_minimum_similarity=0.0,
        recipe_rrf_constant=60, recipe_lexical_weight=1.0,
        recipe_embedding_weight=1.0, recipe_candidate_multiplier=3,
    )
def test_builds_bm25_strategy():
    assert isinstance(RecipeRetrieverFactory(Embedder()).create(Repository(), settings("bm25")), Bm25RecipeRetriever)
def test_builds_embedding_strategy():
    assert isinstance(RecipeRetrieverFactory(Embedder()).create(Repository(), settings("embedding")), EmbeddingRecipeRetriever)
def test_builds_hybrid_strategy():
    assert isinstance(RecipeRetrieverFactory(Embedder()).create(Repository(), settings("hybrid")), HybridRecipeRetriever)
def test_rejects_unknown_strategy():
    with pytest.raises(ValueError): RecipeRetrieverFactory(Embedder()).create(Repository(), settings("unknown"))
``

---

## File: `test\test_recipe_search_bootstrap.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.bootstrap import (
    ApplicationSettings,
    build_application_container,
)
from cuisine_assistant.knowledge_base import JsonKnowledgeBaseManifestLoader


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_settings_keep_five_recipe_search_results_by_default() -> None:
    """Verifies the default top-k recipe retrieval limit remains five."""
    settings = ApplicationSettings()

    assert settings.maximum_recipe_search_results == 5
    assert settings.bm25_k1 == 1.5
    assert settings.bm25_b == 0.75


def test_curated_bundle_bootstrap_exposes_recipe_search() -> None:
    """Verifies the selected bundle constructs the BM25 recipe search use case."""
    manifest = (
        PROJECT_ROOT
        / "knowledge_bases"
        / "curated"
        / "knowledge_base.json"
    )
    if not manifest.is_file():
        return

    bundle = JsonKnowledgeBaseManifestLoader().load(manifest)
    container = build_application_container(bundle, ApplicationSettings())
    result = container.search_recipes.execute(
        "Hungarian chicken with paprika"
    )

    assert container.search_recipes is not None
    assert result.search.query.maximum_results == 5
    assert result.search.query.required_ingredient_ids == (
        "chicken",
        "paprika",
    )
``

---

## File: `test\test_recipe_search_result_formatter.py`

``python
from __future__ import annotations

from cuisine_assistant.application import (
    LinkIngredientsResult,
    SearchRecipesResult,
)
from cuisine_assistant.cli.recipe_search_result_formatter import (
    RecipeSearchResultFormatter,
)
from cuisine_assistant.domain.recommendation_models import CuisinePreference
from cuisine_assistant.retrieval import (
    RecipeDocument,
    RecipeSearchEvidence,
    RecipeSearchHit,
    RecipeSearchQuery,
    RecipeSearchResult,
)


def create_result() -> SearchRecipesResult:
    """Creates one ranked recipe search result for formatter tests."""
    query = RecipeSearchQuery(
        "Hungarian chicken with paprika",
        maximum_results=5,
        cuisine_id="hungarian",
        required_ingredient_ids=("chicken", "paprika"),
    )
    document = RecipeDocument(
        recipe_id="r001",
        dish_id="chicken_paprikash",
        title="Traditional Chicken Paprikash",
        raw_text="Cook chicken with paprika.",
        ingredient_text="chicken; paprika; onion; sour cream",
        instruction_text="Finish with sour cream.",
        cuisine_id="hungarian",
        source="manual",
        source_url="https://example.org/r001",
        license_name="CC BY 4.0",
    )
    evidence = RecipeSearchEvidence(
        matched_terms=("hungarian", "chicken", "paprika"),
        matched_ingredient_ids=("chicken", "paprika"),
        title_match_score=0.67,
        content_match_score=1.0,
        cuisine_match_score=1.0,
    )
    search = RecipeSearchResult(
        query=query,
        hits=(RecipeSearchHit(document, 0.93, 1, evidence),),
    )
    return SearchRecipesResult(
        query_text=query.text,
        linking=LinkIngredientsResult(()),
        cuisine_preference=CuisinePreference(
            "hungarian",
            "HungarianCuisine",
            "Hungarian",
            1.0,
        ),
        search=search,
    )


def test_formats_best_match_ranking_and_evidence() -> None:
    """Verifies the CLI exposes ranking, provenance, and matching evidence."""
    output = RecipeSearchResultFormatter().format(create_result())

    assert "Best recipe document match:\nTraditional Chicken Paprikash" in output
    assert "Search score: 93.00%" in output
    assert "1. Traditional Chicken Paprikash: 93.00%" in output
    assert "BM25 content match: 100.00%" in output
    assert "Matched ingredients: chicken, paprika" in output
    assert "Source: manual" in output
    assert "License: CC BY 4.0" in output
    assert "Detected cuisine preference:\nHungarian" in output


def test_formats_missing_result_with_active_filters() -> None:
    """Verifies an empty search explains the applied semantic constraints."""
    query = RecipeSearchQuery(
        "Thai coconut soup",
        cuisine_id="thai",
        required_ingredient_ids=("coconut_milk",),
    )
    result = SearchRecipesResult(
        query_text=query.text,
        linking=LinkIngredientsResult(()),
        cuisine_preference=None,
        search=RecipeSearchResult(query),
    )

    output = RecipeSearchResultFormatter().format(result)

    assert "No matching recipe document is available." in output
    assert "Required ingredients: coconut milk" in output
    assert "Cuisine filter: thai" in output
``

---

## File: `test\test_recommend_dishes.py`

``python
from __future__ import annotations

from cuisine_assistant.application import (
    ClassifyRecipeResult,
    LinkIngredientsResult,
    RecommendDishesUseCase,
)
from cuisine_assistant.domain.models import ClassificationResult
from cuisine_assistant.domain.recommendation_models import (
    CuisinePreference,
    RecommendationResult,
)
from cuisine_assistant.domain.recommendation_ports import (
    CuisinePreferenceExtractor,
    DishRecommender,
)


class StubClassifyRecipeUseCase:
    """Returns a deterministic classification result for recommendation tests."""

    def __init__(self, result: ClassifyRecipeResult) -> None:
        self._result = result
        self.received_text: str | None = None

    def execute(self, recipe_text: str) -> ClassifyRecipeResult:
        self.received_text = recipe_text
        return self._result


class StubCuisinePreferenceExtractor(CuisinePreferenceExtractor):
    """Returns an optional deterministic cuisine preference for tests."""

    def __init__(self, preference: CuisinePreference | None) -> None:
        self._preference = preference
        self.received_text: str | None = None

    def extract(self, text: str) -> CuisinePreference | None:
        self.received_text = text
        return self._preference


class CapturingDishRecommender(DishRecommender):
    """Captures the recommendation request and returns an empty result."""

    def __init__(self) -> None:
        self.received_request = None

    def recommend(self, request):
        self.received_request = request
        return RecommendationResult(request=request)


def create_classification_result() -> ClassifyRecipeResult:
    """Creates an empty but valid classification result for tests."""
    return ClassifyRecipeResult(
        linking=LinkIngredientsResult(linked_ingredients=()),
        classification=ClassificationResult(),
    )


def test_propagates_text_to_classification_and_preference_extraction() -> None:
    classification_use_case = StubClassifyRecipeUseCase(
        create_classification_result()
    )
    preference_extractor = StubCuisinePreferenceExtractor(None)
    recommender = CapturingDishRecommender()
    use_case = RecommendDishesUseCase(
        classification_use_case,
        preference_extractor,
        recommender,
    )

    result = use_case.execute(
        "I have chicken and paprika and I would like Hungarian food."
    )

    assert classification_use_case.received_text is not None
    assert preference_extractor.received_text == (
        "I have chicken and paprika and I would like Hungarian food."
    )
    assert recommender.received_request is result.recommendation.request
    assert result.has_recommendations is False


def test_adds_explicit_cuisine_preference_to_request() -> None:
    preference = CuisinePreference(
        cuisine_id="hungarian",
        ontology_id="HungarianCuisine",
        source_text="Hungarian food",
        match_score=1.0,
    )
    recommender = CapturingDishRecommender()
    use_case = RecommendDishesUseCase(
        StubClassifyRecipeUseCase(create_classification_result()),
        StubCuisinePreferenceExtractor(preference),
        recommender,
    )

    result = use_case.execute("I would like Hungarian food.")

    assert result.cuisine_preference is preference
    assert recommender.received_request.preferred_cuisine is preference


def test_supports_input_without_explicit_cuisine_preference() -> None:
    recommender = CapturingDishRecommender()
    use_case = RecommendDishesUseCase(
        StubClassifyRecipeUseCase(create_classification_result()),
        StubCuisinePreferenceExtractor(None),
        recommender,
    )

    result = use_case.execute("I have chicken and paprika.")

    assert result.cuisine_preference is None
    assert recommender.received_request.preferred_cuisine is None
``

---

## File: `test\test_recommendation_dataset_loader.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.evaluation import JsonRecommendationDatasetLoader


def test_loads_recommendation_examples(tmp_path: Path) -> None:
    """Verifies JSON records are converted into labeled recommendation examples."""
    path = tmp_path / "recommendations.json"
    path.write_text(
        '[{"example_id":"e1","text":"Chicken and paprika",'
        '"relevant_dish_ids":["chicken_paprikash"]}]',
        encoding="utf-8",
    )

    examples = JsonRecommendationDatasetLoader().load(path)

    assert len(examples) == 1
    assert examples[0].relevant_dish_ids == ("chicken_paprikash",)


def test_rejects_empty_relevant_dish_ids(tmp_path: Path) -> None:
    """Verifies every evaluation example has a relevant target dish."""
    path = tmp_path / "recommendations.json"
    path.write_text(
        '[{"example_id":"e1","text":"Chicken","relevant_dish_ids":[]}]',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="relevant_dish_ids"):
        JsonRecommendationDatasetLoader().load(path)
``

---

## File: `test\test_recommendation_domain_models.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.domain.recommendation_models import (
    CuisinePreference,
    Dish,
    DishRecommendation,
    RecommendationEvidence,
    RecommendationRequest,
    RecommendationResult,
)


def create_dish() -> Dish:
    """Creates a dish fixture for recommendation domain tests."""
    return Dish(
        dish_id="chicken_paprikash",
        name="Chicken Paprikash",
        ontology_id="ChickenPaprikash",
        dish_category="MainCourse",
        cuisine_id="hungarian",
    )


def create_evidence() -> RecommendationEvidence:
    """Creates recommendation evidence for domain tests."""
    return RecommendationEvidence(
        matched_ingredient_ids=("chicken", "paprika"),
        missing_ingredient_ids=("sour_cream",),
        ingredient_match_score=0.67,
        cuisine_match_score=1.0,
        used_explicit_cuisine_preference=True,
    )


def test_cuisine_preference_is_optional_and_can_be_strict() -> None:
    preference = CuisinePreference(
        cuisine_id="hungarian",
        ontology_id="HungarianCuisine",
        source_text="Hungarian food",
        match_score=1.0,
        strict=True,
    )
    assert preference.strict is True


def test_evidence_rejects_invalid_score() -> None:
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        RecommendationEvidence((), (), 1.2, 0.0)


def test_result_returns_best_recommendation() -> None:
    result = RecommendationResult(
        request=RecommendationRequest(linked_ingredients=()),
        recommendations=(
            DishRecommendation(create_dish(), 0.91, 1, create_evidence()),
        ),
    )
    assert result.best_recommendation is not None
    assert result.best_recommendation.dish.dish_id == "chicken_paprikash"


def test_result_rejects_non_consecutive_ranks() -> None:
    with pytest.raises(ValueError, match="consecutive"):
        RecommendationResult(
            request=RecommendationRequest(linked_ingredients=()),
            recommendations=(
                DishRecommendation(create_dish(), 0.91, 2, create_evidence()),
            ),
        )
``

---

## File: `test\test_recommendation_ports.py`

``python
from __future__ import annotations

from collections.abc import Iterable

from cuisine_assistant.domain.models import Cuisine
from cuisine_assistant.domain.recommendation_models import (
    CuisinePreference,
    Dish,
    RecommendationRequest,
    RecommendationResult,
)
from cuisine_assistant.domain.recommendation_ports import (
    CuisinePreferenceCatalog,
    CuisinePreferenceExtractor,
    DishCatalog,
    DishRecommender,
)


class InMemoryDishCatalog(DishCatalog):
    """Provides deterministic dish records for recommendation-port tests."""

    def __init__(self) -> None:
        self._dishes = (
            Dish(
                dish_id="chicken_paprikash",
                name="Chicken Paprikash",
                ontology_id="ChickenPaprikash",
                dish_category="MainCourse",
                cuisine_id="hungarian",
            ),
        )

    def get_by_id(self, dish_id: str) -> Dish | None:
        return next((dish for dish in self._dishes if dish.dish_id == dish_id), None)

    def get_by_ontology_id(self, ontology_id: str) -> Dish | None:
        return next((dish for dish in self._dishes if dish.ontology_id == ontology_id), None)

    def list_all(self) -> tuple[Dish, ...]:
        return self._dishes


class EmptyDishRecommender(DishRecommender):
    """Returns an empty recommendation result for port-contract tests."""

    def recommend(self, request: RecommendationRequest) -> RecommendationResult:
        return RecommendationResult(request=request)


class InMemoryCuisinePreferenceCatalog(CuisinePreferenceCatalog):
    """Maps normalized cuisine phrases to canonical cuisine records."""

    def __init__(self) -> None:
        self._cuisine = Cuisine(
            cuisine_id="hungarian",
            name="Hungarian cuisine",
            ontology_id="HungarianCuisine",
            cuisine_group="EuropeanCuisine",
        )
        self._aliases = {
            "hungarian": self._cuisine,
            "hungarian food": self._cuisine,
            "hungarian cuisine": self._cuisine,
        }

    def find_by_alias(self, normalized_alias: str) -> Cuisine | None:
        return self._aliases.get(normalized_alias)

    def aliases(self) -> Iterable[str]:
        return self._aliases.keys()


class StubCuisinePreferenceExtractor(CuisinePreferenceExtractor):
    """Returns a fixed preference for extractor-port tests."""

    def extract(self, text: str) -> CuisinePreference | None:
        if "hungarian" not in text.lower():
            return None
        return CuisinePreference(
            cuisine_id="hungarian",
            ontology_id="HungarianCuisine",
            source_text="Hungarian food",
            match_score=1.0,
        )


def test_dish_catalog_supports_both_identifiers() -> None:
    catalog: DishCatalog = InMemoryDishCatalog()

    assert catalog.get_by_id("chicken_paprikash") is not None
    assert catalog.get_by_ontology_id("ChickenPaprikash") is not None
    assert len(catalog.list_all()) == 1


def test_recommender_returns_result_for_request() -> None:
    request = RecommendationRequest(linked_ingredients=())
    recommender: DishRecommender = EmptyDishRecommender()

    result = recommender.recommend(request)

    assert result.request is request
    assert result.recommendations == ()


def test_preference_catalog_exposes_aliases() -> None:
    catalog: CuisinePreferenceCatalog = InMemoryCuisinePreferenceCatalog()

    assert catalog.find_by_alias("hungarian food") is not None
    assert "hungarian cuisine" in tuple(catalog.aliases())


def test_preference_extractor_returns_optional_preference() -> None:
    extractor: CuisinePreferenceExtractor = StubCuisinePreferenceExtractor()

    preference = extractor.extract("I would like Hungarian food")

    assert preference is not None
    assert preference.cuisine_id == "hungarian"
    assert extractor.extract("I have chicken and paprika") is None
``

---

## File: `test\test_recommendation_result_formatter.py`

``python
from __future__ import annotations

from cuisine_assistant.application import (
    ClassifyRecipeResult,
    LinkIngredientsResult,
    RecommendDishesResult,
)
from cuisine_assistant.cli.recommendation_result_formatter import (
    RecommendationResultFormatter,
)
from cuisine_assistant.domain.models import ClassificationResult
from cuisine_assistant.domain.recommendation_models import (
    CuisinePreference,
    Dish,
    DishRecommendation,
    RecommendationEvidence,
    RecommendationRequest,
    RecommendationResult,
)


def create_result() -> RecommendDishesResult:
    """Creates three ranked recommendations for formatter tests."""
    request = RecommendationRequest(
        linked_ingredients=(),
        preferred_cuisine=CuisinePreference(
            cuisine_id="hungarian",
            ontology_id="HungarianCuisine",
            source_text="Hungarian food",
            match_score=1.0,
        ),
    )
    evidence = RecommendationEvidence(
        matched_ingredient_ids=("chicken", "paprika", "onion"),
        missing_ingredient_ids=("sour_cream",),
        ingredient_match_score=0.75,
        cuisine_match_score=1.0,
        used_explicit_cuisine_preference=True,
    )
    dishes = (
        Dish("chicken_paprikash", "Chicken Paprikash", "ChickenPaprikash", "MainCourse", "hungarian"),
        Dish("goulash", "Goulash", "Goulash", "Soup", "hungarian"),
        Dish("thai_chicken_curry", "Thai Chicken Curry", "ThaiChickenCurry", "MainCourse", "thai"),
    )
    recommendations = tuple(
        DishRecommendation(dish, score, rank, evidence)
        for rank, (dish, score) in enumerate(
            zip(dishes, (0.8375, 0.70, 0.49)),
            start=1,
        )
    )
    classification = ClassifyRecipeResult(
        linking=LinkIngredientsResult(()),
        classification=ClassificationResult(),
    )
    return RecommendDishesResult(
        classification=classification,
        cuisine_preference=request.preferred_cuisine,
        recommendation=RecommendationResult(request, recommendations),
    )


def test_formats_best_and_top_three_recommendations() -> None:
    """Verifies the best dish is highlighted before the top-three ranking."""
    output = RecommendationResultFormatter().format(create_result())

    assert "Best recommendation:\nChicken Paprikash" in output
    assert "Recommendation score: 83.75%" in output
    assert "Top 3 dish recommendations:" in output
    assert "1. Chicken Paprikash: 83.75%" in output
    assert "2. Goulash: 70.00%" in output
    assert "3. Thai Chicken Curry: 49.00%" in output
    assert "Ingredient match: 75.00%" in output
    assert "Cuisine match: 100.00%" in output
    assert "Matched ingredients: chicken, paprika, onion" in output
    assert "Detected cuisine preference:" in output


def test_formats_missing_recommendation() -> None:
    """Verifies useful output when no knowledge-graph dish is available."""
    classification = ClassifyRecipeResult(
        linking=LinkIngredientsResult(()),
        classification=ClassificationResult(),
    )
    request = RecommendationRequest(linked_ingredients=())
    result = RecommendDishesResult(
        classification=classification,
        cuisine_preference=None,
        recommendation=RecommendationResult(request),
    )

    assert "No dish recommendation is available." in (
        RecommendationResultFormatter().format(result)
    )
``

---

## File: `test\test_resolve_knowledge_base.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.application.resolve_knowledge_base import (
    ResolveKnowledgeBaseUseCase,
)
from cuisine_assistant.application.select_knowledge_base import (
    KnowledgeBaseSummary,
    SelectKnowledgeBaseResult,
)
from cuisine_assistant.knowledge_base.models import (
    KnowledgeBaseBundle,
    KnowledgeBaseMetadata,
    KnowledgeBasePaths,
)


class StubSelectionUseCase:
    """Provides selectable bundles for non-interactive resolution tests."""

    def __init__(self, bundles: tuple[KnowledgeBaseBundle, ...]) -> None:
        self._bundles = bundles

    def list_available(self):
        return tuple(
            KnowledgeBaseSummary(
                knowledge_base_id=item.metadata.knowledge_base_id,
                name=item.metadata.name,
                version=item.metadata.version,
                source=item.metadata.source,
                language=item.metadata.language,
                dish_count=item.metadata.dish_count,
                ingredient_count=item.metadata.ingredient_count,
                cuisine_count=item.metadata.cuisine_count,
                triple_count=item.metadata.triple_count,
            )
            for item in self._bundles
        )

    def execute(self, knowledge_base_id: str):
        bundle = next(
            item
            for item in self._bundles
            if item.metadata.knowledge_base_id == knowledge_base_id
        )
        return SelectKnowledgeBaseResult(bundle)


def create_bundle(root: Path, identifier: str) -> KnowledgeBaseBundle:
    """Creates a bundle fixture for resolver tests."""
    return KnowledgeBaseBundle(
        KnowledgeBaseMetadata(
            knowledge_base_id=identifier,
            name=identifier.title(),
            version="1.0",
            source="test",
            language="en",
            ontology_base_iri=f"http://example.org/{identifier}#",
        ),
        KnowledgeBasePaths.from_root(root / identifier),
    )


def test_resolves_explicit_bundle_identifier(tmp_path: Path) -> None:
    curated = create_bundle(tmp_path, "curated")
    world = create_bundle(tmp_path, "world")
    resolver = ResolveKnowledgeBaseUseCase(
        StubSelectionUseCase((curated, world))
    )

    result = resolver.execute("world")

    assert result.bundle is world


def test_uses_only_available_bundle_as_default(tmp_path: Path) -> None:
    curated = create_bundle(tmp_path, "curated")
    resolver = ResolveKnowledgeBaseUseCase(
        StubSelectionUseCase((curated,))
    )

    assert resolver.execute(None).bundle is curated


def test_requires_explicit_id_when_multiple_bundles_exist(tmp_path: Path) -> None:
    resolver = ResolveKnowledgeBaseUseCase(
        StubSelectionUseCase(
            (
                create_bundle(tmp_path, "curated"),
                create_bundle(tmp_path, "world"),
            )
        )
    )

    with pytest.raises(ValueError, match="Specify one of"):
        resolver.execute(None)
``

---

## File: `test\test_search_recipes.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.application import LinkIngredientsResult
from cuisine_assistant.application.search_recipes import SearchRecipesUseCase
from cuisine_assistant.domain.models import (
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    LinkedIngredient,
    MatchMethod,
)
from cuisine_assistant.domain.recommendation_models import CuisinePreference
from cuisine_assistant.domain.recommendation_ports import CuisinePreferenceExtractor
from cuisine_assistant.retrieval import (
    RecipeRetriever,
    RecipeSearchResult,
)


class StubLinkIngredientsUseCase:
    """Returns deterministic linked ingredients for recipe search tests."""

    def __init__(self, result: LinkIngredientsResult) -> None:
        self._result = result
        self.received_text: str | None = None

    def execute(self, text: str) -> LinkIngredientsResult:
        self.received_text = text
        return self._result


class StubCuisinePreferenceExtractor(CuisinePreferenceExtractor):
    """Returns a configured cuisine preference for recipe search tests."""

    def __init__(self, preference: CuisinePreference | None) -> None:
        self._preference = preference
        self.received_text: str | None = None

    def extract(self, text: str) -> CuisinePreference | None:
        self.received_text = text
        return self._preference


class CapturingRecipeRetriever(RecipeRetriever):
    """Captures the generated search query and returns an empty result."""

    def __init__(self) -> None:
        self.received_query = None

    def search(self, query):
        self.received_query = query
        return RecipeSearchResult(query=query)


def linked_ingredient(
    ingredient_id: str,
    ontology_id: str,
    category: IngredientCategory,
) -> LinkedIngredient:
    """Creates one linked ingredient fixture."""
    surface = ingredient_id.replace("_", " ")

    extracted = ExtractedIngredient(
        surface_form=surface,
        normalized_text=surface,
        start_char=0,
        end_char=len(surface),
        matched_ingredient_id=ingredient_id,
        match_method=MatchMethod.EXACT,
        match_score=1.0,
        candidate_ids=(ingredient_id,),
    )

    ingredient = Ingredient(
        ingredient_id=ingredient_id,
        canonical_name=surface,
        category=category,
        ontology_id=ontology_id,
    )

    return LinkedIngredient(
        extracted,
        ingredient,
        None,
    )


def linking_result() -> LinkIngredientsResult:
    """Creates linked chicken and paprika query ingredients."""
    return LinkIngredientsResult(
        linked_ingredients=(
            linked_ingredient(
                "chicken",
                "Chicken",
                IngredientCategory.MEAT,
            ),
            linked_ingredient(
                "paprika",
                "Paprika",
                IngredientCategory.SPICE,
            ),
        )
    )


def test_builds_search_query_from_linked_ingredients_and_cuisine() -> None:
    """Verifies semantic query interpretation reaches the recipe retriever."""
    preference = CuisinePreference(
        cuisine_id="hungarian",
        ontology_id="HungarianCuisine",
        source_text="Hungarian food",
        match_score=1.0,
    )
    linker = StubLinkIngredientsUseCase(linking_result())
    extractor = StubCuisinePreferenceExtractor(preference)
    retriever = CapturingRecipeRetriever()
    use_case = SearchRecipesUseCase(
        linker,
        extractor,
        retriever,
        maximum_results=3,
    )

    result = use_case.execute(
        "  Find Hungarian food with chicken and paprika.  "
    )

    assert result.query_text == (
        "Find Hungarian food with chicken and paprika."
    )
    assert linker.received_text == result.query_text
    assert extractor.received_text == result.query_text
    assert retriever.received_query.text == result.query_text
    assert retriever.received_query.maximum_results == 3
    assert retriever.received_query.cuisine_id == "hungarian"
    assert retriever.received_query.required_ingredient_ids == (
        "chicken",
        "paprika",
    )
    assert result.cuisine_preference is preference
    assert result.has_results is False


def test_supports_query_without_explicit_cuisine_preference() -> None:
    """Verifies lexical retrieval still works when no cuisine is mentioned."""
    retriever = CapturingRecipeRetriever()
    use_case = SearchRecipesUseCase(
        StubLinkIngredientsUseCase(linking_result()),
        StubCuisinePreferenceExtractor(None),
        retriever,
    )

    result = use_case.execute("chicken and paprika recipe")

    assert result.cuisine_preference is None
    assert retriever.received_query.cuisine_id is None
    assert retriever.received_query.required_ingredient_ids == (
        "chicken",
        "paprika",
    )


def test_deduplicates_linked_ingredient_identifiers() -> None:
    """Verifies repeated mentions become one semantic ingredient constraint."""
    chicken = linked_ingredient(
        "chicken",
        "Chicken",
        IngredientCategory.MEAT,
    )
    retriever = CapturingRecipeRetriever()
    use_case = SearchRecipesUseCase(
        StubLinkIngredientsUseCase(
            LinkIngredientsResult((chicken, chicken))
        ),
        StubCuisinePreferenceExtractor(None),
        retriever,
    )

    use_case.execute("chicken chicken recipe")

    assert retriever.received_query.required_ingredient_ids == ("chicken",)


def test_rejects_blank_query_before_running_dependencies() -> None:
    """Verifies empty recipe search requests fail at the application boundary."""
    linker = StubLinkIngredientsUseCase(linking_result())
    extractor = StubCuisinePreferenceExtractor(None)
    retriever = CapturingRecipeRetriever()
    use_case = SearchRecipesUseCase(linker, extractor, retriever)

    with pytest.raises(ValueError, match="query_text"):
        use_case.execute("   ")

    assert linker.received_text is None
    assert extractor.received_text is None
    assert retriever.received_query is None


def test_rejects_invalid_result_limit() -> None:
    """Verifies the configured top-k retrieval limit is positive."""
    with pytest.raises(ValueError, match="maximum_results"):
        SearchRecipesUseCase(
            StubLinkIngredientsUseCase(linking_result()),
            StubCuisinePreferenceExtractor(None),
            CapturingRecipeRetriever(),
            maximum_results=0,
        )
``

---

## File: `test\test_select_knowledge_base.py`

``python
from __future__ import annotations

from pathlib import Path

import pytest

from cuisine_assistant.application.select_knowledge_base import (
    SelectKnowledgeBaseUseCase,
)
from cuisine_assistant.knowledge_base.models import (
    KnowledgeBaseBundle,
    KnowledgeBaseMetadata,
    KnowledgeBasePaths,
    KnowledgeBaseValidationResult,
)
from cuisine_assistant.knowledge_base.ports import (
    KnowledgeBaseRegistry,
    KnowledgeBaseValidator,
)


class InMemoryKnowledgeBaseRegistry(KnowledgeBaseRegistry):
    """Provides deterministic knowledge base bundles for use-case tests."""

    def __init__(self, bundles: tuple[KnowledgeBaseBundle, ...]) -> None:
        self._bundles = bundles

    def list_available(self) -> tuple[KnowledgeBaseBundle, ...]:
        return self._bundles

    def get_by_id(self, knowledge_base_id: str) -> KnowledgeBaseBundle | None:
        return next(
            (
                bundle
                for bundle in self._bundles
                if bundle.metadata.knowledge_base_id == knowledge_base_id
            ),
            None,
        )


class ConfigurableKnowledgeBaseValidator(KnowledgeBaseValidator):
    """Returns a configured validation result for selection tests."""

    def __init__(self, result: KnowledgeBaseValidationResult) -> None:
        self._result = result

    def validate(
        self,
        bundle: KnowledgeBaseBundle,
    ) -> KnowledgeBaseValidationResult:
        return self._result


def create_bundle(
    root: Path,
    knowledge_base_id: str,
    name: str,
) -> KnowledgeBaseBundle:
    """Creates a knowledge base fixture with display metadata."""
    return KnowledgeBaseBundle(
        metadata=KnowledgeBaseMetadata(
            knowledge_base_id=knowledge_base_id,
            name=name,
            version="1.0",
            source="manual",
            language="en",
            ontology_base_iri=f"http://example.org/{knowledge_base_id}#",
            dish_count=10,
            ingredient_count=20,
            cuisine_count=5,
            triple_count=100,
        ),
        paths=KnowledgeBasePaths.from_root(root / knowledge_base_id),
    )


def valid_validator() -> ConfigurableKnowledgeBaseValidator:
    """Creates a validator that accepts the selected bundle."""
    return ConfigurableKnowledgeBaseValidator(
        KnowledgeBaseValidationResult(is_valid=True)
    )


def test_lists_display_ready_bundle_summaries(tmp_path: Path) -> None:
    bundles = (
        create_bundle(tmp_path, "curated", "Curated Demo"),
        create_bundle(tmp_path, "world", "World Cuisines"),
    )
    use_case = SelectKnowledgeBaseUseCase(
        InMemoryKnowledgeBaseRegistry(bundles),
        valid_validator(),
    )

    summaries = use_case.list_available()

    assert tuple(item.knowledge_base_id for item in summaries) == (
        "curated",
        "world",
    )
    assert summaries[0].dish_count == 10
    assert summaries[1].triple_count == 100


def test_selects_and_revalidates_complete_bundle(tmp_path: Path) -> None:
    bundle = create_bundle(tmp_path, "curated", "Curated Demo")
    use_case = SelectKnowledgeBaseUseCase(
        InMemoryKnowledgeBaseRegistry((bundle,)),
        valid_validator(),
    )

    result = use_case.execute("  curated  ")

    assert result.bundle is bundle
    assert result.knowledge_base_id == "curated"


def test_rejects_empty_identifier(tmp_path: Path) -> None:
    use_case = SelectKnowledgeBaseUseCase(
        InMemoryKnowledgeBaseRegistry(()),
        valid_validator(),
    )

    with pytest.raises(ValueError, match="must not be empty"):
        use_case.execute("   ")


def test_unknown_identifier_lists_available_choices(tmp_path: Path) -> None:
    bundle = create_bundle(tmp_path, "curated", "Curated Demo")
    use_case = SelectKnowledgeBaseUseCase(
        InMemoryKnowledgeBaseRegistry((bundle,)),
        valid_validator(),
    )

    with pytest.raises(LookupError, match="Available knowledge bases: curated"):
        use_case.execute("missing")


def test_rejects_bundle_that_became_incomplete(tmp_path: Path) -> None:
    bundle = create_bundle(tmp_path, "curated", "Curated Demo")
    missing_path = bundle.paths.recipes
    validator = ConfigurableKnowledgeBaseValidator(
        KnowledgeBaseValidationResult(
            is_valid=False,
            missing_files=(missing_path,),
        )
    )
    use_case = SelectKnowledgeBaseUseCase(
        InMemoryKnowledgeBaseRegistry((bundle,)),
        validator,
    )

    with pytest.raises(ValueError, match="recipes.csv"):
        use_case.execute("curated")
``

---

## File: `test\test_template_grounded_answer_generator.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.rag import (
    RagContext,
    RagDocumentEvidence,
    RagGraphFact,
    RagSourceReference,
    TemplateGroundedAnswerGenerator,
)


def complete_context() -> RagContext:
    """Creates one grounded context with document, graph, and source evidence."""
    return RagContext(
        question="What Hungarian dish uses chicken and paprika?",
        documents=(
            RagDocumentEvidence(
                recipe_id="r001",
                title="Traditional Chicken Paprikash",
                excerpt="Chicken is cooked with paprika and sour cream.",
                ingredients=("chicken", "paprika", "sour cream"),
                cuisine_id="hungarian",
                retrieval_score=0.94,
            ),
        ),
        graph_facts=(
            RagGraphFact(
                "ChickenPaprikash",
                "belongsToCuisine",
                "Hungarian cuisine",
                "urn:test#ChickenPaprikash",
            ),
            RagGraphFact(
                "ChickenPaprikash",
                "hasIngredient",
                "paprika",
                "urn:test#ChickenPaprikash",
            ),
        ),
        sources=(
            RagSourceReference(
                recipe_id="r001",
                dish_id="chicken_paprikash",
                title="Traditional Chicken Paprikash",
                source="manual",
                source_url=None,
                license_name=None,
                retrieval_score=0.94,
            ),
        ),
        linked_ingredient_ids=("chicken", "paprika"),
        cuisine_id="hungarian",
    )


def test_generates_answer_only_from_context_evidence() -> None:
    """Verifies document and graph claims carry deterministic citations."""
    answer = TemplateGroundedAnswerGenerator().generate(complete_context())

    assert "Traditional Chicken Paprikash" in answer.text
    assert "chicken, paprika, sour cream" in answer.text
    assert "[D1]" in answer.text
    assert "[G1]" in answer.text
    assert "[G2]" in answer.text
    assert tuple(citation.reference_id for citation in answer.citations) == (
        "D1",
        "G1",
        "G2",
    )
    assert answer.source_recipe_ids == ("r001",)
    assert answer.insufficient_evidence is False


def test_returns_explicit_insufficient_evidence_answer() -> None:
    """Verifies empty retrieval context never produces an invented answer."""
    context = RagContext(question="Unknown cuisine question")

    answer = TemplateGroundedAnswerGenerator().generate(context)

    assert answer.insufficient_evidence is True
    assert answer.citations == ()
    assert answer.source_recipe_ids == ()
    assert "could not find enough grounded evidence" in answer.text


def test_limits_number_of_graph_claims() -> None:
    """Verifies generated answers remain bounded for large RDF contexts."""
    answer = TemplateGroundedAnswerGenerator(
        maximum_graph_facts=1
    ).generate(complete_context())

    assert "[G1]" in answer.text
    assert "[G2]" not in answer.text
    assert tuple(citation.reference_id for citation in answer.citations) == (
        "D1",
        "G1",
    )


def test_rejects_invalid_graph_fact_limit() -> None:
    """Verifies answer generation limits remain positive."""
    with pytest.raises(ValueError, match="maximum_graph_facts"):
        TemplateGroundedAnswerGenerator(maximum_graph_facts=0)
``

---

## File: `test\test_textual_import_models.py`

``python
from __future__ import annotations

import pytest

from cuisine_assistant.importing import (
    ImportedCuisine,
    ImportedDishRecord,
    ImportedIngredientMention,
    ImportedPlace,
    ImportSourceType,
    TextualImportBatch,
    TextualImportOptions,
    TextualImportResult,
    TextualImportSource,
)


def create_record() -> ImportedDishRecord:
    """Creates one image-free imported dish fixture."""
    return ImportedDishRecord(
        external_id="rawon",
        name="Rawon",
        description="A beef soup with garlic and ginger.",
        aliases=("Nasi Rawon",),
        categories=("Soup",),
        cuisines=(
            ImportedCuisine(
                cuisine_id="indonesian",
                name="Indonesian cuisine",
                ontology_id="IndonesianCuisine",
                aliases=("Indonesian food",),
                origin_place_id="indonesia",
            ),
        ),
        places=(
            ImportedPlace(
                place_id="indonesia",
                name="Indonesia",
                place_type="Country",
                parent_place_id="south_eastern_asia",
            ),
        ),
        ingredients=(
            ImportedIngredientMention("beef", "beef", 1.0),
            ImportedIngredientMention("garlic", "garlic", 0.95),
            ImportedIngredientMention("ginger", "ginger", 0.95),
        ),
        source_url="https://example.org/rawon",
        source_license="CC BY-SA 4.0",
    )


def test_creates_bounded_textual_import_batch() -> None:
    source = TextualImportSource(
        ImportSourceType.HUGGING_FACE,
        "worldcuisines/food-kb",
        "food-kb",
        revision="main",
        license_name="CC BY-SA 4.0",
    )
    options = TextualImportOptions(maximum_records=500)
    batch = TextualImportBatch(source, options, (create_record(),))
    result = TextualImportResult(
        batch=batch,
        imported_record_count=1,
        cuisine_count=1,
        place_count=1,
        ingredient_mention_count=3,
    )

    assert result.imported_record_count == 1
    assert batch.options.download_images is False
    assert batch.options.process_images is False
    assert batch.options.create_image_embeddings is False


def test_rejects_all_image_operations() -> None:
    with pytest.raises(ValueError, match="Image download"):
        TextualImportOptions(download_images=True)
    with pytest.raises(ValueError, match="Image processing"):
        TextualImportOptions(process_images=True)
    with pytest.raises(ValueError, match="Image embeddings"):
        TextualImportOptions(create_image_embeddings=True)


def test_rejects_image_references_in_imported_record() -> None:
    with pytest.raises(ValueError, match="Image references"):
        ImportedDishRecord(
            external_id="dish",
            name="Dish",
            description="Textual description",
            aliases=(),
            categories=(),
            cuisines=(),
            places=(),
            ingredients=(),
            source_url="https://example.org/dish.jpg",
        )


def test_rejects_more_records_than_configured_limit() -> None:
    source = TextualImportSource(
        ImportSourceType.LOCAL_JSON,
        "local.json",
        "local",
    )
    options = TextualImportOptions(maximum_records=1)

    with pytest.raises(ValueError, match="exceed maximum_records"):
        TextualImportBatch(
            source,
            options,
            (create_record(), create_record()),
        )


def test_result_count_must_match_batch_size() -> None:
    source = TextualImportSource(
        ImportSourceType.LOCAL_CSV,
        "local.csv",
        "local",
    )
    batch = TextualImportBatch(
        source,
        TextualImportOptions(maximum_records=10),
        (create_record(),),
    )

    with pytest.raises(ValueError, match="must match"):
        TextualImportResult(
            batch=batch,
            imported_record_count=2,
            cuisine_count=1,
            place_count=1,
            ingredient_mention_count=3,
        )
``

---

## File: `test\test_typicality_cuisine_classifier.py`

``python
from __future__ import annotations

from collections.abc import Iterable

import pytest

from cuisine_assistant.classification import TypicalityCuisineClassifier
from cuisine_assistant.domain.models import (
    Cuisine,
    ExtractedIngredient,
    Ingredient,
    IngredientCategory,
    LinkedIngredient,
    MatchMethod,
)
from cuisine_assistant.domain.ports import (
    CuisineCatalog,
    CuisineTypicalityRepository,
)


class InMemoryCuisineCatalog(CuisineCatalog):
    """Provides deterministic cuisine fixtures for classifier tests."""

    def __init__(self) -> None:
        self._cuisines = (
            Cuisine(
                cuisine_id="hungarian",
                name="Hungarian cuisine",
                ontology_id="HungarianCuisine",
                cuisine_group="EuropeanCuisine",
            ),
            Cuisine(
                cuisine_id="italian",
                name="Italian cuisine",
                ontology_id="ItalianCuisine",
                cuisine_group="EuropeanCuisine",
            ),
            Cuisine(
                cuisine_id="thai",
                name="Thai cuisine",
                ontology_id="ThaiCuisine",
                cuisine_group="AsianCuisine",
            ),
        )

    def get_by_id(self, cuisine_id: str) -> Cuisine | None:
        return next((item for item in self._cuisines if item.cuisine_id == cuisine_id), None)

    def get_by_ontology_id(self, ontology_id: str) -> Cuisine | None:
        return next((item for item in self._cuisines if item.ontology_id == ontology_id), None)

    def list_all(self) -> tuple[Cuisine, ...]:
        return self._cuisines


class InMemoryTypicalityRepository(CuisineTypicalityRepository):
    """Provides fixed cuisine-ingredient weights for classifier tests."""

    def __init__(self) -> None:
        self._weights = {
            ("hungarian", "paprika"): 0.95,
            ("hungarian", "sour_cream"): 0.80,
            ("hungarian", "chicken"): 0.30,
            ("italian", "tomato"): 0.85,
            ("italian", "basil"): 0.80,
            ("thai", "chicken"): 0.35,
        }

    def get_weight(self, cuisine_id: str, ingredient_id: str) -> float:
        return self._weights.get((cuisine_id, ingredient_id), 0.0)

    def get_typical_ingredient_ids(self, cuisine_id: str) -> tuple[str, ...]:
        return tuple(sorted(ingredient_id for (cid, ingredient_id), weight in self._weights.items() if cid == cuisine_id and weight > 0.0))


def linked(ingredient_id: str, ontology_id: str, category: IngredientCategory) -> LinkedIngredient:
    """Creates a catalog-linked ingredient fixture for classifier tests."""
    extracted = ExtractedIngredient(
        surface_form=ingredient_id.replace("_", " "),
        normalized_text=ingredient_id.replace("_", " "),
        start_char=0,
        end_char=len(ingredient_id.replace("_", " ")),
        matched_ingredient_id=ingredient_id,
        match_method=MatchMethod.EXACT,
        match_score=1.0,
        candidate_ids=(ingredient_id,),
    )
    ingredient = Ingredient(
        ingredient_id=ingredient_id,
        canonical_name=ingredient_id.replace("_", " "),
        category=category,
        ontology_id=ontology_id,
    )
    return LinkedIngredient(extracted, ingredient, None)


def unmatched(surface_form: str) -> LinkedIngredient:
    """Creates an unmatched ingredient fixture for classifier tests."""
    extracted = ExtractedIngredient(
        surface_form=surface_form,
        normalized_text=surface_form,
        start_char=0,
        end_char=len(surface_form),
        matched_ingredient_id=None,
        match_method=MatchMethod.UNMATCHED,
        match_score=0.0,
    )
    return LinkedIngredient(extracted, None, None)


def create_classifier(**kwargs) -> TypicalityCuisineClassifier:
    """Creates the classifier with deterministic in-memory adapters."""
    return TypicalityCuisineClassifier(
        InMemoryCuisineCatalog(),
        InMemoryTypicalityRepository(),
        **kwargs,
    )


def test_ranks_hungarian_cuisine_first() -> None:
    result = create_classifier().classify(
        (
            linked("chicken", "Chicken", IngredientCategory.MEAT),
            linked("paprika", "Paprika", IngredientCategory.SPICE),
            linked("sour_cream", "SourCream", IngredientCategory.DAIRY_PRODUCT),
        )
    )
    assert result.best_prediction is not None
    assert result.best_prediction.cuisine.cuisine_id == "hungarian"
    assert result.best_prediction.score == pytest.approx((0.30 + 0.95 + 0.80) / 3)
    assert tuple(item.ingredient_id for item in result.best_prediction.evidence) == (
        "paprika",
        "sour_cream",
        "chicken",
    )


def test_returns_only_requested_number_of_predictions() -> None:
    result = create_classifier(maximum_predictions=1).classify(
        (linked("chicken", "Chicken", IngredientCategory.MEAT),)
    )
    assert len(result.predictions) == 1


def test_deduplicates_repeated_ingredients() -> None:
    chicken = linked("chicken", "Chicken", IngredientCategory.MEAT)
    result = create_classifier().classify((chicken, chicken))
    assert result.best_prediction is not None
    assert result.best_prediction.score == pytest.approx(0.35)


def test_preserves_unmatched_ingredients() -> None:
    result = create_classifier().classify((unmatched("gochujang"),))
    assert result.predictions == ()
    assert result.unmatched_ingredients == ("gochujang",)


def test_applies_minimum_score_threshold() -> None:
    result = create_classifier(minimum_score=0.40).classify(
        (linked("chicken", "Chicken", IngredientCategory.MEAT),)
    )
    assert result.predictions == ()


def test_rejects_invalid_configuration() -> None:
    with pytest.raises(ValueError, match="maximum_predictions"):
        create_classifier(maximum_predictions=0)
    with pytest.raises(ValueError, match="minimum_score"):
        create_classifier(minimum_score=1.1)
``

---

## File: `test\test_world_cuisines_record_mapper.py`

``python
from __future__ import annotations

from cuisine_assistant.importing import (
    ImportSourceType,
    TextualImportOptions,
    TextualImportSource,
    WorldCuisinesRecordMapper,
)


def source() -> TextualImportSource:
    """Creates the World Cuisines source metadata used by mapper tests."""
    return TextualImportSource(
        ImportSourceType.HUGGING_FACE,
        "worldcuisines/food-kb",
        "default",
        split="main",
        license_name="CC BY-SA 4.0",
    )


def rawon_record() -> dict:
    """Creates a representative food-kb row without relying on network access."""
    return {
        "name": "Rawon",
        "alias": [{"ꦫꦮꦺꦴꦤ꧀": "Javanese"}],
        "coarse_categories": ["soup"],
        "fine_categories": ["beef soup"],
        "cuisines": ["Indonesian"],
        "associated_cuisines": ["Indonesian", "Singaporean"],
        "area": ["Surabaya", "Malang", "East Java"],
        "countries": ["Indonesia"],
        "region1": "South Eastern Asia",
        "region2": "nan",
        "region3": None,
        "region4": None,
        "region5": None,
        "text_description": (
            "The soup is composed of garlic, shallots, ginger and turmeric."
        ),
        "image1": {"bytes": "must be ignored"},
        "image1_url": "https://example.invalid/rawon.jpg",
        "image1_license": "CC BY-SA 4.0",
    }


def test_maps_world_cuisines_schema_to_normalized_record() -> None:
    """Verifies names, aliases, categories, cuisines, places, and source metadata."""
    mapped = WorldCuisinesRecordMapper().map_record(
        rawon_record(),
        source(),
        TextualImportOptions(maximum_records=500),
    )

    assert mapped is not None
    assert mapped.external_id == "rawon__indonesian"
    assert mapped.name == "Rawon"
    assert mapped.aliases == ("ꦫꦮꦺꦴꦤ꧀",)
    assert mapped.categories == ("soup", "beef soup")
    assert tuple(item.cuisine_id for item in mapped.cuisines) == (
        "indonesian",
        "singaporean",
    )
    assert mapped.cuisines[0].ontology_id == "IndonesianCuisine"
    assert mapped.cuisines[0].origin_place_id == "indonesia"
    assert any(item.place_id == "indonesia" for item in mapped.places)
    assert any(item.place_id == "south_eastern_asia" for item in mapped.places)
    assert mapped.source_url == (
        "https://huggingface.co/datasets/worldcuisines/food-kb"
    )
    assert mapped.source_license == "CC BY-SA 4.0"


def test_ignores_all_image_columns_even_when_mapper_is_used_directly() -> None:
    """Verifies image fields cannot leak into the normalized record."""
    record = rawon_record()
    record["image8_url"] = "https://example.invalid/other.png"
    record["thumbnail"] = "https://example.invalid/thumb.webp"

    mapped = WorldCuisinesRecordMapper().map_record(
        record,
        source(),
        TextualImportOptions(),
    )

    assert mapped is not None
    assert mapped.source_url.endswith("worldcuisines/food-kb")
    assert ".jpg" not in str(mapped)
    assert ".png" not in str(mapped)
    assert ".webp" not in str(mapped)


def test_returns_none_when_name_is_missing() -> None:
    """Verifies unnamed rows are skipped by the default importer."""
    assert (
        WorldCuisinesRecordMapper().map_record(
            {"text_description": "No name"},
            source(),
            TextualImportOptions(),
        )
        is None
    )


def test_respects_alias_and_description_options() -> None:
    """Verifies optional text fields can be excluded from generated bundles."""
    mapped = WorldCuisinesRecordMapper().map_record(
        rawon_record(),
        source(),
        TextualImportOptions(
            include_aliases=False,
            include_descriptions=False,
        ),
    )

    assert mapped is not None
    assert mapped.aliases == ()
    assert mapped.description is None


def test_handles_no_alias_marker_and_nan_regions() -> None:
    """Verifies dataset sentinel values do not become aliases or places."""
    record = rawon_record()
    record["alias"] = [{"no_alias": True}]
    record["region1"] = "nan"

    mapped = WorldCuisinesRecordMapper().map_record(
        record,
        source(),
        TextualImportOptions(),
    )

    assert mapped is not None
    assert mapped.aliases == ()
    assert all(item.name.lower() != "nan" for item in mapped.places)
``
