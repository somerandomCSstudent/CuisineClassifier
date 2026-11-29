
---

## File: `src\cuisine_assistant\__init__.py`

``python

``

---

## File: `src\cuisine_assistant\application\__init__.py`

``python
from .classify_recipe import (
    ClassifyRecipeResult,
    ClassifyRecipeUseCase,
)
from .link_ingredients import (
    LinkIngredientsResult,
    LinkIngredientsUseCase,
)
from .recommend_dishes import (
    RecommendDishesResult,
    RecommendDishesUseCase,
)
from .resolve_knowledge_base import (
    ResolveKnowledgeBaseResult,
    ResolveKnowledgeBaseUseCase,
)
from .search_recipes import (
    SearchRecipesResult,
    SearchRecipesUseCase,
)
from .select_knowledge_base import (
    KnowledgeBaseSummary,
    SelectKnowledgeBaseResult,
    SelectKnowledgeBaseUseCase,
)
from .ask_cuisine_question import (
    AskCuisineQuestionResult,
    AskCuisineQuestionUseCase,
)


__all__ = [
    "ClassifyRecipeResult",
    "ClassifyRecipeUseCase",
    "KnowledgeBaseSummary",
    "LinkIngredientsResult",
    "LinkIngredientsUseCase",
    "RecommendDishesResult",
    "RecommendDishesUseCase",
    "ResolveKnowledgeBaseResult",
    "ResolveKnowledgeBaseUseCase",
    "SearchRecipesResult",
    "SearchRecipesUseCase",
    "SelectKnowledgeBaseResult",
    "SelectKnowledgeBaseUseCase",
    "AskCuisineQuestionResult",
    "AskCuisineQuestionUseCase",
]
``

---

## File: `src\cuisine_assistant\application\ask_cuisine_question.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.application.search_recipes import (
    SearchRecipesResult,
    SearchRecipesUseCase,
)
from cuisine_assistant.rag.answer_models import (
    GroundedAnswer,
)
from cuisine_assistant.rag.answer_ports import (
    GroundedAnswerGenerator,
)
from cuisine_assistant.rag.context_builder import (
    RagContextBuilder,
)
from cuisine_assistant.rag.models import (
    RagContext,
)

@dataclass(frozen=True)
class AskCuisineQuestionResult:
    """Contains retrieval, grounding context, and the final supported answer."""

    question: str
    search_result: SearchRecipesResult
    context: RagContext
    answer: GroundedAnswer

    @property
    def has_grounded_answer(self) -> bool:
        """Returns whether the answer is supported by retrieved evidence."""
        return not self.answer.insufficient_evidence


class AskCuisineQuestionUseCase:
    """Searches recipes, builds RDF-grounded context, and generates an answer."""

    def __init__(
        self,
        search_recipes: SearchRecipesUseCase,
        context_builder: RagContextBuilder,
        answer_generator: GroundedAnswerGenerator,
    ) -> None:
        self._search_recipes = search_recipes
        self._context_builder = context_builder
        self._answer_generator = answer_generator

    def execute(self, question: str) -> AskCuisineQuestionResult:
        """Answers one English cuisine question from bundle evidence only."""
        normalized_question = question.strip()
        if not normalized_question:
            raise ValueError("question must not be empty")

        search_result = self._search_recipes.execute(normalized_question)
        context = self._context_builder.build(search_result)
        answer = self._answer_generator.generate(context)
        return AskCuisineQuestionResult(
            question=normalized_question,
            search_result=search_result,
            context=context,
            answer=answer,
        )
``

---

## File: `src\cuisine_assistant\application\classify_recipe.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.application.link_ingredients import (
    LinkIngredientsResult,
    LinkIngredientsUseCase,
)
from cuisine_assistant.domain.models import ClassificationResult
from cuisine_assistant.domain.ports import CuisineClassifier


@dataclass(frozen=True)
class ClassifyRecipeResult:
    """Combines ingredient-linking details with cultural cuisine predictions."""

    linking: LinkIngredientsResult
    classification: ClassificationResult

    @property
    def has_predictions(self) -> bool:
        """Returns whether at least one cuisine prediction is available."""
        return bool(self.classification.predictions)


class ClassifyRecipeUseCase:
    """Links recipe ingredients and classifies the recipe into cuisines."""

    def __init__(
        self,
        link_ingredients: LinkIngredientsUseCase,
        classifier: CuisineClassifier,
    ) -> None:
        self._link_ingredients = link_ingredients
        self._classifier = classifier

    def execute(self, recipe_text: str) -> ClassifyRecipeResult:
        linking_result = self._link_ingredients.execute(recipe_text)
        classification_result = self._classifier.classify(
            linking_result.linked_ingredients
        )
        return ClassifyRecipeResult(
            linking=linking_result,
            classification=classification_result,
        )
``

---

## File: `src\cuisine_assistant\application\extract_ingredients.py`

``python
from __future__ import annotations

from cuisine_assistant.domain.models import ExtractedIngredient
from cuisine_assistant.domain.ports import IngredientExtractor


class ExtractIngredientsUseCase:
    def __init__(self, extractor: IngredientExtractor) -> None:
        self._extractor = extractor

    def execute(self, recipe_text: str) -> list[ExtractedIngredient]:
        if not recipe_text.strip():
            return []
        return self._extractor.extract(recipe_text)
``

---

## File: `src\cuisine_assistant\application\link_ingredients.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.domain.models import LinkedIngredient
from cuisine_assistant.domain.ports import IngredientExtractor
from cuisine_assistant.linking import IngredientEntityLinker


@dataclass(frozen=True)
class LinkIngredientsResult:
    linked_ingredients: tuple[LinkedIngredient, ...]

    @property
    def linked_count(self) -> int:
        return sum(
            item.is_linked_to_knowledge_graph
            for item in self.linked_ingredients
        )

    @property
    def catalog_only_count(self) -> int:
        return sum(
            item.ingredient is not None
            and not item.is_linked_to_knowledge_graph
            for item in self.linked_ingredients
        )

    @property
    def unmatched_count(self) -> int:
        return sum(
            item.ingredient is None
            for item in self.linked_ingredients
        )


class LinkIngredientsUseCase:
    """Extracts ingredients and links them to canonical and OWL entities."""

    def __init__(
        self,
        extractor: IngredientExtractor,
        linker: IngredientEntityLinker,
    ) -> None:
        self._extractor = extractor
        self._linker = linker

    def execute(self, recipe_text: str) -> LinkIngredientsResult:
        if not recipe_text or not recipe_text.strip():
            return LinkIngredientsResult(linked_ingredients=())

        extracted = self._extractor.extract(recipe_text)
        linked = self._linker.link_all(extracted)
        return LinkIngredientsResult(linked_ingredients=linked)
``

---

## File: `src\cuisine_assistant\application\recommend_dishes.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.application.classify_recipe import (
    ClassifyRecipeResult,
    ClassifyRecipeUseCase,
)
from cuisine_assistant.domain.recommendation_models import (
    CuisinePreference,
    RecommendationRequest,
    RecommendationResult,
)
from cuisine_assistant.domain.recommendation_ports import (
    CuisinePreferenceExtractor,
    DishRecommender,
)


@dataclass(frozen=True)
class RecommendDishesResult:
    """Combines recipe classification, cuisine preference, and dish recommendations."""

    classification: ClassifyRecipeResult
    cuisine_preference: CuisinePreference | None
    recommendation: RecommendationResult

    @property
    def has_recommendations(self) -> bool:
        """Returns whether at least one dish recommendation is available."""
        return bool(self.recommendation.recommendations)


class RecommendDishesUseCase:
    """Classifies a recipe, extracts cuisine preference, and recommends dishes."""

    def __init__(
        self,
        classify_recipe: ClassifyRecipeUseCase,
        cuisine_preference_extractor: CuisinePreferenceExtractor,
        dish_recommender: DishRecommender,
    ) -> None:
        self._classify_recipe = classify_recipe
        self._cuisine_preference_extractor = cuisine_preference_extractor
        self._dish_recommender = dish_recommender

    def execute(self, user_text: str) -> RecommendDishesResult:
        classification = self._classify_recipe.execute(user_text)
        cuisine_preference = self._cuisine_preference_extractor.extract(
            user_text
        )
        request = RecommendationRequest(
            linked_ingredients=classification.linking.linked_ingredients,
            cuisine_predictions=classification.classification.predictions,
            preferred_cuisine=cuisine_preference,
        )
        recommendation = self._dish_recommender.recommend(request)
        return RecommendDishesResult(
            classification=classification,
            cuisine_preference=cuisine_preference,
            recommendation=recommendation,
        )
``

---

## File: `src\cuisine_assistant\application\resolve_knowledge_base.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.application.select_knowledge_base import (
    SelectKnowledgeBaseUseCase,
)
from cuisine_assistant.knowledge_base.models import KnowledgeBaseBundle


@dataclass(frozen=True)
class ResolveKnowledgeBaseResult:
    """Contains the bundle resolved for a non-interactive application command."""

    bundle: KnowledgeBaseBundle


class ResolveKnowledgeBaseUseCase:
    """Resolves an explicit or default knowledge base for scripts and automation."""

    def __init__(self, selection_use_case: SelectKnowledgeBaseUseCase) -> None:
        self._selection_use_case = selection_use_case

    def execute(
        self,
        requested_id: str | None,
    ) -> ResolveKnowledgeBaseResult:
        """Resolves the requested bundle or the only available bundle."""
        if requested_id and requested_id.strip():
            selected = self._selection_use_case.execute(requested_id.strip())
            return ResolveKnowledgeBaseResult(bundle=selected.bundle)

        available = self._selection_use_case.list_available()
        if not available:
            raise RuntimeError("No valid knowledge base bundle is available")
        if len(available) > 1:
            identifiers = ", ".join(
                summary.knowledge_base_id for summary in available
            )
            raise ValueError(
                "Multiple knowledge bases are available. "
                f"Specify one of: {identifiers}"
            )

        selected = self._selection_use_case.execute(
            available[0].knowledge_base_id
        )
        return ResolveKnowledgeBaseResult(bundle=selected.bundle)
``

---

## File: `src\cuisine_assistant\application\search_recipes.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.application.link_ingredients import (
    LinkIngredientsResult,
    LinkIngredientsUseCase,
)
from cuisine_assistant.domain.recommendation_models import CuisinePreference
from cuisine_assistant.domain.recommendation_ports import CuisinePreferenceExtractor
from cuisine_assistant.retrieval import (
    RecipeRetriever,
    RecipeSearchQuery,
    RecipeSearchResult,
)


@dataclass(frozen=True)
class SearchRecipesResult:
    """Combines query interpretation and ranked recipe document retrieval."""

    query_text: str
    linking: LinkIngredientsResult
    cuisine_preference: CuisinePreference | None
    search: RecipeSearchResult

    @property
    def has_results(self) -> bool:
        """Returns whether at least one recipe document was retrieved."""
        return bool(self.search.hits)


class SearchRecipesUseCase:
    """Links query ingredients, detects cuisine preference, and retrieves recipes."""

    def __init__(
        self,
        link_ingredients: LinkIngredientsUseCase,
        cuisine_preference_extractor: CuisinePreferenceExtractor,
        recipe_retriever: RecipeRetriever,
        *,
        maximum_results: int = 5,
    ) -> None:
        if maximum_results < 1:
            raise ValueError("maximum_results must be at least 1")
        self._link_ingredients = link_ingredients
        self._cuisine_preference_extractor = cuisine_preference_extractor
        self._recipe_retriever = recipe_retriever
        self._maximum_results = maximum_results

    def execute(self, query_text: str) -> SearchRecipesResult:
        """Returns explainable top-k recipes for one English search query."""
        normalized_query = query_text.strip()
        if not normalized_query:
            raise ValueError("query_text must not be empty")

        linking = self._link_ingredients.execute(normalized_query)
        cuisine_preference = self._cuisine_preference_extractor.extract(
            normalized_query
        )
        search_query = RecipeSearchQuery(
            text=normalized_query,
            maximum_results=self._maximum_results,
            cuisine_id=(
                cuisine_preference.cuisine_id
                if cuisine_preference is not None
                else None
            ),
            required_ingredient_ids=self._linked_ingredient_ids(linking),
        )
        search = self._recipe_retriever.search(search_query)
        return SearchRecipesResult(
            query_text=normalized_query,
            linking=linking,
            cuisine_preference=cuisine_preference,
            search=search,
        )

    @staticmethod
    def _linked_ingredient_ids(
        linking: LinkIngredientsResult,
    ) -> tuple[str, ...]:
        identifiers: list[str] = []
        seen: set[str] = set()
        for linked in linking.linked_ingredients:
            ingredient = linked.ingredient
            if ingredient is None:
                continue
            ingredient_id = ingredient.ingredient_id
            if ingredient_id not in seen:
                seen.add(ingredient_id)
                identifiers.append(ingredient_id)
        return tuple(identifiers)
``

---

## File: `src\cuisine_assistant\application\select_knowledge_base.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.knowledge_base.models import KnowledgeBaseBundle
from cuisine_assistant.knowledge_base.ports import (
    KnowledgeBaseRegistry,
    KnowledgeBaseValidator,
)


@dataclass(frozen=True)
class KnowledgeBaseSummary:
    """Provides display-ready information about one selectable knowledge base."""

    knowledge_base_id: str
    name: str
    version: str
    source: str
    language: str
    dish_count: int
    ingredient_count: int
    cuisine_count: int
    triple_count: int


@dataclass(frozen=True)
class SelectKnowledgeBaseResult:
    """Contains the validated knowledge base bundle selected by the user."""

    bundle: KnowledgeBaseBundle

    @property
    def knowledge_base_id(self) -> str:
        """Returns the stable identifier of the selected knowledge base."""
        return self.bundle.metadata.knowledge_base_id


class SelectKnowledgeBaseUseCase:
    """Lists valid knowledge bases and selects one complete bundle by identifier."""

    def __init__(
        self,
        registry: KnowledgeBaseRegistry,
        validator: KnowledgeBaseValidator,
    ) -> None:
        self._registry = registry
        self._validator = validator

    def list_available(self) -> tuple[KnowledgeBaseSummary, ...]:
        """Returns display-ready summaries for every registered valid bundle."""
        return tuple(
            self._to_summary(bundle)
            for bundle in self._registry.list_available()
        )

    def execute(self, knowledge_base_id: str) -> SelectKnowledgeBaseResult:
        """Returns a validated bundle or raises a clear selection error."""
        normalized_id = knowledge_base_id.strip()
        if not normalized_id:
            raise ValueError("knowledge_base_id must not be empty")

        bundle = self._registry.get_by_id(normalized_id)
        if bundle is None:
            available_ids = tuple(
                item.knowledge_base_id for item in self.list_available()
            )
            available_text = ", ".join(available_ids) or "none"
            raise LookupError(
                f"Unknown knowledge base '{normalized_id}'. "
                f"Available knowledge bases: {available_text}"
            )

        validation = self._validator.validate(bundle)
        if not validation.is_valid:
            missing = ", ".join(
                str(path.relative_to(bundle.paths.root))
                for path in validation.missing_files
            )
            raise ValueError(
                f"Knowledge base '{normalized_id}' is incomplete: {missing}"
            )

        return SelectKnowledgeBaseResult(bundle=bundle)

    @staticmethod
    def _to_summary(bundle: KnowledgeBaseBundle) -> KnowledgeBaseSummary:
        metadata = bundle.metadata
        return KnowledgeBaseSummary(
            knowledge_base_id=metadata.knowledge_base_id,
            name=metadata.name,
            version=metadata.version,
            source=metadata.source,
            language=metadata.language,
            dish_count=metadata.dish_count,
            ingredient_count=metadata.ingredient_count,
            cuisine_count=metadata.cuisine_count,
            triple_count=metadata.triple_count,
        )
``

---

## File: `src\cuisine_assistant\bootstrap.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.application import (
    AskCuisineQuestionUseCase,
    ClassifyRecipeUseCase,
    LinkIngredientsUseCase,
    RecommendDishesUseCase,
    SearchRecipesUseCase,
)
from cuisine_assistant.rag import (
    RagContextBuilder,
    RdfLibRagFactProvider,
    TemplateGroundedAnswerGenerator,
)

from cuisine_assistant.catalog import (
    CsvCuisineCatalog,
    CsvCuisinePreferenceCatalog,
    CsvCuisineTypicalityRepository,
    CsvDishCatalog,
    CsvIngredientCatalog,
)
from cuisine_assistant.classification import (
    TypicalityCuisineClassifier,
)
from cuisine_assistant.knowledge_base.models import (
    KnowledgeBaseBundle,
)
from cuisine_assistant.knowledge_graph import (
    RdfLibKnowledgeGraphRepository,
)
from cuisine_assistant.linking import IngredientEntityLinker
from cuisine_assistant.nlp import (
    EnglishTextNormalizer,
    LexicalCuisinePreferenceExtractor,
    SpacyPhraseIngredientExtractor,
)
from cuisine_assistant.recommendation import (
    KnowledgeBasedDishRecommender,
)
from cuisine_assistant.retrieval import (
    CsvRecipeDocumentRepository,
)
from cuisine_assistant.retrieval_factory import (
    RecipeRetrieverFactory,
)
from cuisine_assistant.retrieval_strategy import (
    RecipeRetrievalStrategy,
)
from cuisine_assistant.search.lexical_search import (
    CsvLexicalEntitySearch,
)


@dataclass(frozen=True)
class ApplicationSettings:
    """Defines application behavior while data paths come from a bundle."""

    maximum_predictions: int = 3
    minimum_classification_score: float = 0.0

    maximum_recommendations: int = 3
    minimum_recommendation_score: float = 0.0

    maximum_recipe_search_results: int = 5

    bm25_k1: float = 1.5
    bm25_b: float = 0.75

    recipe_title_weight: float = 0.20
    recipe_cuisine_weight: float = 0.15
    recipe_ingredient_weight: float = 0.25
    
    maximum_rag_documents: int = 3
    maximum_rag_graph_facts: int = 20
    maximum_rag_excerpt_characters: int = 700
    maximum_answer_graph_facts: int = 4

    recipe_retrieval_strategy: str = (
        RecipeRetrievalStrategy.BM25.value
    )

    recipe_embedding_model_name: str = (
        "sentence-transformers/all-MiniLM-L6-v2"
    )
    recipe_embedding_device: str | None = None
    recipe_embedding_minimum_similarity: float = 0.0

    recipe_rrf_constant: int = 60
    recipe_lexical_weight: float = 1.0
    recipe_embedding_weight: float = 1.0
    recipe_candidate_multiplier: int = 3

    def __post_init__(self) -> None:
        self._validate_result_limits()
        self._validate_score_ranges()
        self._validate_bm25_settings()
        self._validate_retrieval_strategy()
        self._validate_embedding_settings()
        self._validate_hybrid_settings()
        if self.maximum_rag_excerpt_characters < 50:
            raise ValueError(
                "maximum_rag_excerpt_characters must be at least 50"
        )

    def _validate_result_limits(self) -> None:
        """Validates positive result-count settings."""
        for field_name in (
            "maximum_predictions",
            "maximum_recommendations",
            "maximum_recipe_search_results",
            "maximum_rag_documents",
            "maximum_rag_graph_facts",
            "maximum_answer_graph_facts",
        ):
            if getattr(self, field_name) < 1:
                raise ValueError(
                    f"{field_name} must be at least 1"
                )

    def _validate_score_ranges(self) -> None:
        """Validates settings that must remain in the zero-to-one range."""
        for field_name in (
            "minimum_classification_score",
            "minimum_recommendation_score",
            "bm25_b",
            "recipe_title_weight",
            "recipe_cuisine_weight",
            "recipe_ingredient_weight",
            "recipe_embedding_minimum_similarity",
        ):
            value = getattr(self, field_name)

            if not 0.0 <= value <= 1.0:
                raise ValueError(
                    f"{field_name} must be between 0.0 and 1.0"
                )

    def _validate_bm25_settings(self) -> None:
        """Validates BM25-specific parameters."""
        if self.bm25_k1 <= 0:
            raise ValueError(
                "bm25_k1 must be greater than zero"
            )

    def _validate_retrieval_strategy(self) -> None:
        """Validates the configured recipe retrieval strategy."""
        try:
            RecipeRetrievalStrategy(
                self.recipe_retrieval_strategy
            )
        except ValueError as error:
            raise ValueError(
                "recipe_retrieval_strategy must be "
                "bm25, embedding, or hybrid"
            ) from error

    def _validate_embedding_settings(self) -> None:
        """Validates embedding-model settings."""
        if not self.recipe_embedding_model_name.strip():
            raise ValueError(
                "recipe_embedding_model_name must not be empty"
            )

    def _validate_hybrid_settings(self) -> None:
        """Validates Reciprocal Rank Fusion settings."""
        if self.recipe_rrf_constant < 1:
            raise ValueError(
                "recipe_rrf_constant must be at least 1"
            )

        if self.recipe_lexical_weight < 0:
            raise ValueError(
                "recipe_lexical_weight must not be negative"
            )

        if self.recipe_embedding_weight < 0:
            raise ValueError(
                "recipe_embedding_weight must not be negative"
            )

        if (
            self.recipe_lexical_weight
            + self.recipe_embedding_weight
            == 0
        ):
            raise ValueError(
                "at least one recipe retriever weight "
                "must be positive"
            )

        if self.recipe_candidate_multiplier < 1:
            raise ValueError(
                "recipe_candidate_multiplier must be at least 1"
            )


@dataclass(frozen=True)
class ApplicationContainer:
    """Exposes use cases built from one active knowledge base bundle."""

    knowledge_base: KnowledgeBaseBundle
    link_ingredients: LinkIngredientsUseCase
    classify_recipe: ClassifyRecipeUseCase
    recommend_dishes: RecommendDishesUseCase
    search_recipes: SearchRecipesUseCase
    ask_cuisine_question: AskCuisineQuestionUseCase


def build_application_container(
    bundle: KnowledgeBaseBundle,
    settings: ApplicationSettings | None = None,
) -> ApplicationContainer:
    """Builds all application components from one selected bundle."""
    effective_settings = settings or ApplicationSettings()
    paths = bundle.paths

    normalizer = EnglishTextNormalizer()

    entity_search = CsvLexicalEntitySearch(
        aliases_csv=paths.ingredient_aliases,
        normalizer=normalizer,
    )

    extractor = SpacyPhraseIngredientExtractor(
        normalizer=normalizer,
        search=entity_search,
    )

    ingredient_catalog = CsvIngredientCatalog(
        paths.ingredients
    )

    knowledge_graph = RdfLibKnowledgeGraphRepository(
        ontology_path=paths.ontology,
        base_iri=bundle.metadata.ontology_base_iri,
    )

    entity_linker = IngredientEntityLinker(
        ingredient_catalog=ingredient_catalog,
        knowledge_graph=knowledge_graph,
    )

    link_ingredients = LinkIngredientsUseCase(
        extractor=extractor,
        linker=entity_linker,
    )

    cuisine_catalog = CsvCuisineCatalog(
        paths.cuisines
    )

    typicality_repository = (
        CsvCuisineTypicalityRepository(
            paths.cuisine_ingredients
        )
    )

    classifier = TypicalityCuisineClassifier(
        cuisine_catalog=cuisine_catalog,
        typicality_repository=typicality_repository,
        maximum_predictions=(
            effective_settings.maximum_predictions
        ),
        minimum_score=(
            effective_settings.minimum_classification_score
        ),
    )

    classify_recipe = ClassifyRecipeUseCase(
        link_ingredients=link_ingredients,
        classifier=classifier,
    )

    cuisine_preference_catalog = (
        CsvCuisinePreferenceCatalog(
            csv_path=paths.cuisine_aliases,
            cuisine_catalog=cuisine_catalog,
        )
    )

    cuisine_preference_extractor = (
        LexicalCuisinePreferenceExtractor(
            cuisine_preference_catalog
        )
    )

    dish_catalog = CsvDishCatalog(
        paths.dishes
    )

    dish_recommender = KnowledgeBasedDishRecommender(
        dish_catalog=dish_catalog,
        ingredient_catalog=ingredient_catalog,
        knowledge_graph=knowledge_graph,
        maximum_recommendations=(
            effective_settings.maximum_recommendations
        ),
        minimum_score=(
            effective_settings.minimum_recommendation_score
        ),
    )

    recommend_dishes = RecommendDishesUseCase(
        classify_recipe=classify_recipe,
        cuisine_preference_extractor=(
            cuisine_preference_extractor
        ),
        dish_recommender=dish_recommender,
    )

    recipe_repository = CsvRecipeDocumentRepository(
        paths.recipes
    )

    recipe_retriever = RecipeRetrieverFactory().create(
        repository=recipe_repository,
        settings=effective_settings,
    )

    search_recipes = SearchRecipesUseCase(
        link_ingredients=link_ingredients,
        cuisine_preference_extractor=(
            cuisine_preference_extractor
        ),
        recipe_retriever=recipe_retriever,
        maximum_results=(
            effective_settings.maximum_recipe_search_results
        ),
    )
    
    rag_fact_provider = RdfLibRagFactProvider(
        ontology_path=paths.ontology,
        dishes_csv=paths.dishes,
        ontology_base_iri=(
            bundle.metadata.ontology_base_iri
        ),
    )

    rag_context_builder = RagContextBuilder(
        fact_provider=rag_fact_provider,
        maximum_documents=(
            effective_settings.maximum_rag_documents
        ),
        maximum_graph_facts=(
            effective_settings.maximum_rag_graph_facts
        ),
        maximum_excerpt_characters=(
            effective_settings.maximum_rag_excerpt_characters
        ),
    )

    grounded_answer_generator = (
        TemplateGroundedAnswerGenerator(
            maximum_graph_facts=(
                effective_settings.maximum_answer_graph_facts
            ),
        )
    )

    ask_cuisine_question = AskCuisineQuestionUseCase(
        search_recipes=search_recipes,
        context_builder=rag_context_builder,
        answer_generator=grounded_answer_generator,
    )
    
    return ApplicationContainer(
        knowledge_base=bundle,
        link_ingredients=link_ingredients,
        classify_recipe=classify_recipe,
        recommend_dishes=recommend_dishes,
        search_recipes=search_recipes,
        ask_cuisine_question=ask_cuisine_question,
    )
``

---

## File: `src\cuisine_assistant\catalog\__init__.py`

``python
from .csv_cuisine_catalog import CsvCuisineCatalog
from .csv_cuisine_preference_catalog import CsvCuisinePreferenceCatalog
from .csv_cuisine_typicality_repository import CsvCuisineTypicalityRepository
from .csv_dish_catalog import CsvDishCatalog
from .csv_ingredient_catalog import CsvIngredientCatalog

__all__ = [
    "CsvCuisineCatalog",
    "CsvCuisinePreferenceCatalog",
    "CsvCuisineTypicalityRepository",
    "CsvDishCatalog",
    "CsvIngredientCatalog",
]
``

---

## File: `src\cuisine_assistant\catalog\csv_cuisine_catalog.py`

``python
from __future__ import annotations

import csv
from pathlib import Path

from cuisine_assistant.domain.models import Cuisine
from cuisine_assistant.domain.ports import CuisineCatalog


class CsvCuisineCatalog(CuisineCatalog):
    """Loads canonical cuisine records from a UTF-8 CSV file into memory."""

    _REQUIRED_COLUMNS = {
        "cuisine_id",
        "name",
        "cuisine_group",
        "ontology_id",
    }

    def __init__(self, csv_path: str | Path) -> None:
        self._csv_path = Path(csv_path)
        cuisines = self._load_cuisines()
        self._cuisines = tuple(cuisines)
        self._by_id = self._build_unique_index(
            cuisines,
            key_name="cuisine_id",
            key_selector=lambda cuisine: cuisine.cuisine_id,
        )
        self._by_ontology_id = self._build_unique_index(
            cuisines,
            key_name="ontology_id",
            key_selector=lambda cuisine: cuisine.ontology_id,
        )

    def get_by_id(self, cuisine_id: str) -> Cuisine | None:
        return self._by_id.get(cuisine_id)

    def get_by_ontology_id(self, ontology_id: str) -> Cuisine | None:
        return self._by_ontology_id.get(ontology_id)

    def list_all(self) -> tuple[Cuisine, ...]:
        return self._cuisines

    def _load_cuisines(self) -> list[Cuisine]:
        if not self._csv_path.is_file():
            raise FileNotFoundError(
                f"Cuisine CSV file does not exist: {self._csv_path}"
            )
        with self._csv_path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            self._validate_header(reader.fieldnames)
            return [
                self._map_row(row, line_number)
                for line_number, row in enumerate(reader, start=2)
                if not self._is_empty_row(row)
            ]

    def _validate_header(self, fieldnames: list[str] | None) -> None:
        missing = self._REQUIRED_COLUMNS - set(fieldnames or ())
        if missing:
            columns = ", ".join(sorted(missing))
            raise ValueError(f"Cuisine CSV is missing required columns: {columns}")

    def _map_row(self, row: dict[str, str | None], line_number: int) -> Cuisine:
        try:
            return Cuisine(
                cuisine_id=self._required(row, "cuisine_id"),
                name=self._required(row, "name"),
                ontology_id=self._required(row, "ontology_id"),
                cuisine_group=self._required(row, "cuisine_group"),
                origin_place_id=self._optional(row.get("origin_place_id")),
                description=self._optional(row.get("description")),
            )
        except ValueError as error:
            raise ValueError(
                f"Invalid cuisine data at CSV line {line_number}: {error}"
            ) from error

    @staticmethod
    def _required(row: dict[str, str | None], column: str) -> str:
        value = row.get(column)
        if value is None or not value.strip():
            raise ValueError(f"{column} must not be empty")
        return value.strip()

    @staticmethod
    def _optional(value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @staticmethod
    def _is_empty_row(row: dict[str, str | None]) -> bool:
        return not any((value or "").strip() for value in row.values())

    @staticmethod
    def _build_unique_index(cuisines, key_name: str, key_selector) -> dict[str, Cuisine]:
        index: dict[str, Cuisine] = {}
        for cuisine in cuisines:
            key = key_selector(cuisine)
            if key in index:
                raise ValueError(f"Duplicate {key_name} in cuisine CSV: {key}")
            index[key] = cuisine
        return index
``

---

## File: `src\cuisine_assistant\catalog\csv_cuisine_preference_catalog.py`

``python
from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from cuisine_assistant.domain.models import Cuisine
from cuisine_assistant.domain.ports import CuisineCatalog
from cuisine_assistant.domain.recommendation_ports import CuisinePreferenceCatalog


class CsvCuisinePreferenceCatalog(CuisinePreferenceCatalog):
    """Maps normalized cuisine aliases from CSV to canonical cuisine records."""

    _REQUIRED_COLUMNS = {
        "cuisine_id",
        "alias",
    }

    def __init__(
        self,
        csv_path: str | Path,
        cuisine_catalog: CuisineCatalog,
    ) -> None:
        self._csv_path = Path(csv_path)
        self._cuisine_catalog = cuisine_catalog
        self._aliases = self._load_aliases()

    def find_by_alias(self, normalized_alias: str) -> Cuisine | None:
        return self._aliases.get(self._normalize(normalized_alias))

    def aliases(self) -> Iterable[str]:
        return self._aliases.keys()

    def _load_aliases(self) -> dict[str, Cuisine]:
        if not self._csv_path.is_file():
            raise FileNotFoundError(
                f"Cuisine alias CSV file does not exist: {self._csv_path}"
            )

        aliases: dict[str, Cuisine] = {}
        priorities: dict[str, int] = {}
        with self._csv_path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            self._validate_header(reader.fieldnames)
            for line_number, row in enumerate(reader, start=2):
                if self._is_empty_row(row):
                    continue
                cuisine_id = self._required(row, "cuisine_id")
                alias = self._normalize(self._required(row, "alias"))
                priority = self._parse_priority(row, line_number)
                cuisine = self._cuisine_catalog.get_by_id(cuisine_id)
                if cuisine is None:
                    raise ValueError(
                        f"Unknown cuisine_id at CSV line {line_number}: {cuisine_id}"
                    )

                existing = aliases.get(alias)
                if existing is not None and existing.cuisine_id != cuisine_id:
                    raise ValueError(
                        f"Cuisine alias maps to multiple cuisines at CSV line "
                        f"{line_number}: {alias}"
                    )
                if priority >= priorities.get(alias, -1):
                    aliases[alias] = cuisine
                    priorities[alias] = priority
        return aliases

    def _validate_header(self, fieldnames: list[str] | None) -> None:
        missing = self._REQUIRED_COLUMNS - set(fieldnames or ())
        if missing:
            columns = ", ".join(sorted(missing))
            raise ValueError(
                f"Cuisine alias CSV is missing required columns: {columns}"
            )

    @staticmethod
    def _parse_priority(row: dict[str, str | None], line_number: int) -> int:
        raw_value = (row.get("match_priority") or "0").strip()
        try:
            return int(raw_value)
        except ValueError as error:
            raise ValueError(
                f"Invalid match_priority at CSV line {line_number}: {raw_value}"
            ) from error

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(value.lower().split())

    @staticmethod
    def _required(row: dict[str, str | None], column: str) -> str:
        value = row.get(column)
        if value is None or not value.strip():
            raise ValueError(f"{column} must not be empty")
        return value.strip()

    @staticmethod
    def _is_empty_row(row: dict[str, str | None]) -> bool:
        return not any((value or "").strip() for value in row.values())
``

---

## File: `src\cuisine_assistant\catalog\csv_cuisine_typicality_repository.py`

``python
from __future__ import annotations

import csv
from pathlib import Path

from cuisine_assistant.domain.ports import CuisineTypicalityRepository


class CsvCuisineTypicalityRepository(CuisineTypicalityRepository):
    """Loads cuisine-to-ingredient typicality weights from a UTF-8 CSV file."""

    _REQUIRED_COLUMNS = {
        "cuisine_id",
        "ingredient_id",
        "typicality_score",
    }

    def __init__(self, csv_path: str | Path) -> None:
        self._csv_path = Path(csv_path)
        self._weights = self._load_weights()
        self._ingredient_ids_by_cuisine = self._build_cuisine_index()

    def get_weight(self, cuisine_id: str, ingredient_id: str) -> float:
        return self._weights.get((cuisine_id, ingredient_id), 0.0)

    def get_typical_ingredient_ids(self, cuisine_id: str) -> tuple[str, ...]:
        return self._ingredient_ids_by_cuisine.get(cuisine_id, ())

    def _load_weights(self) -> dict[tuple[str, str], float]:
        if not self._csv_path.is_file():
            raise FileNotFoundError(
                f"Cuisine typicality CSV file does not exist: {self._csv_path}"
            )
        with self._csv_path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            self._validate_header(reader.fieldnames)
            weights: dict[tuple[str, str], float] = {}
            for line_number, row in enumerate(reader, start=2):
                if self._is_empty_row(row):
                    continue
                cuisine_id = self._required(row, "cuisine_id")
                ingredient_id = self._required(row, "ingredient_id")
                score = self._parse_score(row, line_number)
                key = (cuisine_id, ingredient_id)
                if key in weights:
                    raise ValueError(
                        "Duplicate cuisine-ingredient typicality relation at "
                        f"CSV line {line_number}: {cuisine_id}, {ingredient_id}"
                    )
                weights[key] = score
            return weights

    def _build_cuisine_index(self) -> dict[str, tuple[str, ...]]:
        grouped: dict[str, list[str]] = {}
        for (cuisine_id, ingredient_id), score in self._weights.items():
            if score > 0.0:
                grouped.setdefault(cuisine_id, []).append(ingredient_id)
        return {
            cuisine_id: tuple(sorted(set(ingredient_ids)))
            for cuisine_id, ingredient_ids in grouped.items()
        }

    def _validate_header(self, fieldnames: list[str] | None) -> None:
        missing = self._REQUIRED_COLUMNS - set(fieldnames or ())
        if missing:
            columns = ", ".join(sorted(missing))
            raise ValueError(
                f"Cuisine typicality CSV is missing required columns: {columns}"
            )

    def _parse_score(self, row: dict[str, str | None], line_number: int) -> float:
        raw_score = self._required(row, "typicality_score")
        try:
            score = float(raw_score)
        except ValueError as error:
            raise ValueError(
                f"Invalid typicality_score at CSV line {line_number}: {raw_score}"
            ) from error
        if not 0.0 <= score <= 1.0:
            raise ValueError(
                f"typicality_score must be between 0.0 and 1.0 at CSV line {line_number}"
            )
        return score

    @staticmethod
    def _required(row: dict[str, str | None], column: str) -> str:
        value = row.get(column)
        if value is None or not value.strip():
            raise ValueError(f"{column} must not be empty")
        return value.strip()

    @staticmethod
    def _is_empty_row(row: dict[str, str | None]) -> bool:
        return not any((value or "").strip() for value in row.values())
``

---

## File: `src\cuisine_assistant\catalog\csv_dish_catalog.py`

``python
from __future__ import annotations

import csv
from pathlib import Path

from cuisine_assistant.domain.recommendation_models import Dish
from cuisine_assistant.domain.recommendation_ports import DishCatalog


class CsvDishCatalog(DishCatalog):
    """Loads canonical dish records from a UTF-8 CSV file into memory."""

    _REQUIRED_COLUMNS = {
        "dish_id",
        "name",
        "dish_category",
        "cuisine_id",
        "ontology_id",
    }

    def __init__(self, csv_path: str | Path) -> None:
        self._csv_path = Path(csv_path)
        dishes = self._load_dishes()
        self._dishes = tuple(dishes)
        self._by_id = self._build_unique_index(
            dishes,
            key_name="dish_id",
            key_selector=lambda dish: dish.dish_id,
        )
        self._by_ontology_id = self._build_unique_index(
            dishes,
            key_name="ontology_id",
            key_selector=lambda dish: dish.ontology_id,
        )

    def get_by_id(self, dish_id: str) -> Dish | None:
        return self._by_id.get(dish_id)

    def get_by_ontology_id(self, ontology_id: str) -> Dish | None:
        return self._by_ontology_id.get(ontology_id)

    def list_all(self) -> tuple[Dish, ...]:
        return self._dishes

    def _load_dishes(self) -> list[Dish]:
        if not self._csv_path.is_file():
            raise FileNotFoundError(f"Dish CSV file does not exist: {self._csv_path}")

        with self._csv_path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            self._validate_header(reader.fieldnames)
            return [
                self._map_row(row, line_number)
                for line_number, row in enumerate(reader, start=2)
                if not self._is_empty_row(row)
            ]

    def _validate_header(self, fieldnames: list[str] | None) -> None:
        missing = self._REQUIRED_COLUMNS - set(fieldnames or ())
        if missing:
            columns = ", ".join(sorted(missing))
            raise ValueError(f"Dish CSV is missing required columns: {columns}")

    def _map_row(self, row: dict[str, str | None], line_number: int) -> Dish:
        try:
            return Dish(
                dish_id=self._required(row, "dish_id"),
                name=self._required(row, "name"),
                ontology_id=self._required(row, "ontology_id"),
                dish_category=self._required(row, "dish_category"),
                cuisine_id=self._required(row, "cuisine_id"),
                description=self._optional(row.get("description")),
            )
        except ValueError as error:
            raise ValueError(
                f"Invalid dish data at CSV line {line_number}: {error}"
            ) from error

    @staticmethod
    def _required(row: dict[str, str | None], column: str) -> str:
        value = row.get(column)
        if value is None or not value.strip():
            raise ValueError(f"{column} must not be empty")
        return value.strip()

    @staticmethod
    def _optional(value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @staticmethod
    def _is_empty_row(row: dict[str, str | None]) -> bool:
        return not any((value or "").strip() for value in row.values())

    @staticmethod
    def _build_unique_index(dishes, key_name: str, key_selector) -> dict[str, Dish]:
        index: dict[str, Dish] = {}
        for dish in dishes:
            key = key_selector(dish)
            if key in index:
                raise ValueError(f"Duplicate {key_name} in dish CSV: {key}")
            index[key] = dish
        return index
``

---

## File: `src\cuisine_assistant\catalog\csv_ingredient_catalog.py`

``python
from __future__ import annotations

import csv
from pathlib import Path

from cuisine_assistant.domain.models import Ingredient, IngredientCategory
from cuisine_assistant.domain.ports import IngredientCatalog


class CsvIngredientCatalog(IngredientCatalog):
    """Loads canonical ingredients from a UTF-8 CSV file into memory."""

    _REQUIRED_COLUMNS = {
        "ingredient_id",
        "canonical_name",
        "ingredient_category",
        "ontology_id",
    }

    def __init__(self, csv_path: str | Path) -> None:
        self._csv_path = Path(csv_path)
        ingredients = self._load_ingredients()
        self._ingredients = tuple(ingredients)
        self._by_id = self._build_unique_index(
            ingredients,
            key_name="ingredient_id",
            key_selector=lambda ingredient: ingredient.ingredient_id,
        )
        self._by_ontology_id = self._build_unique_index(
            ingredients,
            key_name="ontology_id",
            key_selector=lambda ingredient: ingredient.ontology_id,
        )

    def get_by_id(self, ingredient_id: str) -> Ingredient | None:
        return self._by_id.get(ingredient_id)

    def get_by_ontology_id(self, ontology_id: str) -> Ingredient | None:
        return self._by_ontology_id.get(ontology_id)

    def list_all(self) -> tuple[Ingredient, ...]:
        return self._ingredients

    def _load_ingredients(self) -> list[Ingredient]:
        if not self._csv_path.is_file():
            raise FileNotFoundError(
                f"Ingredient CSV file does not exist: {self._csv_path}"
            )

        with self._csv_path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            self._validate_header(reader.fieldnames)
            return [
                self._map_row(row, line_number)
                for line_number, row in enumerate(reader, start=2)
                if not self._is_empty_row(row)
            ]

    def _validate_header(self, fieldnames: list[str] | None) -> None:
        available = set(fieldnames or [])
        missing = self._REQUIRED_COLUMNS - available
        if missing:
            columns = ", ".join(sorted(missing))
            raise ValueError(f"Ingredient CSV is missing required columns: {columns}")

    def _map_row(self, row: dict[str, str | None], line_number: int) -> Ingredient:
        try:
            category = IngredientCategory(self._required(row, "ingredient_category"))
            description = self._optional(row.get("description"))
            return Ingredient(
                ingredient_id=self._required(row, "ingredient_id"),
                canonical_name=self._required(row, "canonical_name"),
                category=category,
                ontology_id=self._required(row, "ontology_id"),
                description=description,
            )
        except (KeyError, ValueError) as error:
            raise ValueError(
                f"Invalid ingredient data at CSV line {line_number}: {error}"
            ) from error

    @staticmethod
    def _required(row: dict[str, str | None], column: str) -> str:
        value = row.get(column)
        if value is None or not value.strip():
            raise ValueError(f"{column} must not be empty")
        return value.strip()

    @staticmethod
    def _optional(value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @staticmethod
    def _is_empty_row(row: dict[str, str | None]) -> bool:
        return not any((value or "").strip() for value in row.values())

    @staticmethod
    def _build_unique_index(
        ingredients: list[Ingredient],
        key_name: str,
        key_selector,
    ) -> dict[str, Ingredient]:
        index: dict[str, Ingredient] = {}
        for ingredient in ingredients:
            key = key_selector(ingredient)
            if key in index:
                raise ValueError(f"Duplicate {key_name} in ingredient CSV: {key}")
            index[key] = ingredient
        return index
``

---

## File: `src\cuisine_assistant\classification\__init__.py`

``python
from .typicality_classifier import TypicalityCuisineClassifier

__all__ = ["TypicalityCuisineClassifier"]
``

---

## File: `src\cuisine_assistant\classification\typicality_classifier.py`

``python
from __future__ import annotations

from collections.abc import Iterable

from cuisine_assistant.domain.models import (
    ClassificationResult,
    Cuisine,
    CuisinePrediction,
    IngredientEvidence,
    LinkedIngredient,
)
from cuisine_assistant.domain.ports import (
    CuisineCatalog,
    CuisineClassifier,
    CuisineTypicalityRepository,
)


class TypicalityCuisineClassifier(CuisineClassifier):
    """Ranks cuisines by weighted typicality of the linked recipe ingredients."""

    def __init__(
        self,
        cuisine_catalog: CuisineCatalog,
        typicality_repository: CuisineTypicalityRepository,
        *,
        maximum_predictions: int = 3,
        minimum_score: float = 0.0,
    ) -> None:
        if maximum_predictions < 1:
            raise ValueError("maximum_predictions must be at least 1")
        if not 0.0 <= minimum_score <= 1.0:
            raise ValueError("minimum_score must be between 0.0 and 1.0")
        self._cuisine_catalog = cuisine_catalog
        self._typicality_repository = typicality_repository
        self._maximum_predictions = maximum_predictions
        self._minimum_score = minimum_score

    def classify(
        self,
        linked_ingredients: Iterable[LinkedIngredient],
    ) -> ClassificationResult:
        items = tuple(linked_ingredients)
        scored_ingredients = self._unique_catalog_ingredients(items)
        unmatched = self._unmatched_surface_forms(items)
        if not scored_ingredients:
            return ClassificationResult(unmatched_ingredients=unmatched)

        candidates: list[tuple[Cuisine, float, tuple[IngredientEvidence, ...]]] = []
        for cuisine in self._cuisine_catalog.list_all():
            score, evidence = self._score_cuisine(cuisine, scored_ingredients)
            if score > self._minimum_score:
                candidates.append((cuisine, score, evidence))

        candidates.sort(key=lambda item: (-item[1], item[0].cuisine_id))
        selected = candidates[: self._maximum_predictions]
        predictions = tuple(
            CuisinePrediction(
                cuisine=cuisine,
                score=score,
                rank=rank,
                evidence=evidence,
            )
            for rank, (cuisine, score, evidence) in enumerate(selected, start=1)
        )
        return ClassificationResult(
            predictions=predictions,
            unmatched_ingredients=unmatched,
        )

    def _score_cuisine(
        self,
        cuisine: Cuisine,
        ingredients,
    ) -> tuple[float, tuple[IngredientEvidence, ...]]:
        evidence: list[IngredientEvidence] = []
        total_weight = 0.0
        for ingredient in ingredients:
            weight = self._typicality_repository.get_weight(
                cuisine.cuisine_id,
                ingredient.ingredient_id,
            )
            if weight <= 0.0:
                continue
            total_weight += weight
            evidence.append(
                IngredientEvidence(
                    ingredient_id=ingredient.ingredient_id,
                    ingredient_ontology_id=ingredient.ontology_id,
                    weight=weight,
                    explanation=(
                        f"{ingredient.canonical_name} contributes {weight:.2f} "
                        f"to {cuisine.name}."
                    ),
                )
            )

        score = total_weight / len(ingredients)
        evidence.sort(key=lambda item: (-item.weight, item.ingredient_id))
        return score, tuple(evidence)

    @staticmethod
    def _unique_catalog_ingredients(
        linked_ingredients: tuple[LinkedIngredient, ...],
    ):
        unique = {}
        for item in linked_ingredients:
            if item.ingredient is not None:
                unique.setdefault(item.ingredient.ingredient_id, item.ingredient)
        return tuple(unique.values())

    @staticmethod
    def _unmatched_surface_forms(
        linked_ingredients: tuple[LinkedIngredient, ...],
    ) -> tuple[str, ...]:
        return tuple(
            item.extracted.surface_form
            for item in linked_ingredients
            if item.ingredient is None
        )
``

---

## File: `src\cuisine_assistant\cli\__init__.py`

``python
from .classification_result_formatter import ClassificationResultFormatter
from .console import ConsoleApplication
from .knowledge_base_selector import KnowledgeBaseSelector
from .link_result_formatter import LinkIngredientsResultFormatter
from .recipe_search_result_formatter import RecipeSearchResultFormatter
from .recommendation_result_formatter import RecommendationResultFormatter
from .grounded_answer_formatter import (
    GroundedAnswerFormatter,
)

__all__ = [
    "ClassificationResultFormatter",
    "ConsoleApplication",
    "KnowledgeBaseSelector",
    "LinkIngredientsResultFormatter",
    "RecipeSearchResultFormatter",
    "RecommendationResultFormatter",
    "GroundedAnswerFormatter",
]
``

---

## File: `src\cuisine_assistant\cli\classification_result_formatter.py`

``python
from __future__ import annotations

from cuisine_assistant.application import ClassifyRecipeResult


class ClassificationResultFormatter:
    """Formats the best cuisine prediction and the top ranked cuisine matches."""

    def __init__(self, maximum_matches: int = 3) -> None:
        if maximum_matches < 1:
            raise ValueError("maximum_matches must be at least 1")
        self._maximum_matches = maximum_matches

    def format(self, result: ClassifyRecipeResult) -> str:
        predictions = result.classification.predictions
        if not predictions:
            return self._format_missing_prediction(result)

        best = predictions[0]
        lines = [
            "Most likely cuisine:",
            best.cuisine.name,
            "",
            f"Classification score: {best.score:.2%}",
            "",
            f"Top {min(self._maximum_matches, len(predictions))} cuisine matches:",
        ]

        for prediction in predictions[: self._maximum_matches]:
            lines.append(
                f"{prediction.rank}. {prediction.cuisine.name}: "
                f"{prediction.score:.2%}"
            )

        if best.evidence:
            lines.extend(["", "Supporting ingredients:"])
            for evidence in best.evidence:
                lines.append(
                    f"- {evidence.ingredient_id.replace('_', ' ')}: "
                    f"{evidence.weight:.2f}"
                )

        self._append_unmatched_ingredients(
            lines,
            result.classification.unmatched_ingredients,
        )
        return "\n".join(lines)

    @staticmethod
    def _format_missing_prediction(result: ClassifyRecipeResult) -> str:
        lines = [
            "Most likely cuisine:",
            "No cuisine prediction is available.",
        ]
        ClassificationResultFormatter._append_unmatched_ingredients(
            lines,
            result.classification.unmatched_ingredients,
        )
        return "\n".join(lines)

    @staticmethod
    def _append_unmatched_ingredients(
        lines: list[str],
        unmatched_ingredients: tuple[str, ...],
    ) -> None:
        if not unmatched_ingredients:
            return
        lines.extend(["", "Unmatched ingredients:"])
        lines.extend(f"- {ingredient}" for ingredient in unmatched_ingredients)
``

---

## File: `src\cuisine_assistant\cli\console.py`

``python
from __future__ import annotations

from cuisine_assistant.application import (
    AskCuisineQuestionUseCase,
    ClassifyRecipeUseCase,
    LinkIngredientsUseCase,
    RecommendDishesUseCase,
    SearchRecipesUseCase,
)
from cuisine_assistant.cli.classification_result_formatter import (
    ClassificationResultFormatter,
)
from cuisine_assistant.cli.link_result_formatter import (
    LinkIngredientsResultFormatter,
)
from cuisine_assistant.cli.recipe_search_result_formatter import (
    RecipeSearchResultFormatter,
)
from cuisine_assistant.cli.recommendation_result_formatter import (
    RecommendationResultFormatter,
)
from cuisine_assistant.cli.grounded_answer_formatter import (
    GroundedAnswerFormatter,
)
from cuisine_assistant.knowledge_base.models import KnowledgeBaseMetadata


class ConsoleApplication:
    """Runs CLI workflows backed by one selected knowledge base bundle."""

    def __init__(
        self,
        knowledge_base: KnowledgeBaseMetadata,
        link_ingredients: LinkIngredientsUseCase,
        classify_recipe: ClassifyRecipeUseCase,
        recommend_dishes: RecommendDishesUseCase,
        search_recipes: SearchRecipesUseCase,
        link_formatter: LinkIngredientsResultFormatter,
        classification_formatter: ClassificationResultFormatter,
        recommendation_formatter: RecommendationResultFormatter,
        recipe_search_formatter: RecipeSearchResultFormatter,
        ask_cuisine_question: AskCuisineQuestionUseCase,
        grounded_answer_formatter: GroundedAnswerFormatter,
    ) -> None:
        self._knowledge_base = knowledge_base
        self._link_ingredients = link_ingredients
        self._classify_recipe = classify_recipe
        self._recommend_dishes = recommend_dishes
        self._search_recipes = search_recipes
        self._link_formatter = link_formatter
        self._classification_formatter = classification_formatter
        self._recommendation_formatter = recommendation_formatter
        self._recipe_search_formatter = recipe_search_formatter
        self._ask_cuisine_question = ask_cuisine_question
        self._grounded_answer_formatter = (
            grounded_answer_formatter
        )

    def run(self) -> None:
        print("\nCuisine Assistant")
        print(
            f"Active knowledge base: {self._knowledge_base.name} "
            f"({self._knowledge_base.version})"
        )
        print("1 - Link recipe ingredients to the knowledge graph")
        print("2 - Classify a recipe by cultural cuisine")
        print("3 - Recommend dishes")
        print("4 - Search recipe documents")
        print("5 - Ask a grounded cuisine question")
        print("6 - Exit\n")

        while True:
            choice = input("Select an option: ").strip()
            if choice == "1":
                self._run_linking()
            elif choice == "2":
                self._run_classification()
            elif choice == "3":
                self._run_recommendation()
            elif choice == "4":
                self._run_recipe_search()
            elif choice == "5":
                self._run_grounded_question_answering()
            elif choice in {"6", "exit", "quit"}:
                return
            else:
                print(
                    "Unknown option. "
                    "Please choose 1, 2, 3, 4, 5, or 6.\n"
                )

    def _run_linking(self) -> None:
        recipe_text = self._read_recipe_text()
        result = self._link_ingredients.execute(recipe_text)
        print(self._link_formatter.format(result))
        print()

    def _run_classification(self) -> None:
        recipe_text = self._read_recipe_text()
        result = self._classify_recipe.execute(recipe_text)
        print(self._link_formatter.format(result.linking))
        print()
        print(self._classification_formatter.format(result))
        print()

    def _run_recommendation(self) -> None:
        user_text = self._read_recipe_text()
        result = self._recommend_dishes.execute(user_text)
        print(self._link_formatter.format(result.classification.linking))
        print()
        print(self._classification_formatter.format(result.classification))
        print()
        print(self._recommendation_formatter.format(result))
        print()

    def _run_recipe_search(self) -> None:
        query_text = input("Enter an English recipe search query:\n> ").strip()
        result = self._search_recipes.execute(query_text)
        print(self._link_formatter.format(result.linking))
        print()
        print(self._recipe_search_formatter.format(result))
        print()
        
    def _run_grounded_question_answering(self) -> None:
        """Answers one English cuisine question from bundle evidence."""
        question = input(
            "Enter an English cuisine question:\n> "
        ).strip()

        result = self._ask_cuisine_question.execute(
            question
        )

        print(
            self._grounded_answer_formatter.format(
                result
            )
        )
        print()

    @staticmethod
    def _read_recipe_text() -> str:
        return input("Enter an English recipe or ingredient list:\n> ").strip()
``

---

## File: `src\cuisine_assistant\cli\grounded_answer_formatter.py`

``python
from __future__ import annotations

from cuisine_assistant.application.ask_cuisine_question import (
    AskCuisineQuestionResult,
)


class GroundedAnswerFormatter:
    """Formats a grounded cuisine answer, evidence, and sources for the CLI."""

    def format(self, result: AskCuisineQuestionResult) -> str:
        """Returns a readable grounded answer report with stable references."""
        answer = result.answer
        lines = [
            "Grounded cuisine answer:",
            answer.text,
        ]

        if answer.insufficient_evidence:
            lines.extend(
                [
                    "",
                    "Evidence status: insufficient grounded evidence",
                ]
            )
            return "\n".join(lines)

        if answer.citations:
            lines.extend(["", "Evidence:"])
            for citation in answer.citations:
                lines.append(
                    f"[{citation.reference_id}] "
                    f"{citation.reference_type}: "
                    f"{citation.description}"
                )

        if result.context.sources:
            lines.extend(["", "Sources:"])
            for index, source in enumerate(
                result.context.sources,
                start=1,
            ):
                location = source.source_url or source.source
                lines.append(
                    f"[S{index}] {source.title} | "
                    f"recipe_id={source.recipe_id} | {location}"
                )
                if source.license_name:
                    lines.append(
                        f"     License: {source.license_name}"
                    )

        if result.context.linked_ingredient_ids:
            lines.extend(
                [
                    "",
                    "Linked ingredients:",
                    ", ".join(
                        ingredient_id.replace("_", " ")
                        for ingredient_id in (
                            result.context.linked_ingredient_ids
                        )
                    ),
                ]
            )

        if result.context.cuisine_id:
            lines.extend(
                [
                    "",
                    "Detected cuisine preference:",
                    result.context.cuisine_id,
                ]
            )

        return "\n".join(lines)
``

---

## File: `src\cuisine_assistant\cli\knowledge_base_selector.py`

``python
from __future__ import annotations

from cuisine_assistant.application import (
    KnowledgeBaseSummary,
    SelectKnowledgeBaseResult,
    SelectKnowledgeBaseUseCase,
)


class KnowledgeBaseSelector:
    """Prompts the user to choose one complete local knowledge base bundle."""

    def __init__(self, use_case: SelectKnowledgeBaseUseCase) -> None:
        self._use_case = use_case

    def select(self) -> SelectKnowledgeBaseResult:
        """Displays available bundles and returns the validated user selection."""
        summaries = self._use_case.list_available()
        if not summaries:
            raise RuntimeError(
                "No valid knowledge base bundle is available in knowledge_bases/."
            )

        print("Available knowledge bases:")
        for index, summary in enumerate(summaries, start=1):
            print(self._format_summary(index, summary))

        while True:
            choice = input("Select a knowledge base: ").strip()
            selected_id = self._resolve_choice(choice, summaries)
            if selected_id is None:
                print(
                    f"Unknown selection. Enter a number from 1 to "
                    f"{len(summaries)} or a knowledge base ID.\n"
                )
                continue
            return self._use_case.execute(selected_id)

    @staticmethod
    def _resolve_choice(
        choice: str,
        summaries: tuple[KnowledgeBaseSummary, ...],
    ) -> str | None:
        if choice.isdigit():
            index = int(choice)
            if 1 <= index <= len(summaries):
                return summaries[index - 1].knowledge_base_id
            return None

        normalized = choice.strip()
        return next(
            (
                item.knowledge_base_id
                for item in summaries
                if item.knowledge_base_id == normalized
            ),
            None,
        )

    @staticmethod
    def _format_summary(
        index: int,
        summary: KnowledgeBaseSummary,
    ) -> str:
        return (
            f"{index} - {summary.name} [{summary.knowledge_base_id}]\n"
            f"    Version: {summary.version} | Source: {summary.source} | "
            f"Language: {summary.language}\n"
            f"    Dishes: {summary.dish_count} | "
            f"Ingredients: {summary.ingredient_count} | "
            f"Cuisines: {summary.cuisine_count} | "
            f"RDF triples: {summary.triple_count}"
        )
``

---

## File: `src\cuisine_assistant\cli\link_result_formatter.py`

``python
from __future__ import annotations

from cuisine_assistant.application import LinkIngredientsResult


class LinkIngredientsResultFormatter:
    """Formats linked ingredient results for the English command-line interface."""

    def format(self, result: LinkIngredientsResult) -> str:
        if not result.linked_ingredients:
            return "No ingredients were detected."

        lines = ["Detected ingredients:"]
        for item in result.linked_ingredients:
            lines.extend(self._format_item(item))

        lines.extend(
            [
                "",
                "Summary:",
                f"- Linked to knowledge graph: {result.linked_count}",
                f"- Catalog only: {result.catalog_only_count}",
                f"- Unmatched: {result.unmatched_count}",
            ]
        )
        return "\n".join(lines)

    @staticmethod
    def _format_item(item) -> list[str]:
        if item.ingredient is None:
            return [
                f"- Phrase: {item.extracted.surface_form}",
                "  Status: unmatched",
            ]

        graph_status = (
            "linked"
            if item.is_linked_to_knowledge_graph
            else "missing from knowledge graph"
        )
        ontology_id = item.ingredient.ontology_id
        rdf_types = (
            ", ".join(item.ontology_entity.rdf_types)
            if item.ontology_entity is not None
            and item.ontology_entity.rdf_types
            else "not available"
        )
        return [
            f"- Phrase: {item.extracted.surface_form}",
            f"  Canonical ingredient: {item.ingredient.canonical_name}",
            f"  Ingredient ID: {item.ingredient.ingredient_id}",
            f"  OWL entity: {ontology_id}",
            f"  RDF types: {rdf_types}",
            f"  Knowledge graph status: {graph_status}",
        ]
``

---

## File: `src\cuisine_assistant\cli\recipe_search_result_formatter.py`

``python
from __future__ import annotations

from cuisine_assistant.application import SearchRecipesResult


class RecipeSearchResultFormatter:
    """Formats ranked recipe documents and their retrieval evidence for the CLI."""

    def __init__(self, maximum_matches: int = 5) -> None:
        if maximum_matches < 1:
            raise ValueError("maximum_matches must be at least 1")
        self._maximum_matches = maximum_matches

    def format(self, result: SearchRecipesResult) -> str:
        """Returns a readable top-k recipe search report."""
        hits = result.search.hits[: self._maximum_matches]
        if not hits:
            return self._format_missing_result(result)

        best = hits[0]
        lines = [
            "Best recipe document match:",
            best.document.title,
            "",
            f"Search score: {best.score:.2%}",
            "",
            f"Top {len(hits)} recipe document matches:",
        ]
        for hit in hits:
            lines.append(
                f"{hit.rank}. {hit.document.title}: {hit.score:.2%}"
            )

        lines.extend(
            [
                "",
                "Search evidence for the best match:",
                f"- BM25 content match: {best.evidence.content_match_score:.2%}",
                f"- Title match: {best.evidence.title_match_score:.2%}",
                f"- Cuisine match: {best.evidence.cuisine_match_score:.2%}",
            ]
        )
        if best.evidence.matched_terms:
            lines.append(
                "- Matched terms: "
                + ", ".join(best.evidence.matched_terms)
            )
        if best.evidence.matched_ingredient_ids:
            lines.append(
                "- Matched ingredients: "
                + ", ".join(
                    identifier.replace("_", " ")
                    for identifier in best.evidence.matched_ingredient_ids
                )
            )

        lines.extend(
            [
                "",
                "Best document details:",
                f"- Recipe ID: {best.document.recipe_id}",
                f"- Dish ID: {best.document.dish_id}",
                f"- Cuisine: {best.document.cuisine_id or 'not specified'}",
                f"- Source: {best.document.source}",
            ]
        )
        if best.document.license_name:
            lines.append(f"- License: {best.document.license_name}")
        if best.document.source_url:
            lines.append(f"- Source URL: {best.document.source_url}")
        if best.document.ingredient_text:
            lines.append(
                f"- Ingredients: {best.document.ingredient_text}"
            )
        if best.document.instruction_text:
            lines.append(
                f"- Instructions: {best.document.instruction_text}"
            )
        elif best.document.raw_text:
            lines.append(f"- Text: {best.document.raw_text}")

        if result.cuisine_preference is not None:
            lines.extend(
                [
                    "",
                    "Detected cuisine preference:",
                    result.cuisine_preference.source_text,
                ]
            )
        return "\n".join(lines)

    @staticmethod
    def _format_missing_result(result: SearchRecipesResult) -> str:
        lines = [
            "Recipe document search:",
            "No matching recipe document is available.",
        ]
        if result.search.query.required_ingredient_ids:
            lines.append(
                "Required ingredients: "
                + ", ".join(
                    identifier.replace("_", " ")
                    for identifier in result.search.query.required_ingredient_ids
                )
            )
        if result.search.query.cuisine_id:
            lines.append(
                f"Cuisine filter: {result.search.query.cuisine_id}"
            )
        return "\n".join(lines)
``

---

## File: `src\cuisine_assistant\cli\recommendation_result_formatter.py`

``python
from __future__ import annotations

from cuisine_assistant.application import RecommendDishesResult


class RecommendationResultFormatter:
    """Formats the best dish recommendation and the top ranked dish matches."""

    def __init__(self, maximum_matches: int = 3) -> None:
        if maximum_matches < 1:
            raise ValueError("maximum_matches must be at least 1")
        self._maximum_matches = maximum_matches

    def format(self, result: RecommendDishesResult) -> str:
        recommendations = result.recommendation.recommendations
        if not recommendations:
            return self._format_missing_recommendation(result)

        best = recommendations[0]
        lines = [
            "Best recommendation:",
            best.dish.name,
            "",
            f"Recommendation score: {best.score:.2%}",
            "",
            f"Top {min(self._maximum_matches, len(recommendations))} dish recommendations:",
        ]

        for recommendation in recommendations[: self._maximum_matches]:
            lines.append(
                f"{recommendation.rank}. {recommendation.dish.name}: "
                f"{recommendation.score:.2%}"
            )

        lines.extend(["", "Recommendation evidence:"])
        lines.append(
            f"- Ingredient match: "
            f"{best.evidence.ingredient_match_score:.2%}"
        )
        lines.append(
            f"- Cuisine match: {best.evidence.cuisine_match_score:.2%}"
        )
        if best.evidence.matched_ingredient_ids:
            lines.append(
                "- Matched ingredients: "
                + ", ".join(
                    ingredient_id.replace("_", " ")
                    for ingredient_id in best.evidence.matched_ingredient_ids
                )
            )
        if best.evidence.missing_ingredient_ids:
            lines.append(
                "- Additional dish ingredients: "
                + ", ".join(
                    ingredient_id.replace("_", " ")
                    for ingredient_id in best.evidence.missing_ingredient_ids
                )
            )

        preference = result.cuisine_preference
        if preference is not None:
            lines.extend(
                [
                    "",
                    "Detected cuisine preference:",
                    f"{preference.source_text} "
                    f"({'strict' if preference.strict else 'preferred'})",
                ]
            )
        else:
            best_prediction = result.classification.classification.best_prediction
            if best_prediction is not None:
                lines.extend(
                    [
                        "",
                        "Inferred cuisine used for recommendation:",
                        f"{best_prediction.cuisine.name}: "
                        f"{best_prediction.score:.2%}",
                    ]
                )

        return "\n".join(lines)

    @staticmethod
    def _format_missing_recommendation(
        result: RecommendDishesResult,
    ) -> str:
        lines = [
            "Best recommendation:",
            "No dish recommendation is available.",
        ]
        if result.cuisine_preference is not None:
            lines.extend(
                [
                    "",
                    "Detected cuisine preference:",
                    result.cuisine_preference.source_text,
                ]
            )
        return "\n".join(lines)
``

---

## File: `src\cuisine_assistant\domain\__init__.py`

``python

``

---

## File: `src\cuisine_assistant\domain\models.py`

``python
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class MatchMethod(StrEnum):
    EXACT = "exact"
    ALIAS = "alias"
    LEMMA = "lemma"
    EMBEDDING = "embedding"
    UNMATCHED = "unmatched"


class IngredientCategory(StrEnum):
    DAIRY_PRODUCT = "DairyProduct"
    DAIRY_ALTERNATIVE = "DairyAlternative"
    EGG_PRODUCT = "EggProduct"
    FRUIT = "Fruit"
    GRAIN = "Grain"
    HERB = "Herb"
    LEGUME = "Legume"
    MEAT = "Meat"
    OIL = "Oil"
    SEAFOOD = "Seafood"
    SPICE = "Spice"
    VEGETABLE = "Vegetable"
    OTHER = "OtherIngredient"


@dataclass(frozen=True)
class SearchCandidate:
    entity_id: str
    matched_text: str
    method: MatchMethod
    score: float

    def __post_init__(self) -> None:
        _validate_non_empty("entity_id", self.entity_id)
        _validate_non_empty("matched_text", self.matched_text)
        _validate_score(self.score)


@dataclass(frozen=True)
class IngredientMention:
    surface_form: str
    normalized_text: str
    start_char: int
    end_char: int

    def __post_init__(self) -> None:
        _validate_non_empty("surface_form", self.surface_form)
        _validate_non_empty("normalized_text", self.normalized_text)
        _validate_span(self.start_char, self.end_char)


@dataclass(frozen=True)
class ExtractedIngredient:
    surface_form: str
    normalized_text: str
    start_char: int
    end_char: int
    matched_ingredient_id: str | None
    match_method: MatchMethod
    match_score: float
    candidate_ids: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        _validate_non_empty("surface_form", self.surface_form)
        _validate_non_empty("normalized_text", self.normalized_text)
        _validate_span(self.start_char, self.end_char)
        _validate_score(self.match_score)

        if self.match_method is MatchMethod.UNMATCHED:
            if self.matched_ingredient_id is not None:
                raise ValueError(
                    "matched_ingredient_id must be None for unmatched ingredients"
                )
            if self.match_score != 0.0:
                raise ValueError("match_score must be 0.0 for unmatched ingredients")
        elif self.matched_ingredient_id is None:
            raise ValueError(
                "matched_ingredient_id is required for a successful match"
            )


@dataclass(frozen=True)
class Ingredient:
    ingredient_id: str
    canonical_name: str
    category: IngredientCategory
    ontology_id: str
    description: str | None = None

    def __post_init__(self) -> None:
        _validate_non_empty("ingredient_id", self.ingredient_id)
        _validate_non_empty("canonical_name", self.canonical_name)
        _validate_non_empty("ontology_id", self.ontology_id)


@dataclass(frozen=True)
class OntologyEntityReference:
    ontology_id: str
    iri: str
    rdf_types: tuple[str, ...] = field(default_factory=tuple)
    exists_in_knowledge_graph: bool = False

    def __post_init__(self) -> None:
        _validate_non_empty("ontology_id", self.ontology_id)
        _validate_non_empty("iri", self.iri)


@dataclass(frozen=True)
class LinkedIngredient:
    extracted: ExtractedIngredient
    ingredient: Ingredient | None
    ontology_entity: OntologyEntityReference | None

    def __post_init__(self) -> None:
        if self.extracted.match_method is MatchMethod.UNMATCHED:
            if self.ingredient is not None or self.ontology_entity is not None:
                raise ValueError(
                    "Unmatched extraction cannot have ingredient or ontology links"
                )
            return

        if self.ingredient is None:
            raise ValueError("Matched extraction requires an Ingredient")
        if self.extracted.matched_ingredient_id != self.ingredient.ingredient_id:
            raise ValueError(
                "Extracted ingredient ID must match the linked Ingredient ID"
            )
        if self.ontology_entity is not None:
            if self.ingredient.ontology_id != self.ontology_entity.ontology_id:
                raise ValueError(
                    "Ingredient ontology_id must match the ontology reference"
                )

    @property
    def is_linked_to_knowledge_graph(self) -> bool:
        return bool(
            self.ontology_entity
            and self.ontology_entity.exists_in_knowledge_graph
        )


def _validate_non_empty(field_name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{field_name} must not be empty")


def _validate_score(score: float) -> None:
    if not 0.0 <= score <= 1.0:
        raise ValueError("score must be between 0.0 and 1.0")


def _validate_span(start_char: int, end_char: int) -> None:
    if start_char < 0:
        raise ValueError("start_char must not be negative")
    if end_char <= start_char:
        raise ValueError("end_char must be greater than start_char")


@dataclass(frozen=True)
class Cuisine:
    """Represents a canonical cuisine used for cultural classification."""

    cuisine_id: str
    name: str
    ontology_id: str
    cuisine_group: str
    origin_place_id: str | None = None
    description: str | None = None

    def __post_init__(self) -> None:
        _validate_non_empty("cuisine_id", self.cuisine_id)
        _validate_non_empty("name", self.name)
        _validate_non_empty("ontology_id", self.ontology_id)
        _validate_non_empty("cuisine_group", self.cuisine_group)


@dataclass(frozen=True)
class IngredientEvidence:
    """Describes how one linked ingredient contributes to a cuisine score."""

    ingredient_id: str
    ingredient_ontology_id: str
    weight: float
    explanation: str

    def __post_init__(self) -> None:
        _validate_non_empty("ingredient_id", self.ingredient_id)
        _validate_non_empty("ingredient_ontology_id", self.ingredient_ontology_id)
        _validate_score(self.weight)
        _validate_non_empty("explanation", self.explanation)


@dataclass(frozen=True)
class CuisinePrediction:
    """Represents one ranked cuisine candidate with supporting evidence."""

    cuisine: Cuisine
    score: float
    rank: int
    evidence: tuple[IngredientEvidence, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        _validate_score(self.score)
        if self.rank < 1:
            raise ValueError("rank must be at least 1")


@dataclass(frozen=True)
class ClassificationResult:
    """Contains ranked cuisine predictions and ingredients excluded from scoring."""

    predictions: tuple[CuisinePrediction, ...] = field(default_factory=tuple)
    unmatched_ingredients: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        ranks = tuple(prediction.rank for prediction in self.predictions)
        expected_ranks = tuple(range(1, len(self.predictions) + 1))
        if ranks != expected_ranks:
            raise ValueError("prediction ranks must be consecutive and start at 1")
        scores = tuple(prediction.score for prediction in self.predictions)
        if scores != tuple(sorted(scores, reverse=True)):
            raise ValueError("predictions must be ordered by descending score")

    @property
    def best_prediction(self) -> CuisinePrediction | None:
        """Returns the highest-ranked cuisine prediction when available."""
        return self.predictions[0] if self.predictions else None
``

---

## File: `src\cuisine_assistant\domain\ports.py`

``python
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable

from .models import (
    ClassificationResult,
    Cuisine,
    ExtractedIngredient,
    Ingredient,
    IngredientMention,
    LinkedIngredient,
    OntologyEntityReference,
    SearchCandidate,
)


class TextNormalizer(ABC):
    @abstractmethod
    def normalize(self, text: str) -> str:
        raise NotImplementedError


class IngredientMentionParser(ABC):
    @abstractmethod
    def parse(self, text: str) -> list[IngredientMention]:
        raise NotImplementedError


class EntitySearch(ABC):
    @abstractmethod
    def find(self, normalized_text: str) -> list[SearchCandidate]:
        raise NotImplementedError

    @abstractmethod
    def known_terms(self) -> Iterable[str]:
        raise NotImplementedError


class IngredientExtractor(ABC):
    @abstractmethod
    def extract(self, recipe_text: str) -> list[ExtractedIngredient]:
        raise NotImplementedError


class IngredientCatalog(ABC):
    """Provides technology-independent access to canonical ingredients."""

    @abstractmethod
    def get_by_id(self, ingredient_id: str) -> Ingredient | None:
        """Returns an ingredient by its stable application identifier."""
        raise NotImplementedError

    @abstractmethod
    def get_by_ontology_id(self, ontology_id: str) -> Ingredient | None:
        """Returns an ingredient by its local OWL entity identifier."""
        raise NotImplementedError

    @abstractmethod
    def list_all(self) -> tuple[Ingredient, ...]:
        """Returns all known ingredients as an immutable collection."""
        raise NotImplementedError


class KnowledgeGraphRepository(ABC):
    """Provides technology-independent read access to the cuisine knowledge graph."""

    @abstractmethod
    def get_entity_reference(
        self,
        ontology_id: str,
    ) -> OntologyEntityReference | None:
        """Returns an ontology reference when the entity exists in the graph."""
        raise NotImplementedError

    @abstractmethod
    def get_entity_types(self, ontology_id: str) -> tuple[str, ...]:
        """Returns the local RDF type identifiers assigned to an entity."""
        raise NotImplementedError

    @abstractmethod
    def find_dish_ids_by_ingredient_ids(
        self,
        ingredient_ontology_ids: Iterable[str],
    ) -> tuple[str, ...]:
        """Returns dishes connected to at least one supplied ingredient entity."""
        raise NotImplementedError

    @abstractmethod
    def get_dish_ingredient_ids(self, dish_ontology_id: str) -> tuple[str, ...]:
        """Returns ingredient ontology identifiers linked to a dish."""
        raise NotImplementedError

    @abstractmethod
    def get_dish_cuisine_id(self, dish_ontology_id: str) -> str | None:
        """Returns the cuisine ontology identifier linked to a dish."""
        raise NotImplementedError


class CuisineCatalog(ABC):
    """Provides technology-independent access to canonical cuisines."""

    @abstractmethod
    def get_by_id(self, cuisine_id: str) -> Cuisine | None:
        """Returns a cuisine by its stable application identifier."""
        raise NotImplementedError

    @abstractmethod
    def get_by_ontology_id(self, ontology_id: str) -> Cuisine | None:
        """Returns a cuisine by its local OWL entity identifier."""
        raise NotImplementedError

    @abstractmethod
    def list_all(self) -> tuple[Cuisine, ...]:
        """Returns all known cuisines as an immutable collection."""
        raise NotImplementedError


class CuisineTypicalityRepository(ABC):
    """Provides ingredient typicality weights for cuisine classification."""

    @abstractmethod
    def get_weight(self, cuisine_id: str, ingredient_id: str) -> float:
        """Returns a zero-to-one typicality weight for one cuisine and ingredient."""
        raise NotImplementedError

    @abstractmethod
    def get_typical_ingredient_ids(self, cuisine_id: str) -> tuple[str, ...]:
        """Returns ingredient identifiers with positive typicality for a cuisine."""
        raise NotImplementedError


class CuisineClassifier(ABC):
    """Classifies linked ingredients into ranked cultural cuisine categories."""

    @abstractmethod
    def classify(
        self,
        linked_ingredients: Iterable[LinkedIngredient],
    ) -> ClassificationResult:
        """Returns ranked cuisine predictions for linked ingredients."""
        raise NotImplementedError
``

---

## File: `src\cuisine_assistant\domain\recommendation_models.py`

``python
from __future__ import annotations

from dataclasses import dataclass, field

from cuisine_assistant.domain.models import LinkedIngredient, CuisinePrediction


def _require_text(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must not be empty")


def _require_score(value: float) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError("score must be between 0.0 and 1.0")


@dataclass(frozen=True)
class CuisinePreference:
    """Represents an optional cuisine preference explicitly stated by the user."""

    cuisine_id: str
    ontology_id: str
    source_text: str
    match_score: float
    strict: bool = False

    def __post_init__(self) -> None:
        _require_text("cuisine_id", self.cuisine_id)
        _require_text("ontology_id", self.ontology_id)
        _require_text("source_text", self.source_text)
        _require_score(self.match_score)


@dataclass(frozen=True)
class Dish:
    """Represents a canonical dish available for knowledge-based recommendation."""

    dish_id: str
    name: str
    ontology_id: str
    dish_category: str
    cuisine_id: str
    description: str | None = None

    def __post_init__(self) -> None:
        _require_text("dish_id", self.dish_id)
        _require_text("name", self.name)
        _require_text("ontology_id", self.ontology_id)
        _require_text("dish_category", self.dish_category)
        _require_text("cuisine_id", self.cuisine_id)


@dataclass(frozen=True)
class RecommendationRequest:
    """Contains linked ingredients, inferred cuisines, and an optional user preference."""

    linked_ingredients: tuple[LinkedIngredient, ...]
    cuisine_predictions: tuple[CuisinePrediction, ...] = field(default_factory=tuple)
    preferred_cuisine: CuisinePreference | None = None

    @property
    def linked_ingredient_ids(self) -> tuple[str, ...]:
        """Returns unique canonical ingredient identifiers in input order."""
        seen: set[str] = set()
        identifiers: list[str] = []
        for item in self.linked_ingredients:
            if item.ingredient is None:
                continue
            identifier = item.ingredient.ingredient_id
            if identifier not in seen:
                seen.add(identifier)
                identifiers.append(identifier)
        return tuple(identifiers)

    @property
    def linked_ontology_ids(self) -> tuple[str, ...]:
        """Returns unique ingredient ontology identifiers in input order."""
        seen: set[str] = set()
        identifiers: list[str] = []
        for item in self.linked_ingredients:
            if item.ingredient is None:
                continue
            identifier = item.ingredient.ontology_id
            if identifier not in seen:
                seen.add(identifier)
                identifiers.append(identifier)
        return tuple(identifiers)


@dataclass(frozen=True)
class RecommendationEvidence:
    """Explains ingredient and cuisine contributions to one dish recommendation."""

    matched_ingredient_ids: tuple[str, ...]
    missing_ingredient_ids: tuple[str, ...]
    ingredient_match_score: float
    cuisine_match_score: float
    used_explicit_cuisine_preference: bool = False

    def __post_init__(self) -> None:
        _require_score(self.ingredient_match_score)
        _require_score(self.cuisine_match_score)


@dataclass(frozen=True)
class DishRecommendation:
    """Represents one ranked dish recommendation with its scoring evidence."""

    dish: Dish
    score: float
    rank: int
    evidence: RecommendationEvidence

    def __post_init__(self) -> None:
        _require_score(self.score)
        if self.rank < 1:
            raise ValueError("rank must be at least 1")


@dataclass(frozen=True)
class RecommendationResult:
    """Contains ranked dish recommendations and the request used to produce them."""

    request: RecommendationRequest
    recommendations: tuple[DishRecommendation, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        ranks = tuple(item.rank for item in self.recommendations)
        if ranks != tuple(range(1, len(self.recommendations) + 1)):
            raise ValueError("recommendation ranks must be consecutive and start at 1")
        scores = tuple(item.score for item in self.recommendations)
        if scores != tuple(sorted(scores, reverse=True)):
            raise ValueError("recommendations must be ordered by descending score")

    @property
    def best_recommendation(self) -> DishRecommendation | None:
        """Returns the highest-ranked dish recommendation when available."""
        return self.recommendations[0] if self.recommendations else None
``

---

## File: `src\cuisine_assistant\domain\recommendation_ports.py`

``python
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable

from cuisine_assistant.domain.models import Cuisine
from cuisine_assistant.domain.recommendation_models import (
    CuisinePreference,
    Dish,
    RecommendationRequest,
    RecommendationResult,
)


class DishCatalog(ABC):
    """Provides technology-independent access to canonical dishes."""

    @abstractmethod
    def get_by_id(self, dish_id: str) -> Dish | None:
        """Returns a dish by its stable application identifier."""
        raise NotImplementedError

    @abstractmethod
    def get_by_ontology_id(self, ontology_id: str) -> Dish | None:
        """Returns a dish by its local OWL entity identifier."""
        raise NotImplementedError

    @abstractmethod
    def list_all(self) -> tuple[Dish, ...]:
        """Returns all known dishes as an immutable collection."""
        raise NotImplementedError


class DishRecommender(ABC):
    """Produces ranked dish recommendations from a prepared request."""

    @abstractmethod
    def recommend(self, request: RecommendationRequest) -> RecommendationResult:
        """Returns ranked and explained dish recommendations."""
        raise NotImplementedError


class CuisinePreferenceExtractor(ABC):
    """Extracts an optional explicit cuisine preference from English text."""

    @abstractmethod
    def extract(self, text: str) -> CuisinePreference | None:
        """Returns the detected cuisine preference or None when absent."""
        raise NotImplementedError


class CuisinePreferenceCatalog(ABC):
    """Provides canonical cuisines and searchable aliases for preference extraction."""

    @abstractmethod
    def find_by_alias(self, normalized_alias: str) -> Cuisine | None:
        """Returns the cuisine mapped to an exact normalized alias."""
        raise NotImplementedError

    @abstractmethod
    def aliases(self) -> Iterable[str]:
        """Returns all normalized aliases available for phrase matching."""
        raise NotImplementedError
``

---

## File: `src\cuisine_assistant\evaluation\__init__.py`

``python
from .cuisine_classification import (
    ClassificationEvaluation,
    CuisineClassificationEvaluator,
    CuisineClassMetrics,
    LabeledRecipe,
)
from .dataset import JsonClassificationDatasetLoader
from .dish_recommendation import (
    DishRecommendationEvaluator,
    LabeledRecommendationExample,
    RecommendationEvaluation,
)
from .recommendation_dataset import JsonRecommendationDatasetLoader
from .recommendation_report import RecommendationEvaluationFormatter
from .report import ClassificationEvaluationFormatter
from .grounded_qa import (
    GroundedQaEvaluation,
    GroundedQaEvaluator,
    LabeledCuisineQuestion,
)
from .grounded_qa_dataset import (
    JsonGroundedQaDatasetLoader,
)
from .grounded_qa_report import (
    GroundedQaEvaluationFormatter,
)
from .recipe_retrieval import (
    LabeledRecipeSearchExample,
    RecipeRetrievalEvaluation,
    RecipeRetrievalEvaluator,
)
from .recipe_retrieval_dataset import (
    JsonRecipeRetrievalDatasetLoader,
)
from .recipe_retrieval_report import (
    RecipeRetrievalEvaluationFormatter,
)

__all__ = [
    "ClassificationEvaluation",
    "ClassificationEvaluationFormatter",
    "CuisineClassificationEvaluator",
    "CuisineClassMetrics",
    "DishRecommendationEvaluator",
    "JsonClassificationDatasetLoader",
    "JsonRecommendationDatasetLoader",
    "LabeledRecipe",
    "LabeledRecommendationExample",
    "RecommendationEvaluation",
    "RecommendationEvaluationFormatter",
    "GroundedQaEvaluation",
    "GroundedQaEvaluationFormatter",
    "GroundedQaEvaluator",
    "JsonGroundedQaDatasetLoader",
    "LabeledCuisineQuestion",
    "JsonRecipeRetrievalDatasetLoader",
    "LabeledRecipeSearchExample",
    "RecipeRetrievalEvaluation",
    "RecipeRetrievalEvaluationFormatter",
    "RecipeRetrievalEvaluator",
]
``

---

## File: `src\cuisine_assistant\evaluation\cuisine_classification.py`

``python
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class RecipeClassifier(Protocol):
    """Defines the application-level operation required by the evaluator."""

    def execute(self, recipe_text: str):
        """Classifies one English recipe text."""
        ...


@dataclass(frozen=True)
class LabeledRecipe:
    """Represents one manually labeled recipe used for evaluation."""

    recipe_id: str
    text: str
    expected_cuisine_id: str

    def __post_init__(self) -> None:
        if not self.recipe_id.strip():
            raise ValueError("recipe_id must not be empty")
        if not self.text.strip():
            raise ValueError("text must not be empty")
        if not self.expected_cuisine_id.strip():
            raise ValueError("expected_cuisine_id must not be empty")


@dataclass(frozen=True)
class CuisineClassMetrics:
    """Stores precision, recall, and F1 metrics for one cuisine class."""

    cuisine_id: str
    support: int
    precision: float
    recall: float
    f1: float


@dataclass(frozen=True)
class ClassificationEvaluation:
    """Stores aggregate and per-class cuisine-classification measurements."""

    total_examples: int
    evaluated_examples: int
    no_prediction_count: int
    accuracy: float
    top_k_accuracy: float
    macro_precision: float
    macro_recall: float
    macro_f1: float
    per_class: tuple[CuisineClassMetrics, ...]
    confusion_matrix: dict[str, dict[str, int]]


class CuisineClassificationEvaluator:
    """Evaluates a recipe classifier with accuracy, macro F1, and top-k accuracy."""

    NO_PREDICTION = "__no_prediction__"

    def __init__(self, classifier: RecipeClassifier, *, top_k: int = 3) -> None:
        if top_k < 1:
            raise ValueError("top_k must be at least 1")
        self._classifier = classifier
        self._top_k = top_k

    def evaluate(
        self,
        examples: tuple[LabeledRecipe, ...],
    ) -> ClassificationEvaluation:
        if not examples:
            raise ValueError("at least one labeled recipe is required")

        expected_labels = sorted({item.expected_cuisine_id for item in examples})
        matrix = self._empty_matrix(expected_labels)
        correct = 0
        top_k_correct = 0
        no_prediction_count = 0

        for example in examples:
            result = self._classifier.execute(example.text)
            predictions = result.classification.predictions
            predicted_id = (
                predictions[0].cuisine.cuisine_id
                if predictions
                else self.NO_PREDICTION
            )
            if predicted_id not in matrix[example.expected_cuisine_id]:
                for row in matrix.values():
                    row[predicted_id] = 0
            matrix[example.expected_cuisine_id][predicted_id] += 1

            if predicted_id == self.NO_PREDICTION:
                no_prediction_count += 1
            if predicted_id == example.expected_cuisine_id:
                correct += 1
            if example.expected_cuisine_id in {
                prediction.cuisine.cuisine_id
                for prediction in predictions[: self._top_k]
            }:
                top_k_correct += 1

        per_class = tuple(
            self._calculate_class_metrics(cuisine_id, matrix)
            for cuisine_id in expected_labels
        )
        total = len(examples)
        return ClassificationEvaluation(
            total_examples=total,
            evaluated_examples=total - no_prediction_count,
            no_prediction_count=no_prediction_count,
            accuracy=correct / total,
            top_k_accuracy=top_k_correct / total,
            macro_precision=sum(item.precision for item in per_class) / len(per_class),
            macro_recall=sum(item.recall for item in per_class) / len(per_class),
            macro_f1=sum(item.f1 for item in per_class) / len(per_class),
            per_class=per_class,
            confusion_matrix=matrix,
        )

    @classmethod
    def _empty_matrix(cls, labels: list[str]) -> dict[str, dict[str, int]]:
        prediction_labels = labels + [cls.NO_PREDICTION]
        return {
            expected: {predicted: 0 for predicted in prediction_labels}
            for expected in labels
        }

    @staticmethod
    def _calculate_class_metrics(
        cuisine_id: str,
        matrix: dict[str, dict[str, int]],
    ) -> CuisineClassMetrics:
        true_positive = matrix[cuisine_id].get(cuisine_id, 0)
        false_negative = sum(matrix[cuisine_id].values()) - true_positive
        false_positive = sum(
            row.get(cuisine_id, 0)
            for expected, row in matrix.items()
            if expected != cuisine_id
        )
        precision = (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive
            else 0.0
        )
        recall = (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative
            else 0.0
        )
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
        return CuisineClassMetrics(
            cuisine_id=cuisine_id,
            support=sum(matrix[cuisine_id].values()),
            precision=precision,
            recall=recall,
            f1=f1,
        )
``

---

## File: `src\cuisine_assistant\evaluation\dataset.py`

``python
from __future__ import annotations

import json
from pathlib import Path

from cuisine_assistant.evaluation.cuisine_classification import LabeledRecipe


class JsonClassificationDatasetLoader:
    """Loads manually labeled English recipe examples from a JSON file."""

    def load(self, path: str | Path) -> tuple[LabeledRecipe, ...]:
        dataset_path = Path(path)
        if not dataset_path.is_file():
            raise FileNotFoundError(
                f"Classification dataset does not exist: {dataset_path}"
            )
        raw_records = json.loads(dataset_path.read_text(encoding="utf-8"))
        if not isinstance(raw_records, list):
            raise ValueError("Classification dataset root must be a JSON array")
        return tuple(
            self._map_record(record, index)
            for index, record in enumerate(raw_records, start=1)
        )

    @staticmethod
    def _map_record(record, index: int) -> LabeledRecipe:
        if not isinstance(record, dict):
            raise ValueError(f"Dataset record {index} must be an object")
        try:
            return LabeledRecipe(
                recipe_id=str(record["recipe_id"]),
                text=str(record["text"]),
                expected_cuisine_id=str(record["expected_cuisine_id"]),
            )
        except KeyError as error:
            raise ValueError(
                f"Dataset record {index} is missing field: {error.args[0]}"
            ) from error
``

---

## File: `src\cuisine_assistant\evaluation\dish_recommendation.py`

``python
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class DishRecommendationUseCase(Protocol):
    """Defines the application-level recommendation operation required by evaluation."""

    def execute(self, user_text: str):
        """Returns dish recommendations for one English input text."""
        ...


@dataclass(frozen=True)
class LabeledRecommendationExample:
    """Represents one manually labeled dish-recommendation evaluation example."""

    example_id: str
    text: str
    relevant_dish_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.example_id.strip():
            raise ValueError("example_id must not be empty")
        if not self.text.strip():
            raise ValueError("text must not be empty")
        if not self.relevant_dish_ids:
            raise ValueError("relevant_dish_ids must not be empty")


@dataclass(frozen=True)
class RecommendationEvaluation:
    """Stores aggregate retrieval metrics for ranked dish recommendations."""

    total_examples: int
    examples_with_recommendations: int
    top_1_hit_rate: float
    top_3_hit_rate: float
    mean_reciprocal_rank: float
    mean_top_ingredient_match: float


class DishRecommendationEvaluator:
    """Evaluates dish recommendations with top-k hit rate and reciprocal rank."""

    def __init__(
        self,
        recommender: DishRecommendationUseCase,
        *,
        top_k: int = 3,
    ) -> None:
        if top_k < 1:
            raise ValueError("top_k must be at least 1")
        self._recommender = recommender
        self._top_k = top_k

    def evaluate(
        self,
        examples: tuple[LabeledRecommendationExample, ...],
    ) -> RecommendationEvaluation:
        if not examples:
            raise ValueError("at least one recommendation example is required")

        top_1_hits = 0
        top_k_hits = 0
        reciprocal_rank_sum = 0.0
        ingredient_match_sum = 0.0
        examples_with_recommendations = 0

        for example in examples:
            result = self._recommender.execute(example.text)
            recommendations = result.recommendation.recommendations
            relevant = set(example.relevant_dish_ids)
            if recommendations:
                examples_with_recommendations += 1
                ingredient_match_sum += (
                    recommendations[0].evidence.ingredient_match_score
                )

            ranked_ids = tuple(item.dish.dish_id for item in recommendations)
            if ranked_ids and ranked_ids[0] in relevant:
                top_1_hits += 1
            if relevant.intersection(ranked_ids[: self._top_k]):
                top_k_hits += 1

            first_relevant_rank = next(
                (
                    rank
                    for rank, dish_id in enumerate(ranked_ids, start=1)
                    if dish_id in relevant
                ),
                None,
            )
            if first_relevant_rank is not None:
                reciprocal_rank_sum += 1.0 / first_relevant_rank

        total = len(examples)
        mean_match = (
            ingredient_match_sum / examples_with_recommendations
            if examples_with_recommendations
            else 0.0
        )
        return RecommendationEvaluation(
            total_examples=total,
            examples_with_recommendations=examples_with_recommendations,
            top_1_hit_rate=top_1_hits / total,
            top_3_hit_rate=top_k_hits / total,
            mean_reciprocal_rank=reciprocal_rank_sum / total,
            mean_top_ingredient_match=mean_match,
        )
``

---

## File: `src\cuisine_assistant\evaluation\evaluate_extractor.py`

``python
from __future__ import annotations

import json
from pathlib import Path

from cuisine_assistant.domain.ports import IngredientExtractor
from cuisine_assistant.evaluation.metrics import ExtractionMetrics, calculate_metrics


def evaluate_dataset(extractor: IngredientExtractor, dataset_path: Path) -> ExtractionMetrics:
    records = json.loads(dataset_path.read_text(encoding="utf-8"))
    expected_all: set[str] = set()
    predicted_all: set[str] = set()
    for index, record in enumerate(records):
        expected = {f"{index}:{item}" for item in record["expected_ingredient_ids"]}
        predicted = {
            f"{index}:{item.matched_ingredient_id}"
            for item in extractor.extract(record["text"])
            if item.matched_ingredient_id is not None
        }
        expected_all.update(expected)
        predicted_all.update(predicted)
    return calculate_metrics(expected_all, predicted_all)
``

---

## File: `src\cuisine_assistant\evaluation\grounded_qa.py`

``python
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol


class CuisineQuestionAnsweringOperation(Protocol):
    """Defines the grounded question-answer operation required by evaluation."""

    def execute(self, question: str):
        """Returns a grounded question-answer result."""
        ...


@dataclass(frozen=True)
class LabeledCuisineQuestion:
    """Represents one question with expected answerability and recipe evidence."""

    example_id: str
    question: str
    expected_answerable: bool
    relevant_recipe_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.example_id.strip():
            raise ValueError("example_id must not be empty")
        if not self.question.strip():
            raise ValueError("question must not be empty")
        if self.expected_answerable and not self.relevant_recipe_ids:
            raise ValueError(
                "answerable examples require relevant_recipe_ids"
            )


@dataclass(frozen=True)
class GroundedQaEvaluation:
    """Stores aggregate groundedness and citation metrics for cuisine QA."""

    total_examples: int
    answered_examples: int
    correctly_answered_or_abstained: int
    answerability_accuracy: float
    citation_validity: float
    citation_coverage: float
    source_recipe_recall: float
    unsupported_answer_rate: float


class GroundedQaEvaluator:
    """Evaluates answerability, citations, source recall, and unsupported answers."""

    _REFERENCE_PATTERN = re.compile(r"\[([DGS]\d+)\]")

    def __init__(
        self,
        operation: CuisineQuestionAnsweringOperation,
    ) -> None:
        self._operation = operation

    def evaluate(
        self,
        examples: tuple[LabeledCuisineQuestion, ...],
    ) -> GroundedQaEvaluation:
        """Calculates deterministic grounded QA metrics over labeled questions."""
        if not examples:
            raise ValueError("at least one grounded QA example is required")

        answered_examples = 0
        correct_answerability = 0
        valid_citations = 0
        total_citations = 0
        answered_with_citations = 0
        source_recall_sum = 0.0
        unsupported_answers = 0

        for example in examples:
            result = self._operation.execute(example.question)
            answer = result.answer
            answered = not answer.insufficient_evidence
            if answered:
                answered_examples += 1

            if answered == example.expected_answerable:
                correct_answerability += 1

            available_ids = self._available_reference_ids(result.context)
            cited_ids = tuple(
                citation.reference_id for citation in answer.citations
            )
            text_ids = tuple(self._REFERENCE_PATTERN.findall(answer.text))
            all_claimed_ids = tuple(dict.fromkeys((*cited_ids, *text_ids)))
            total_citations += len(all_claimed_ids)
            valid_citations += sum(
                reference_id in available_ids
                for reference_id in all_claimed_ids
            )

            if answered and all_claimed_ids:
                answered_with_citations += 1
            if answered and not all_claimed_ids:
                unsupported_answers += 1
            if answer.insufficient_evidence and answer.citations:
                unsupported_answers += 1

            if example.relevant_recipe_ids:
                expected = set(example.relevant_recipe_ids)
                actual = set(answer.source_recipe_ids)
                source_recall_sum += len(expected.intersection(actual)) / len(
                    expected
                )
            else:
                source_recall_sum += 1.0 if not answer.source_recipe_ids else 0.0

        total = len(examples)
        return GroundedQaEvaluation(
            total_examples=total,
            answered_examples=answered_examples,
            correctly_answered_or_abstained=correct_answerability,
            answerability_accuracy=correct_answerability / total,
            citation_validity=(
                valid_citations / total_citations
                if total_citations
                else 1.0
            ),
            citation_coverage=(
                answered_with_citations / answered_examples
                if answered_examples
                else 1.0
            ),
            source_recipe_recall=source_recall_sum / total,
            unsupported_answer_rate=unsupported_answers / total,
        )

    @staticmethod
    def _available_reference_ids(context) -> set[str]:
        document_ids = {
            f"D{index}"
            for index, _ in enumerate(context.documents, start=1)
        }
        graph_ids = {
            f"G{index}"
            for index, _ in enumerate(context.graph_facts, start=1)
        }
        source_ids = {
            f"S{index}"
            for index, _ in enumerate(context.sources, start=1)
        }
        return document_ids | graph_ids | source_ids
``

---

## File: `src\cuisine_assistant\evaluation\grounded_qa_dataset.py`

``python
from __future__ import annotations

import json
from pathlib import Path

from cuisine_assistant.evaluation.grounded_qa import LabeledCuisineQuestion


class JsonGroundedQaDatasetLoader:
    """Loads labeled grounded cuisine questions from a UTF-8 JSON file."""

    def load(
        self,
        path: str | Path,
    ) -> tuple[LabeledCuisineQuestion, ...]:
        """Returns immutable grounded QA examples."""
        dataset_path = Path(path)
        if not dataset_path.is_file():
            raise FileNotFoundError(
                f"Grounded QA dataset does not exist: {dataset_path}"
            )
        try:
            document = json.loads(
                dataset_path.read_text(encoding="utf-8-sig")
            )
        except json.JSONDecodeError as error:
            raise ValueError("Invalid grounded QA JSON dataset") from error
        if not isinstance(document, list):
            raise ValueError("Grounded QA dataset root must be a JSON array")

        examples = []
        for index, record in enumerate(document, start=1):
            if not isinstance(record, dict):
                raise ValueError(f"Dataset record {index} must be an object")
            try:
                recipe_ids = record.get("relevant_recipe_ids", [])
                if not isinstance(recipe_ids, list):
                    raise ValueError(
                        f"Dataset record {index} relevant_recipe_ids "
                        "must be a list"
                    )
                examples.append(
                    LabeledCuisineQuestion(
                        example_id=str(record["example_id"]),
                        question=str(record["question"]),
                        expected_answerable=bool(
                            record["expected_answerable"]
                        ),
                        relevant_recipe_ids=tuple(
                            str(item) for item in recipe_ids
                        ),
                    )
                )
            except KeyError as error:
                raise ValueError(
                    f"Dataset record {index} is missing field: "
                    f"{error.args[0]}"
                ) from error
        return tuple(examples)
``

---

## File: `src\cuisine_assistant\evaluation\grounded_qa_report.py`

``python
from __future__ import annotations

from cuisine_assistant.evaluation.grounded_qa import GroundedQaEvaluation


class GroundedQaEvaluationFormatter:
    """Formats grounded cuisine question-answer metrics for reporting."""

    def format(self, evaluation: GroundedQaEvaluation) -> str:
        """Returns one stable text report containing all QA metrics."""
        return "\n".join(
            [
                "Grounded cuisine question-answer evaluation",
                f"Examples: {evaluation.total_examples}",
                f"Answered examples: {evaluation.answered_examples}",
                (
                    "Correct answers or abstentions: "
                    f"{evaluation.correctly_answered_or_abstained}"
                ),
                (
                    "Answerability accuracy: "
                    f"{evaluation.answerability_accuracy:.2%}"
                ),
                f"Citation validity: {evaluation.citation_validity:.2%}",
                f"Citation coverage: {evaluation.citation_coverage:.2%}",
                (
                    "Source recipe recall: "
                    f"{evaluation.source_recipe_recall:.2%}"
                ),
                (
                    "Unsupported answer rate: "
                    f"{evaluation.unsupported_answer_rate:.2%}"
                ),
            ]
        )
``

---

## File: `src\cuisine_assistant\evaluation\metrics.py`

``python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExtractionMetrics:
    true_positive: int
    false_positive: int
    false_negative: int
    precision: float
    recall: float
    f1: float


def calculate_metrics(expected: set[str], predicted: set[str]) -> ExtractionMetrics:
    true_positive = len(expected & predicted)
    false_positive = len(predicted - expected)
    false_negative = len(expected - predicted)
    precision = true_positive / (true_positive + false_positive) if predicted else 0.0
    recall = true_positive / (true_positive + false_negative) if expected else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return ExtractionMetrics(
        true_positive=true_positive,
        false_positive=false_positive,
        false_negative=false_negative,
        precision=precision,
        recall=recall,
        f1=f1,
    )
``

---

## File: `src\cuisine_assistant\evaluation\recipe_retrieval.py`

``python
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class RecipeSearchOperation(Protocol):
    """Defines the application recipe-search operation required by evaluation."""

    def execute(self, query_text: str):
        """Returns ranked recipe documents for one English query."""
        ...


@dataclass(frozen=True)
class LabeledRecipeSearchExample:
    """Represents one manually labeled recipe-retrieval query."""

    example_id: str
    query_text: str
    relevant_recipe_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.example_id.strip():
            raise ValueError("example_id must not be empty")
        if not self.query_text.strip():
            raise ValueError("query_text must not be empty")
        if not self.relevant_recipe_ids:
            raise ValueError("relevant_recipe_ids must not be empty")


@dataclass(frozen=True)
class RecipeRetrievalEvaluation:
    """Stores aggregate metrics for ranked recipe-document retrieval."""

    total_examples: int
    examples_with_results: int
    precision_at_1: float
    precision_at_3: float
    recall_at_3: float
    mean_reciprocal_rank: float
    ndcg_at_5: float
    coverage: float


class RecipeRetrievalEvaluator:
    """Evaluates recipe retrieval with precision, recall, MRR, nDCG, and coverage."""

    def __init__(self, search_operation: RecipeSearchOperation) -> None:
        self._search_operation = search_operation

    def evaluate(
        self,
        examples: tuple[LabeledRecipeSearchExample, ...],
    ) -> RecipeRetrievalEvaluation:
        """Calculates standard ranked-retrieval metrics over labeled queries."""
        if not examples:
            raise ValueError("at least one recipe search example is required")

        precision_1_sum = 0.0
        precision_3_sum = 0.0
        recall_3_sum = 0.0
        reciprocal_rank_sum = 0.0
        ndcg_5_sum = 0.0
        examples_with_results = 0

        for example in examples:
            result = self._search_operation.execute(example.query_text)
            ranked_ids = tuple(
                hit.document.recipe_id for hit in result.search.hits
            )
            relevant = set(example.relevant_recipe_ids)
            if ranked_ids:
                examples_with_results += 1

            precision_1_sum += self._precision_at_k(ranked_ids, relevant, 1)
            precision_3_sum += self._precision_at_k(ranked_ids, relevant, 3)
            recall_3_sum += self._recall_at_k(ranked_ids, relevant, 3)
            reciprocal_rank_sum += self._reciprocal_rank(ranked_ids, relevant)
            ndcg_5_sum += self._ndcg_at_k(ranked_ids, relevant, 5)

        total = len(examples)
        return RecipeRetrievalEvaluation(
            total_examples=total,
            examples_with_results=examples_with_results,
            precision_at_1=precision_1_sum / total,
            precision_at_3=precision_3_sum / total,
            recall_at_3=recall_3_sum / total,
            mean_reciprocal_rank=reciprocal_rank_sum / total,
            ndcg_at_5=ndcg_5_sum / total,
            coverage=examples_with_results / total,
        )

    @staticmethod
    def _precision_at_k(
        ranked_ids: tuple[str, ...],
        relevant: set[str],
        k: int,
    ) -> float:
        retrieved = ranked_ids[:k]
        if not retrieved:
            return 0.0
        hits = sum(recipe_id in relevant for recipe_id in retrieved)
        return hits / k

    @staticmethod
    def _recall_at_k(
        ranked_ids: tuple[str, ...],
        relevant: set[str],
        k: int,
    ) -> float:
        hits = sum(recipe_id in relevant for recipe_id in ranked_ids[:k])
        return hits / len(relevant)

    @staticmethod
    def _reciprocal_rank(
        ranked_ids: tuple[str, ...],
        relevant: set[str],
    ) -> float:
        rank = next(
            (
                index
                for index, recipe_id in enumerate(ranked_ids, start=1)
                if recipe_id in relevant
            ),
            None,
        )
        return 1.0 / rank if rank is not None else 0.0

    @staticmethod
    def _ndcg_at_k(
        ranked_ids: tuple[str, ...],
        relevant: set[str],
        k: int,
    ) -> float:
        import math

        dcg = sum(
            1.0 / math.log2(rank + 1)
            for rank, recipe_id in enumerate(ranked_ids[:k], start=1)
            if recipe_id in relevant
        )
        ideal_hits = min(len(relevant), k)
        idcg = sum(
            1.0 / math.log2(rank + 1)
            for rank in range(1, ideal_hits + 1)
        )
        return dcg / idcg if idcg > 0 else 0.0
``

---

## File: `src\cuisine_assistant\evaluation\recipe_retrieval_dataset.py`

``python
from __future__ import annotations

import json
from pathlib import Path

from cuisine_assistant.evaluation.recipe_retrieval import (
    LabeledRecipeSearchExample,
)


class JsonRecipeRetrievalDatasetLoader:
    """Loads manually labeled recipe-search examples from JSON."""

    def load(
        self,
        path: str | Path,
    ) -> tuple[LabeledRecipeSearchExample, ...]:
        """Returns immutable labeled queries from a UTF-8 JSON array."""
        dataset_path = Path(path)
        if not dataset_path.is_file():
            raise FileNotFoundError(
                f"Recipe retrieval dataset does not exist: {dataset_path}"
            )
        try:
            records = json.loads(
                dataset_path.read_text(encoding="utf-8-sig")
            )
        except json.JSONDecodeError as error:
            raise ValueError("Invalid recipe retrieval JSON dataset") from error
        if not isinstance(records, list):
            raise ValueError("Recipe retrieval dataset root must be a JSON array")
        return tuple(
            self._map_record(record, index)
            for index, record in enumerate(records, start=1)
        )

    @staticmethod
    def _map_record(record, index: int) -> LabeledRecipeSearchExample:
        if not isinstance(record, dict):
            raise ValueError(f"Dataset record {index} must be an object")
        try:
            relevant = record["relevant_recipe_ids"]
            if not isinstance(relevant, list):
                raise ValueError(
                    f"Dataset record {index} relevant_recipe_ids must be a list"
                )
            return LabeledRecipeSearchExample(
                example_id=str(record["example_id"]),
                query_text=str(record["query_text"]),
                relevant_recipe_ids=tuple(str(item) for item in relevant),
            )
        except KeyError as error:
            raise ValueError(
                f"Dataset record {index} is missing field: {error.args[0]}"
            ) from error
``

---

## File: `src\cuisine_assistant\evaluation\recipe_retrieval_report.py`

``python
from __future__ import annotations

from cuisine_assistant.evaluation.recipe_retrieval import (
    RecipeRetrievalEvaluation,
)


class RecipeRetrievalEvaluationFormatter:
    """Formats recipe-search metrics as a report-ready text block."""

    def format(self, evaluation: RecipeRetrievalEvaluation) -> str:
        """Returns localized-independent metric labels for project reporting."""
        return "\n".join(
            [
                "Recipe document retrieval evaluation",
                f"Examples: {evaluation.total_examples}",
                f"Examples with results: {evaluation.examples_with_results}",
                f"Precision@1: {evaluation.precision_at_1:.2%}",
                f"Precision@3: {evaluation.precision_at_3:.2%}",
                f"Recall@3: {evaluation.recall_at_3:.2%}",
                (
                    "Mean reciprocal rank: "
                    f"{evaluation.mean_reciprocal_rank:.4f}"
                ),
                f"nDCG@5: {evaluation.ndcg_at_5:.4f}",
                f"Coverage: {evaluation.coverage:.2%}",
            ]
        )
``

---

## File: `src\cuisine_assistant\evaluation\recommendation_dataset.py`

``python
from __future__ import annotations

import json
from pathlib import Path

from cuisine_assistant.evaluation.dish_recommendation import (
    LabeledRecommendationExample,
)


class JsonRecommendationDatasetLoader:
    """Loads manually labeled dish-recommendation examples from JSON."""

    def load(
        self,
        path: str | Path,
    ) -> tuple[LabeledRecommendationExample, ...]:
        dataset_path = Path(path)
        if not dataset_path.is_file():
            raise FileNotFoundError(
                f"Recommendation dataset does not exist: {dataset_path}"
            )
        records = json.loads(dataset_path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError("Recommendation dataset root must be a JSON array")
        return tuple(
            self._map_record(record, index)
            for index, record in enumerate(records, start=1)
        )

    @staticmethod
    def _map_record(record, index: int) -> LabeledRecommendationExample:
        if not isinstance(record, dict):
            raise ValueError(f"Dataset record {index} must be an object")
        try:
            relevant = tuple(str(item) for item in record["relevant_dish_ids"])
            return LabeledRecommendationExample(
                example_id=str(record["example_id"]),
                text=str(record["text"]),
                relevant_dish_ids=relevant,
            )
        except KeyError as error:
            raise ValueError(
                f"Dataset record {index} is missing field: {error.args[0]}"
            ) from error
``

---

## File: `src\cuisine_assistant\evaluation\recommendation_report.py`

``python
from __future__ import annotations

from cuisine_assistant.evaluation.dish_recommendation import (
    RecommendationEvaluation,
)


class RecommendationEvaluationFormatter:
    """Formats dish-recommendation metrics as a report-ready text block."""

    def format(self, evaluation: RecommendationEvaluation) -> str:
        return "\n".join(
            [
                "Dish recommendation evaluation",
                f"Examples: {evaluation.total_examples}",
                (
                    "Examples with recommendations: "
                    f"{evaluation.examples_with_recommendations}"
                ),
                f"Top-1 hit rate: {evaluation.top_1_hit_rate:.2%}",
                f"Top-3 hit rate: {evaluation.top_3_hit_rate:.2%}",
                (
                    "Mean reciprocal rank: "
                    f"{evaluation.mean_reciprocal_rank:.4f}"
                ),
                (
                    "Mean top ingredient match: "
                    f"{evaluation.mean_top_ingredient_match:.2%}"
                ),
            ]
        )
``

---

## File: `src\cuisine_assistant\evaluation\report.py`

``python
from __future__ import annotations

from cuisine_assistant.evaluation.cuisine_classification import (
    ClassificationEvaluation,
)


class ClassificationEvaluationFormatter:
    """Formats classification metrics and a confusion matrix as plain text."""

    def format(self, evaluation: ClassificationEvaluation) -> str:
        lines = [
            "Cuisine classification evaluation",
            f"Examples: {evaluation.total_examples}",
            f"No prediction: {evaluation.no_prediction_count}",
            f"Accuracy: {evaluation.accuracy:.2%}",
            f"Top-k accuracy: {evaluation.top_k_accuracy:.2%}",
            f"Macro precision: {evaluation.macro_precision:.2%}",
            f"Macro recall: {evaluation.macro_recall:.2%}",
            f"Macro F1: {evaluation.macro_f1:.2%}",
            "",
            "Per-class metrics:",
        ]
        for item in evaluation.per_class:
            lines.append(
                f"- {item.cuisine_id}: support={item.support}, "
                f"precision={item.precision:.2%}, recall={item.recall:.2%}, "
                f"F1={item.f1:.2%}"
            )
        lines.extend(["", "Confusion matrix:"])
        labels = sorted(
            {
                predicted
                for row in evaluation.confusion_matrix.values()
                for predicted in row
            }
        )
        lines.append("expected\\predicted," + ",".join(labels))
        for expected, row in sorted(evaluation.confusion_matrix.items()):
            lines.append(
                expected + "," + ",".join(str(row.get(label, 0)) for label in labels)
            )
        return "\n".join(lines)
``

---

## File: `src\cuisine_assistant\importing\__init__.py`

``python
from .bundle_builder import (
    BundleBuildConfiguration,
    ImportedKnowledgeBaseBundleBuilder,
    WorldCuisinesBundleBuilder,
)
from .default_importer import DefaultTextualKnowledgeImporter
from .hugging_face_source import (
    HuggingFaceDatasetServerClient,
    HuggingFaceTextualRecordSource,
)
from .models import (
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
from .ports import (
    TextualKnowledgeImporter,
    TextualRecordMapper,
    TextualRecordSource,
)
from .world_cuisines_mapper import WorldCuisinesRecordMapper

__all__ = [
    "BundleBuildConfiguration",
    "DefaultTextualKnowledgeImporter",
    "HuggingFaceDatasetServerClient",
    "HuggingFaceTextualRecordSource",
    "ImportedCuisine",
    "ImportedDishRecord",
    "ImportedIngredientMention",
    "ImportedKnowledgeBaseBundleBuilder",
    "ImportedPlace",
    "ImportSourceType",
    "TextualImportBatch",
    "TextualImportOptions",
    "TextualImportResult",
    "TextualImportSource",
    "TextualKnowledgeImporter",
    "TextualRecordMapper",
    "TextualRecordSource",
    "WorldCuisinesBundleBuilder",
    "WorldCuisinesRecordMapper",
]
``

---

## File: `src\cuisine_assistant\importing\bundle_builder.py`

``python
from __future__ import annotations

import csv
import json
import shutil
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4
from xml.etree import ElementTree as ET
from cuisine_assistant.domain.models import IngredientCategory
from rdflib import Graph

from cuisine_assistant.importing.models import TextualImportBatch


@dataclass(frozen=True)
class BundleBuildConfiguration:
    """Defines identity and ontology settings for one generated bundle."""

    knowledge_base_id: str
    name: str
    version: str
    ontology_base_iri: str
    destination: Path
    source_name: str
    language: str = "en"

    def __post_init__(self) -> None:
        for field_name in (
            "knowledge_base_id",
            "name",
            "version",
            "ontology_base_iri",
            "source_name",
            "language",
        ):
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(f"{field_name} must not be empty")
        if not self.ontology_base_iri.endswith(("#", "/")):
            raise ValueError("ontology_base_iri must end with '#' or '/'")


class ImportedKnowledgeBaseBundleBuilder:
    """Builds and atomically installs a complete bundle from normalized text records."""

    def build(
        self,
        batch: TextualImportBatch,
        configuration: BundleBuildConfiguration,
    ) -> Path:
        """Generates every CSV, RDF/XML, index, and manifest file as one unit."""
        destination = configuration.destination
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = Path(
            tempfile.mkdtemp(prefix="bundle-build-", dir=destination.parent)
        )
        try:
            normalized = self._collect(batch)
            self._write_csv_files(temporary, normalized, batch)
            triple_count = self._write_rdf(temporary, normalized, configuration)
            self._write_manifest(
                temporary,
                normalized,
                batch,
                configuration,
                triple_count,
            )
            self._validate_complete_bundle(temporary)
            self._install_atomically(temporary, destination)
        except Exception:
            shutil.rmtree(temporary, ignore_errors=True)
            raise
        return destination

    def _collect(self, batch: TextualImportBatch) -> dict:
        dishes: dict[str, dict] = {}
        cuisines: dict[str, object] = {}
        ingredients: dict[str, dict] = {}
        dish_ingredients: set[tuple[str, str]] = set()
        cuisine_ingredient_counts: Counter[tuple[str, str]] = Counter()
        cuisine_dish_counts: Counter[str] = Counter()
        ingredient_aliases: set[tuple[str, str]] = set()
        cuisine_aliases: set[tuple[str, str]] = set()
        used_dish_ontology_ids: set[str] = set()

        for record in batch.records:
            dish_id = record.external_id
            primary_cuisine_id = (
                record.cuisines[0].cuisine_id
                if record.cuisines
                else "uncategorized"
            )
            ontology_id = self._unique_ontology_id(
                value=record.name,
                suffix="Dish",
                stable_identifier=dish_id,
                used_identifiers=used_dish_ontology_ids,
            )
            category = record.categories[0] if record.categories else "Dish"
            dishes[dish_id] = {
                "dish_id": dish_id,
                "name": record.name,
                "dish_category": self._ontology_id(category),
                "cuisine_id": primary_cuisine_id,
                "description": record.description or "",
                "ontology_id": ontology_id,
                "source": batch.source.source_id,
                "source_url": record.source_url or "",
            }

            for cuisine in record.cuisines:
                cuisines.setdefault(cuisine.cuisine_id, cuisine)
                cuisine_dish_counts[cuisine.cuisine_id] += 1
                for alias in cuisine.aliases:
                    cuisine_aliases.add((cuisine.cuisine_id, alias))

            unique_ingredient_ids: set[str] = set()
            for mention in record.ingredients:
                ingredient_id = self._slugify(mention.canonical_text)
                if not ingredient_id:
                    continue
                ingredients.setdefault(
                    ingredient_id,
                    {
                        "ingredient_id": ingredient_id,
                        "canonical_name": mention.canonical_text.replace("_", " "),
                        "ingredient_category": IngredientCategory.OTHER.value,
                        "description": "",
                        "ontology_id": self._ontology_id(mention.canonical_text),
                    },
                )
                ingredient_aliases.add((ingredient_id, mention.surface_text))
                dish_ingredients.add((dish_id, ingredient_id))
                unique_ingredient_ids.add(ingredient_id)

            for cuisine in record.cuisines:
                for ingredient_id in unique_ingredient_ids:
                    cuisine_ingredient_counts[
                        (cuisine.cuisine_id, ingredient_id)
                    ] += 1

        return {
            "dishes": dishes,
            "cuisines": cuisines,
            "ingredients": ingredients,
            "dish_ingredients": dish_ingredients,
            "cuisine_ingredient_counts": cuisine_ingredient_counts,
            "cuisine_dish_counts": cuisine_dish_counts,
            "ingredient_aliases": ingredient_aliases,
            "cuisine_aliases": cuisine_aliases,
        }

    def _write_csv_files(self, root: Path, data: dict, batch: TextualImportBatch) -> None:
        self._write_csv(
            root / "dishes.csv",
            (
                "dish_id", "name", "dish_category", "cuisine_id",
                "description", "ontology_id", "source", "source_url",
            ),
            data["dishes"].values(),
        )
        self._write_csv(
            root / "ingredients.csv",
            (
                "ingredient_id", "canonical_name", "ingredient_category",
                "description", "ontology_id",
            ),
            data["ingredients"].values(),
        )

        cuisine_rows = []
        for cuisine_id, cuisine in data["cuisines"].items():
            cuisine_rows.append(
                {
                    "cuisine_id": cuisine_id,
                    "name": cuisine.name,
                    "cuisine_group": "Cuisine",
                    "origin_place_id": cuisine.origin_place_id or "",
                    "description": "",
                    "ontology_id": cuisine.ontology_id,
                }
            )
        self._write_csv(
            root / "cuisines.csv",
            (
                "cuisine_id", "name", "cuisine_group", "origin_place_id",
                "description", "ontology_id",
            ),
            cuisine_rows,
        )

        ingredient_alias_rows = []
        for index, (ingredient_id, alias) in enumerate(
            sorted(data["ingredient_aliases"]), start=1
        ):
            ingredient_alias_rows.append(
                {
                    "alias_id": f"ingredient_alias_{index}",
                    "ingredient_id": ingredient_id,
                    "alias": alias,
                    "alias_type": "imported",
                    "language": batch.source.language,
                    "match_priority": 80,
                    "verified": "false",
                }
            )
        self._write_csv(
            root / "ingredient_aliases.csv",
            (
                "alias_id", "ingredient_id", "alias", "alias_type",
                "language", "match_priority", "verified",
            ),
            ingredient_alias_rows,
        )

        cuisine_alias_rows = []
        for index, (cuisine_id, alias) in enumerate(
            sorted(data["cuisine_aliases"]), start=1
        ):
            cuisine_alias_rows.append(
                {
                    "alias_id": f"cuisine_alias_{index}",
                    "cuisine_id": cuisine_id,
                    "alias": alias,
                    "alias_type": "imported",
                    "language": batch.source.language,
                    "match_priority": 80,
                    "verified": "false",
                }
            )
        self._write_csv(
            root / "cuisine_aliases.csv",
            (
                "alias_id", "cuisine_id", "alias", "alias_type",
                "language", "match_priority", "verified",
            ),
            cuisine_alias_rows,
        )

        dish_ingredient_rows = [
            {
                "dish_id": dish_id,
                "ingredient_id": ingredient_id,
                "importance": 1.0,
                "is_core": "false",
                "is_optional": "false",
                "preparation": "",
                "quantity_text": "",
                "source": batch.source.source_id,
            }
            for dish_id, ingredient_id in sorted(data["dish_ingredients"])
        ]
        self._write_csv(
            root / "dish_ingredients.csv",
            (
                "dish_id", "ingredient_id", "importance", "is_core",
                "is_optional", "preparation", "quantity_text", "source",
            ),
            dish_ingredient_rows,
        )

        typicality_rows = []
        for (cuisine_id, ingredient_id), count in sorted(
            data["cuisine_ingredient_counts"].items()
        ):
            denominator = data["cuisine_dish_counts"][cuisine_id]
            score = count / denominator if denominator else 0.0
            typicality_rows.append(
                {
                    "cuisine_id": cuisine_id,
                    "ingredient_id": ingredient_id,
                    "typicality_score": f"{score:.6f}",
                    "evidence_count": count,
                    "source": batch.source.source_id,
                }
            )
        self._write_csv(
            root / "cuisine_ingredients.csv",
            (
                "cuisine_id", "ingredient_id", "typicality_score",
                "evidence_count", "source",
            ),
            typicality_rows,
        )

        recipe_rows = []
        for index, record in enumerate(batch.records, start=1):
            dish = data["dishes"][record.external_id]
            recipe_rows.append(
                {
                    "recipe_id": f"imported_recipe_{index}",
                    "dish_id": record.external_id,
                    "title": record.name,
                    "raw_text": record.description or record.name,
                    "ingredient_text": "; ".join(
                        mention.surface_text for mention in record.ingredients
                    ),
                    "instruction_text": "",
                    "cuisine_id": dish["cuisine_id"],
                    "data_split": "imported",
                    "source": batch.source.source_id,
                    "source_url": record.source_url or "",
                    "license": record.source_license or "",
                }
            )
        self._write_csv(
            root / "recipes.csv",
            (
                "recipe_id", "dish_id", "title", "raw_text",
                "ingredient_text", "instruction_text", "cuisine_id",
                "data_split", "source", "source_url", "license",
            ),
            recipe_rows,
        )

        index_rows = []
        for ingredient_id, ingredient in sorted(data["ingredients"].items()):
            index_rows.append(
                {
                    "normalized_term": ingredient["canonical_name"],
                    "entity_type": "ingredient",
                    "entity_id": ingredient_id,
                    "source_text": ingredient["canonical_name"],
                    "priority": 100,
                }
            )
        for ingredient_id, alias in sorted(data["ingredient_aliases"]):
            index_rows.append(
                {
                    "normalized_term": alias.lower(),
                    "entity_type": "ingredient",
                    "entity_id": ingredient_id,
                    "source_text": alias,
                    "priority": 80,
                }
            )
        for dish_id, dish in sorted(data["dishes"].items()):
            index_rows.append(
                {
                    "normalized_term": dish["name"].lower(),
                    "entity_type": "dish",
                    "entity_id": dish_id,
                    "source_text": dish["name"],
                    "priority": 100,
                }
            )
        self._write_csv(
            root / "search_index.csv",
            (
                "normalized_term", "entity_type", "entity_id",
                "source_text", "priority",
            ),
            index_rows,
        )

    def _write_rdf(
        self,
        root: Path,
        data: dict,
        configuration: BundleBuildConfiguration,
    ) -> int:
        rdf = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
        owl = "http://www.w3.org/2002/07/owl#"
        rdfs = "http://www.w3.org/2000/01/rdf-schema#"
        ET.register_namespace("rdf", rdf)
        ET.register_namespace("owl", owl)
        ET.register_namespace("rdfs", rdfs)
        root_element = ET.Element(f"{{{rdf}}}RDF")

        triple_count = 0
        for class_id in ("Dish", "Ingredient", "Cuisine"):
            element = ET.SubElement(root_element, f"{{{owl}}}Class")
            element.set(f"{{{rdf}}}about", configuration.ontology_base_iri + class_id)
            triple_count += 1

        for property_id in ("hasIngredient", "belongsToCuisine"):
            element = ET.SubElement(root_element, f"{{{owl}}}ObjectProperty")
            element.set(f"{{{rdf}}}about", configuration.ontology_base_iri + property_id)
            triple_count += 1

        for cuisine in data["cuisines"].values():
            individual = ET.SubElement(root_element, f"{{{owl}}}NamedIndividual")
            individual.set(
                f"{{{rdf}}}about",
                configuration.ontology_base_iri + cuisine.ontology_id,
            )
            type_element = ET.SubElement(individual, f"{{{rdf}}}type")
            type_element.set(
                f"{{{rdf}}}resource",
                configuration.ontology_base_iri + "Cuisine",
            )
            label = ET.SubElement(individual, f"{{{rdfs}}}label")
            label.text = cuisine.name
            triple_count += 3

        for ingredient in data["ingredients"].values():
            individual = ET.SubElement(root_element, f"{{{owl}}}NamedIndividual")
            individual.set(
                f"{{{rdf}}}about",
                configuration.ontology_base_iri + ingredient["ontology_id"],
            )
            type_element = ET.SubElement(individual, f"{{{rdf}}}type")
            type_element.set(
                f"{{{rdf}}}resource",
                configuration.ontology_base_iri + "Ingredient",
            )
            label = ET.SubElement(individual, f"{{{rdfs}}}label")
            label.text = ingredient["canonical_name"]
            triple_count += 3

        dish_links: dict[str, list[str]] = defaultdict(list)
        for dish_id, ingredient_id in data["dish_ingredients"]:
            dish_links[dish_id].append(ingredient_id)
        for dish in data["dishes"].values():
            individual = ET.SubElement(root_element, f"{{{owl}}}NamedIndividual")
            individual.set(
                f"{{{rdf}}}about",
                configuration.ontology_base_iri + dish["ontology_id"],
            )
            type_element = ET.SubElement(individual, f"{{{rdf}}}type")
            type_element.set(
                f"{{{rdf}}}resource",
                configuration.ontology_base_iri + "Dish",
            )
            label = ET.SubElement(individual, f"{{{rdfs}}}label")
            label.text = dish["name"]
            triple_count += 3
            cuisine = data["cuisines"].get(dish["cuisine_id"])
            if cuisine is not None:
                relation = ET.SubElement(
                    individual,
                    f"{{{configuration.ontology_base_iri}}}belongsToCuisine",
                )
                relation.set(
                    f"{{{rdf}}}resource",
                    configuration.ontology_base_iri + cuisine.ontology_id,
                )
                triple_count += 1
            for ingredient_id in sorted(dish_links[dish["dish_id"]]):
                ingredient = data["ingredients"][ingredient_id]
                relation = ET.SubElement(
                    individual,
                    f"{{{configuration.ontology_base_iri}}}hasIngredient",
                )
                relation.set(
                    f"{{{rdf}}}resource",
                    configuration.ontology_base_iri + ingredient["ontology_id"],
                )
                triple_count += 1

        ontology_path = root / "cuisine.rdf"

        ET.ElementTree(root_element).write(
            ontology_path,
            encoding="utf-8",
            xml_declaration=True,
        )

        generated_graph = Graph()
        generated_graph.parse(
            ontology_path,
            format="xml",
        )

        return len(generated_graph)

    def _write_manifest(
        self,
        root: Path,
        data: dict,
        batch: TextualImportBatch,
        configuration: BundleBuildConfiguration,
        triple_count: int,
    ) -> None:
        document = {
            "knowledge_base_id": configuration.knowledge_base_id,
            "name": configuration.name,
            "version": configuration.version,
            "source": configuration.source_name,
            "language": configuration.language,
            "ontology_base_iri": configuration.ontology_base_iri,
            "created_at": datetime.now(UTC).isoformat(),
            "import": {
                "source_id": batch.source.source_id,
                "dataset_name": batch.source.dataset_name,
                "split": batch.source.split,
                "revision": batch.source.revision,
                "maximum_records": batch.options.maximum_records,
                "imported_records": len(batch.records),
                "skipped_records": batch.skipped_record_count,
                "duplicate_records": batch.duplicate_record_count,
                "images_included": False,
            },
            "counts": {
                "dish_count": len(data["dishes"]),
                "ingredient_count": len(data["ingredients"]),
                "cuisine_count": len(data["cuisines"]),
                "triple_count": triple_count,
            },
            "files": {
                "ontology": "cuisine.rdf",
                "ingredients": "ingredients.csv",
                "ingredient_aliases": "ingredient_aliases.csv",
                "cuisines": "cuisines.csv",
                "cuisine_aliases": "cuisine_aliases.csv",
                "cuisine_ingredients": "cuisine_ingredients.csv",
                "dishes": "dishes.csv",
                "dish_ingredients": "dish_ingredients.csv",
                "recipes": "recipes.csv",
                "search_index": "search_index.csv",
                "manifest": "knowledge_base.json",
            },
        }
        (root / "knowledge_base.json").write_text(
            json.dumps(document, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _write_csv(path: Path, fieldnames: tuple[str, ...], rows) -> None:
        with path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    @staticmethod
    def _validate_complete_bundle(root: Path) -> None:
        required = {
            "knowledge_base.json", "cuisine.rdf", "ingredients.csv",
            "ingredient_aliases.csv", "cuisines.csv", "cuisine_aliases.csv",
            "cuisine_ingredients.csv", "dishes.csv", "dish_ingredients.csv",
            "recipes.csv", "search_index.csv",
        }
        actual = {path.name for path in root.iterdir() if path.is_file()}
        missing = required - actual
        if missing:
            raise ValueError(
                "Generated bundle is incomplete: " + ", ".join(sorted(missing))
            )
        image_suffixes = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"}
        if any(path.suffix.lower() in image_suffixes for path in root.rglob("*")):
            raise ValueError("Generated bundle must not contain image files")

    @staticmethod
    def _install_atomically(temporary: Path, destination: Path) -> None:
        backup = destination.with_name(
            f"{destination.name}.backup-{uuid4().hex}"
        )
        if destination.exists():
            destination.replace(backup)
        try:
            temporary.replace(destination)
        except Exception:
            if backup.exists() and not destination.exists():
                backup.replace(destination)
            raise
        if backup.exists():
            shutil.rmtree(backup, ignore_errors=True)

    @staticmethod
    def _slugify(value: str) -> str:
        import re
        return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    
    @staticmethod
    def _unique_ontology_id(
        value: str,
        suffix: str,
        stable_identifier: str,
        used_identifiers: set[str],
    ) -> str:
        """Returns a stable ontology identifier that is unique in one bundle."""
        base_identifier = (
            ImportedKnowledgeBaseBundleBuilder
            ._ontology_id(value, suffix)
        )

        if base_identifier not in used_identifiers:
            used_identifiers.add(base_identifier)
            return base_identifier

        stable_suffix = (
            ImportedKnowledgeBaseBundleBuilder
            ._ontology_id(stable_identifier)
        )
        candidate = f"{base_identifier}{stable_suffix}"

        numeric_suffix = 2

        while candidate in used_identifiers:
            candidate = (
                f"{base_identifier}"
                f"{stable_suffix}"
                f"{numeric_suffix}"
            )
            numeric_suffix += 1

        used_identifiers.add(candidate)
        return candidate

    @staticmethod
    def _ontology_id(value: str, suffix: str = "") -> str:
        import re
        words = re.findall(r"[a-zA-Z0-9]+", value)
        identifier = "".join(word[:1].upper() + word[1:] for word in words)
        if suffix and not identifier.lower().endswith(suffix.lower()):
            identifier += suffix
        return identifier or suffix


class WorldCuisinesBundleBuilder:
    """Builds the World Cuisines bundle from an already normalized import batch."""

    def __init__(self, builder: ImportedKnowledgeBaseBundleBuilder) -> None:
        self._builder = builder

    def build(
        self,
        batch: TextualImportBatch,
        destination: Path,
        ontology_base_iri: str,
        *,
        version: str = "1.0",
    ) -> Path:
        """Builds the standard world_cuisines bundle with fixed source metadata."""
        return self._builder.build(
            batch,
            BundleBuildConfiguration(
                knowledge_base_id="world_cuisines",
                name="World Cuisines Knowledge Base",
                version=version,
                ontology_base_iri=ontology_base_iri,
                destination=destination,
                source_name="worldcuisines/food-kb",
                language=batch.source.language,
            ),
        )
``

---

## File: `src\cuisine_assistant\importing\default_importer.py`

``python
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from cuisine_assistant.importing.models import (
    ImportedDishRecord,
    TextualImportBatch,
    TextualImportOptions,
    TextualImportSource,
)
from cuisine_assistant.importing.ports import (
    TextualKnowledgeImporter,
    TextualRecordMapper,
    TextualRecordSource,
)


class DefaultTextualKnowledgeImporter(TextualKnowledgeImporter):
    """Imports bounded, deduplicated, image-free records through source and mapper ports."""

    _FORBIDDEN_IMAGE_KEYS = {
        "image",
        "images",
        "image_url",
        "image_urls",
        "image_file",
        "image_files",
        "image_path",
        "image_paths",
        "image_embedding",
        "image_embeddings",
        "thumbnail",
        "thumbnails",
    }

    def __init__(
        self,
        record_source: TextualRecordSource,
        record_mapper: TextualRecordMapper,
    ) -> None:
        self._record_source = record_source
        self._record_mapper = record_mapper

    def import_records(
        self,
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> TextualImportBatch:
        """Reads, sanitizes, maps, deduplicates, and limits external records."""
        imported: list[ImportedDishRecord] = []
        seen_keys: set[str] = set()
        skipped_count = 0
        duplicate_count = 0

        for raw_record in self._record_source.read(source, options):
            if len(imported) >= options.maximum_records:
                break
            if not isinstance(raw_record, Mapping):
                skipped_count += 1
                continue

            sanitized_record = self._remove_image_fields(raw_record)
            try:
                mapped = self._record_mapper.map_record(
                    sanitized_record,
                    source,
                    options,
                )
            except (KeyError, TypeError, ValueError):
                skipped_count += 1
                continue

            if mapped is None:
                skipped_count += 1
                continue

            deduplication_key = self._deduplication_key(mapped)
            if options.deduplicate_records and deduplication_key in seen_keys:
                duplicate_count += 1
                continue

            seen_keys.add(deduplication_key)
            imported.append(mapped)

        return TextualImportBatch(
            source=source,
            options=options,
            records=tuple(imported),
            skipped_record_count=skipped_count,
            duplicate_record_count=duplicate_count,
        )

    @classmethod
    def _remove_image_fields(
        cls,
        value: Mapping[str, Any],
    ) -> dict[str, Any]:
        return {
            key: cls._sanitize_value(child)
            for key, child in value.items()
            if cls._normalize_key(key) not in cls._FORBIDDEN_IMAGE_KEYS
        }

    @classmethod
    def _sanitize_value(cls, value: Any) -> Any:
        if isinstance(value, Mapping):
            return cls._remove_image_fields(value)
        if isinstance(value, list):
            return [cls._sanitize_value(item) for item in value]
        if isinstance(value, tuple):
            return tuple(cls._sanitize_value(item) for item in value)
        return value

    @staticmethod
    def _normalize_key(key: object) -> str:
        return str(key).strip().lower().replace("-", "_")

    @staticmethod
    def _deduplication_key(record: ImportedDishRecord) -> str:
        external_id = record.external_id.strip().lower()
        if external_id:
            return f"id:{external_id}"
        normalized_name = " ".join(record.name.lower().split())
        cuisine_ids = ",".join(
            sorted(cuisine.cuisine_id for cuisine in record.cuisines)
        )
        return f"name:{normalized_name}|cuisines:{cuisine_ids}"
``

---

## File: `src\cuisine_assistant\importing\hugging_face_source.py`

``python
from __future__ import annotations

import json
import os
import time
from collections.abc import Iterable, Mapping
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from cuisine_assistant.importing.models import (
    ImportSourceType,
    TextualImportOptions,
    TextualImportSource,
)
from cuisine_assistant.importing.ports import TextualRecordSource


class HuggingFaceDatasetServerClient:
    """Reads bounded JSON rows from the Hugging Face Dataset Viewer API."""

    BASE_URL = "https://datasets-server.huggingface.co/rows"
    MAXIMUM_PAGE_SIZE = 100

    def __init__(
        self,
        *,
        token: str | None = None,
        timeout_seconds: float = 30.0,
        page_size: int = 100,
        maximum_retries: int = 3,
        retry_base_delay_seconds: float = 1.0,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than zero")
        if not 1 <= page_size <= self.MAXIMUM_PAGE_SIZE:
            raise ValueError("page_size must be between 1 and 100")
        if maximum_retries < 0:
            raise ValueError("maximum_retries must not be negative")
        if retry_base_delay_seconds < 0:
            raise ValueError("retry_base_delay_seconds must not be negative")
        self._token = token or os.environ.get("HF_TOKEN")
        self._timeout_seconds = timeout_seconds
        self._page_size = page_size
        self._maximum_retries = maximum_retries
        self._retry_base_delay_seconds = retry_base_delay_seconds

    def iter_rows(
        self,
        *,
        dataset: str,
        config: str,
        split: str,
        revision: str | None,
        maximum_rows: int,
    ) -> Iterable[Mapping[str, Any]]:
        """Yields row dictionaries without following or downloading image URLs."""
        offset = 0
        yielded = 0
        while yielded < maximum_rows:
            length = min(self._page_size, maximum_rows - yielded)
            document = self._request_page(
                dataset=dataset,
                config=config,
                split=split,
                revision=revision,
                offset=offset,
                length=length,
            )
            rows = document.get("rows")
            if not isinstance(rows, list):
                raise ValueError("Hugging Face rows response is missing a rows list")
            if not rows:
                return

            for item in rows:
                if yielded >= maximum_rows:
                    return
                if not isinstance(item, Mapping):
                    continue
                row = item.get("row")
                if isinstance(row, Mapping):
                    yield dict(row)
                    yielded += 1

            returned_count = len(rows)
            offset += returned_count
            total = document.get("num_rows_total")
            if isinstance(total, int) and offset >= total:
                return
            if returned_count < length:
                return

    def _request_page(
        self,
        *,
        dataset: str,
        config: str,
        split: str,
        revision: str | None,
        offset: int,
        length: int,
    ) -> dict[str, Any]:
        parameters = {
            "dataset": dataset,
            "config": config,
            "split": split,
            "offset": offset,
            "length": length,
        }
        if revision:
            parameters["revision"] = revision
        url = f"{self.BASE_URL}?{urlencode(parameters)}"
        headers = {
            "Accept": "application/json",
            "User-Agent": "CuisineAssistant/0.1 text-only-import",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        request = Request(url, headers=headers, method="GET")

        payload = self._open_with_retry(request)

        try:
            document = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError(
                "Hugging Face Dataset Viewer returned invalid JSON"
            ) from error
        if not isinstance(document, dict):
            raise ValueError("Hugging Face rows response must be a JSON object")
        return document

    def _open_with_retry(self, request: Request) -> bytes:
        """Retries transient Dataset Viewer failures with exponential backoff."""
        retryable_status_codes = {429, 502, 503, 504}
        for attempt in range(self._maximum_retries + 1):
            try:
                with urlopen(
                    request,
                    timeout=self._timeout_seconds,
                ) as response:
                    content_type = response.headers.get_content_type()
                    if content_type != "application/json":
                        raise ValueError(
                            "Hugging Face Dataset Viewer returned non-JSON content"
                        )
                    return response.read()
            except HTTPError as error:
                should_retry = (
                    error.code in retryable_status_codes
                    and attempt < self._maximum_retries
                )
                if not should_retry:
                    raise RuntimeError(
                        "Hugging Face Dataset Viewer request failed with HTTP "
                        f"{error.code}"
                    ) from error
            except URLError as error:
                if attempt >= self._maximum_retries:
                    raise RuntimeError(
                        "Hugging Face Dataset Viewer request failed: "
                        f"{error.reason}"
                    ) from error

            delay = self._retry_base_delay_seconds * (2 ** attempt)
            if delay > 0:
                time.sleep(delay)

        raise RuntimeError(
            "Hugging Face Dataset Viewer request failed after retries"
        )


class HuggingFaceTextualRecordSource(TextualRecordSource):
    """Streams bounded Hugging Face rows for explicit offline text-only builds."""

    def __init__(self, client: HuggingFaceDatasetServerClient) -> None:
        self._client = client

    def read(
        self,
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> Iterable[Mapping[str, Any]]:
        """Returns Dataset Viewer rows without downloading referenced assets."""
        if source.source_type is not ImportSourceType.HUGGING_FACE:
            raise ValueError(
                "HuggingFaceTextualRecordSource requires a Hugging Face source"
            )
        return self._client.iter_rows(
            dataset=source.source_id,
            config=source.dataset_name,
            split=source.split,
            revision=source.revision,
            maximum_rows=options.maximum_records,
        )
``

---

## File: `src\cuisine_assistant\importing\models.py`

``python
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class ImportSourceType(StrEnum):
    """Defines supported external textual knowledge sources."""

    HUGGING_FACE = "hugging_face"
    LOCAL_JSON = "local_json"
    LOCAL_CSV = "local_csv"


@dataclass(frozen=True)
class TextualImportSource:
    """Describes a textual or structured source used to build a knowledge base."""

    source_type: ImportSourceType
    source_id: str
    dataset_name: str
    split: str = "train"
    language: str = "en"
    revision: str | None = None
    license_name: str | None = None

    def __post_init__(self) -> None:
        _require_text("source_id", self.source_id)
        _require_text("dataset_name", self.dataset_name)
        _require_text("split", self.split)
        _require_text("language", self.language)


@dataclass(frozen=True)
class TextualImportOptions:
    """Controls record limits and text-only behavior for one import operation."""

    maximum_records: int = 500
    extract_ingredients_from_description: bool = True
    include_descriptions: bool = True
    include_aliases: bool = True
    deduplicate_records: bool = True
    download_images: bool = False
    process_images: bool = False
    create_image_embeddings: bool = False

    def __post_init__(self) -> None:
        if self.maximum_records < 1:
            raise ValueError("maximum_records must be at least 1")
        if self.download_images:
            raise ValueError("Image download is not allowed")
        if self.process_images:
            raise ValueError("Image processing is not allowed")
        if self.create_image_embeddings:
            raise ValueError("Image embeddings are not allowed")


@dataclass(frozen=True)
class ImportedPlace:
    """Represents a normalized place extracted from an external textual record."""

    place_id: str
    name: str
    place_type: str
    parent_place_id: str | None = None

    def __post_init__(self) -> None:
        _require_text("place_id", self.place_id)
        _require_text("name", self.name)
        _require_text("place_type", self.place_type)


@dataclass(frozen=True)
class ImportedCuisine:
    """Represents a normalized cuisine extracted from an external textual record."""

    cuisine_id: str
    name: str
    ontology_id: str
    aliases: tuple[str, ...] = field(default_factory=tuple)
    origin_place_id: str | None = None

    def __post_init__(self) -> None:
        _require_text("cuisine_id", self.cuisine_id)
        _require_text("name", self.name)
        _require_text("ontology_id", self.ontology_id)


@dataclass(frozen=True)
class ImportedIngredientMention:
    """Represents one normalized ingredient mention derived from textual content."""

    canonical_text: str
    surface_text: str
    confidence: float

    def __post_init__(self) -> None:
        _require_text("canonical_text", self.canonical_text)
        _require_text("surface_text", self.surface_text)
        _require_score("confidence", self.confidence)


@dataclass(frozen=True)
class ImportedDishRecord:
    """Represents one image-free normalized dish record ready for bundle building."""

    external_id: str
    name: str
    description: str | None
    aliases: tuple[str, ...]
    categories: tuple[str, ...]
    cuisines: tuple[ImportedCuisine, ...]
    places: tuple[ImportedPlace, ...]
    ingredients: tuple[ImportedIngredientMention, ...]
    source_url: str | None = None
    source_license: str | None = None

    def __post_init__(self) -> None:
        _require_text("external_id", self.external_id)
        _require_text("name", self.name)
        _reject_image_content(self)


@dataclass(frozen=True)
class TextualImportBatch:
    """Contains normalized text-only records produced by one import operation."""

    source: TextualImportSource
    options: TextualImportOptions
    records: tuple[ImportedDishRecord, ...]
    skipped_record_count: int = 0
    duplicate_record_count: int = 0

    def __post_init__(self) -> None:
        if len(self.records) > self.options.maximum_records:
            raise ValueError("Imported records exceed maximum_records")
        if self.skipped_record_count < 0:
            raise ValueError("skipped_record_count must not be negative")
        if self.duplicate_record_count < 0:
            raise ValueError("duplicate_record_count must not be negative")


@dataclass(frozen=True)
class TextualImportResult:
    """Summarizes a completed textual import before knowledge base generation."""

    batch: TextualImportBatch
    imported_record_count: int
    cuisine_count: int
    place_count: int
    ingredient_mention_count: int

    def __post_init__(self) -> None:
        expected = len(self.batch.records)
        if self.imported_record_count != expected:
            raise ValueError(
                "imported_record_count must match the number of batch records"
            )
        for field_name in (
            "cuisine_count",
            "place_count",
            "ingredient_mention_count",
        ):
            if getattr(self, field_name) < 0:
                raise ValueError(f"{field_name} must not be negative")


def _require_text(field_name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{field_name} must not be empty")


def _require_score(field_name: str, value: float) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{field_name} must be between 0.0 and 1.0")


def _reject_image_content(record: ImportedDishRecord) -> None:
    values = (
        record.description,
        record.source_url,
        *record.aliases,
        *record.categories,
    )
    forbidden_extensions = (
        ".bmp",
        ".gif",
        ".jpeg",
        ".jpg",
        ".png",
        ".svg",
        ".webp",
    )
    for value in values:
        if not value:
            continue
        normalized = value.lower().split("?", 1)[0]
        if normalized.endswith(forbidden_extensions):
            raise ValueError("Image references are not allowed in imported records")
``

---

## File: `src\cuisine_assistant\importing\ports.py`

``python
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from typing import Any

from cuisine_assistant.importing.models import (
    ImportedDishRecord,
    TextualImportBatch,
    TextualImportOptions,
    TextualImportSource,
)


class TextualRecordSource(ABC):
    """Streams raw structured records without retrieving any image content."""

    @abstractmethod
    def read(
        self,
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> Iterable[Mapping[str, Any]]:
        """Yields raw text and metadata records up to the configured limit."""
        raise NotImplementedError


class TextualRecordMapper(ABC):
    """Maps one external structured record into the normalized import model."""

    @abstractmethod
    def map_record(
        self,
        raw_record: Mapping[str, Any],
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> ImportedDishRecord | None:
        """Returns a normalized record or None when the input must be skipped."""
        raise NotImplementedError


class TextualKnowledgeImporter(ABC):
    """Imports bounded text-only records for later knowledge base generation."""

    @abstractmethod
    def import_records(
        self,
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> TextualImportBatch:
        """Returns normalized image-free records from one supported source."""
        raise NotImplementedError
``

---

## File: `src\cuisine_assistant\importing\world_cuisines_mapper.py`

``python
from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from typing import Any

from cuisine_assistant.domain.ports import IngredientExtractor
from cuisine_assistant.importing.models import (
    ImportedCuisine,
    ImportedDishRecord,
    ImportedIngredientMention,
    ImportedPlace,
    TextualImportOptions,
    TextualImportSource,
)
from cuisine_assistant.importing.ports import TextualRecordMapper


class WorldCuisinesRecordMapper(TextualRecordMapper):
    """Maps World Cuisines food-kb rows into normalized image-free dish records."""

    _IMAGE_FIELD_PATTERN = re.compile(
        r"^(image|images|thumbnail)(\d+)?(_url|_license|_file|_path)?$",
        re.IGNORECASE,
    )

    def __init__(
        self,
        ingredient_extractor: IngredientExtractor | None = None,
    ) -> None:
        self._ingredient_extractor = ingredient_extractor

    def map_record(
        self,
        raw_record: Mapping[str, Any],
        source: TextualImportSource,
        options: TextualImportOptions,
    ) -> ImportedDishRecord | None:
        """Maps one food-kb row while ignoring every image-related field."""
        sanitized = {
            key: value
            for key, value in raw_record.items()
            if not self._is_image_field(key)
        }
        name = self._optional_text(sanitized.get("name"))
        if not name:
            return None

        cuisines = self._map_cuisines(sanitized)
        places = self._map_places(sanitized)
        description = (
            self._optional_text(sanitized.get("text_description"))
            if options.include_descriptions
            else None
        )
        aliases = (
            self._map_aliases(sanitized.get("alias"))
            if options.include_aliases
            else ()
        )
        categories = self._unique_texts(
            self._as_texts(sanitized.get("coarse_categories"))
            + self._as_texts(sanitized.get("fine_categories"))
        )
        ingredient_mentions = self._extract_ingredients(
            description,
            options,
        )
        external_id = self._external_id(name, cuisines)

        return ImportedDishRecord(
            external_id=external_id,
            name=name,
            description=description,
            aliases=aliases,
            categories=categories,
            cuisines=cuisines,
            places=places,
            ingredients=ingredient_mentions,
            source_url=(
                "https://huggingface.co/datasets/"
                f"{source.source_id}"
            ),
            source_license=source.license_name,
        )

    def _map_cuisines(
        self,
        record: Mapping[str, Any],
    ) -> tuple[ImportedCuisine, ...]:
        names = self._unique_texts(
            self._as_texts(record.get("cuisines"))
            + self._as_texts(record.get("associated_cuisines"))
        )
        country_ids = tuple(
            self._slugify(name)
            for name in self._as_texts(record.get("countries"))
        )
        origin_place_id = country_ids[0] if country_ids else None
        return tuple(
            ImportedCuisine(
                cuisine_id=self._slugify(name),
                name=self._cuisine_name(name),
                ontology_id=self._ontology_id(name, "Cuisine"),
                aliases=self._cuisine_aliases(name),
                origin_place_id=origin_place_id,
            )
            for name in names
        )

    def _map_places(
        self,
        record: Mapping[str, Any],
    ) -> tuple[ImportedPlace, ...]:
        places: list[ImportedPlace] = []
        seen: set[str] = set()
        parent_id: str | None = None

        regions = [
            self._optional_text(record.get(f"region{index}"))
            for index in range(5, 0, -1)
        ]
        for region in regions:
            if not region:
                continue
            place_id = self._slugify(region)
            if place_id not in seen:
                places.append(
                    ImportedPlace(
                        place_id=place_id,
                        name=region,
                        place_type="Region",
                        parent_place_id=parent_id,
                    )
                )
                seen.add(place_id)
            parent_id = place_id

        for country in self._as_texts(record.get("countries")):
            place_id = self._slugify(country)
            if place_id not in seen:
                places.append(
                    ImportedPlace(
                        place_id=place_id,
                        name=country,
                        place_type="Country",
                        parent_place_id=parent_id,
                    )
                )
                seen.add(place_id)

        for area in self._as_texts(record.get("area")):
            place_id = self._slugify(area)
            if place_id not in seen:
                places.append(
                    ImportedPlace(
                        place_id=place_id,
                        name=area,
                        place_type="Area",
                    )
                )
                seen.add(place_id)
        return tuple(places)

    def _extract_ingredients(
        self,
        description: str | None,
        options: TextualImportOptions,
    ) -> tuple[ImportedIngredientMention, ...]:
        if (
            not description
            or not options.extract_ingredients_from_description
            or self._ingredient_extractor is None
        ):
            return ()

        mentions: list[ImportedIngredientMention] = []
        seen: set[str] = set()
        for extracted in self._ingredient_extractor.extract(description):
            canonical = extracted.matched_ingredient_id or extracted.normalized_text
            canonical = self._slugify(canonical)
            if not canonical or canonical in seen:
                continue
            seen.add(canonical)
            mentions.append(
                ImportedIngredientMention(
                    canonical_text=canonical,
                    surface_text=extracted.surface_form,
                    confidence=extracted.match_score,
                )
            )
        return tuple(mentions)

    @classmethod
    def _map_aliases(cls, value: Any) -> tuple[str, ...]:
        aliases: list[str] = []
        if isinstance(value, str):
            aliases.append(value)
        elif isinstance(value, Mapping):
            aliases.extend(str(key) for key in value if key != "no_alias")
        elif isinstance(value, Iterable):
            for item in value:
                if isinstance(item, str):
                    aliases.append(item)
                elif isinstance(item, Mapping):
                    aliases.extend(
                        str(key) for key in item if key != "no_alias"
                    )
        return cls._unique_texts(aliases)

    @classmethod
    def _as_texts(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            text = cls._optional_text(value)
            return [text] if text else []
        if isinstance(value, Iterable) and not isinstance(value, Mapping):
            result = []
            for item in value:
                text = cls._optional_text(item)
                if text:
                    result.append(text)
            return result
        return []

    @staticmethod
    def _optional_text(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text or text.lower() in {"nan", "none", "null"}:
            return None
        return " ".join(text.split())

    @classmethod
    def _unique_texts(cls, values: Iterable[str]) -> tuple[str, ...]:
        seen: set[str] = set()
        result: list[str] = []
        for value in values:
            text = cls._optional_text(value)
            if not text:
                continue
            key = text.casefold()
            if key not in seen:
                seen.add(key)
                result.append(text)
        return tuple(result)

    @classmethod
    def _external_id(
        cls,
        name: str,
        cuisines: tuple[ImportedCuisine, ...],
    ) -> str:
        cuisine_part = cuisines[0].cuisine_id if cuisines else "uncategorized"
        return f"{cls._slugify(name)}__{cuisine_part}"

    @staticmethod
    def _cuisine_name(name: str) -> str:
        return name if name.lower().endswith("cuisine") else f"{name} cuisine"

    @classmethod
    def _cuisine_aliases(cls, name: str) -> tuple[str, ...]:
        base = name.strip()
        return cls._unique_texts(
            (base, f"{base} food", cls._cuisine_name(base))
        )

    @classmethod
    def _ontology_id(cls, value: str, suffix: str = "") -> str:
        words = re.findall(r"[a-zA-Z0-9]+", cls._ascii(value))
        identifier = "".join(word[:1].upper() + word[1:] for word in words)
        if suffix and not identifier.lower().endswith(suffix.lower()):
            identifier += suffix
        return identifier or suffix

    @classmethod
    def _slugify(cls, value: str) -> str:
        normalized = re.sub(r"[^a-z0-9]+", "_", cls._ascii(value).lower())
        return normalized.strip("_")

    @staticmethod
    def _ascii(value: str) -> str:
        return unicodedata.normalize("NFKD", value).encode(
            "ascii", "ignore"
        ).decode("ascii")

    @classmethod
    def _is_image_field(cls, key: object) -> bool:
        normalized = str(key).strip().lower().replace("-", "_")
        return bool(cls._IMAGE_FIELD_PATTERN.match(normalized))
``

---

## File: `src\cuisine_assistant\knowledge_base\__init__.py`

``python
from .consistency_validator import (
    ConsistencyIssue,
    KnowledgeBaseConsistencyReport,
    KnowledgeBaseConsistencyValidator,
)
from .file_registry import FileKnowledgeBaseRegistry
from .file_validator import FileKnowledgeBaseValidator
from .hybrid_builder import HybridKnowledgeBaseBuilder
from .manifest_loader import JsonKnowledgeBaseManifestLoader
from .models import (
    KnowledgeBaseBundle,
    KnowledgeBaseMetadata,
    KnowledgeBasePaths,
    KnowledgeBaseValidationResult,
)
from .ports import (
    KnowledgeBaseBuilder,
    KnowledgeBaseRegistry,
    KnowledgeBaseValidator,
)

__all__ = [
    "ConsistencyIssue",
    "FileKnowledgeBaseRegistry",
    "FileKnowledgeBaseValidator",
    "HybridKnowledgeBaseBuilder",
    "JsonKnowledgeBaseManifestLoader",
    "KnowledgeBaseBuilder",
    "KnowledgeBaseBundle",
    "KnowledgeBaseConsistencyReport",
    "KnowledgeBaseConsistencyValidator",
    "KnowledgeBaseMetadata",
    "KnowledgeBasePaths",
    "KnowledgeBaseRegistry",
    "KnowledgeBaseValidationResult",
    "KnowledgeBaseValidator",
]
``

---

## File: `src\cuisine_assistant\knowledge_base\consistency_validator.py`

``python
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from rdflib import Graph, URIRef

from cuisine_assistant.knowledge_base.models import KnowledgeBaseBundle


@dataclass(frozen=True)
class ConsistencyIssue:
    """Describes one cross-file knowledge base consistency problem."""

    code: str
    message: str
    file_name: str
    row_number: int | None = None


@dataclass(frozen=True)
class KnowledgeBaseConsistencyReport:
    """Contains cross-file validation issues for one complete knowledge base bundle."""

    knowledge_base_id: str
    issues: tuple[ConsistencyIssue, ...] = field(default_factory=tuple)

    @property
    def is_valid(self) -> bool:
        """Returns whether no consistency issue was detected."""
        return not self.issues


class KnowledgeBaseConsistencyValidator:
    """Validates CSV references, manifest counts, and RDF entity consistency."""

    def validate(
        self,
        bundle: KnowledgeBaseBundle,
    ) -> KnowledgeBaseConsistencyReport:
        """Runs deterministic cross-file checks without modifying the bundle."""
        issues: list[ConsistencyIssue] = []
        paths = bundle.paths

        ingredients = self._read_index(
            paths.ingredients,
            "ingredient_id",
            issues,
        )
        cuisines = self._read_index(
            paths.cuisines,
            "cuisine_id",
            issues,
        )
        dishes = self._read_index(paths.dishes, "dish_id", issues)

        self._validate_foreign_keys(
            paths.ingredient_aliases,
            "ingredient_id",
            set(ingredients),
            issues,
        )
        self._validate_foreign_keys(
            paths.cuisine_aliases,
            "cuisine_id",
            set(cuisines),
            issues,
        )
        self._validate_foreign_keys(
            paths.cuisine_ingredients,
            "cuisine_id",
            set(cuisines),
            issues,
        )
        self._validate_foreign_keys(
            paths.cuisine_ingredients,
            "ingredient_id",
            set(ingredients),
            issues,
        )
        self._validate_foreign_keys(
            paths.dish_ingredients,
            "dish_id",
            set(dishes),
            issues,
        )
        self._validate_foreign_keys(
            paths.dish_ingredients,
            "ingredient_id",
            set(ingredients),
            issues,
        )
        self._validate_foreign_keys(
            paths.recipes,
            "dish_id",
            set(dishes),
            issues,
        )
        self._validate_foreign_keys(
            paths.recipes,
            "cuisine_id",
            set(cuisines),
            issues,
            allow_empty=True,
        )

        for row_number, row in self._read_rows(paths.dishes, issues):
            cuisine_id = (row.get("cuisine_id") or "").strip()
            if cuisine_id and cuisine_id not in cuisines:
                issues.append(
                    ConsistencyIssue(
                        "UNKNOWN_DISH_CUISINE",
                        f"Unknown cuisine_id '{cuisine_id}'",
                        paths.dishes.name,
                        row_number,
                    )
                )

        graph = self._load_graph(paths.ontology, issues)
        if graph is not None:
            self._validate_ontology_entities(
                graph,
                bundle.metadata.ontology_base_iri,
                ingredients,
                cuisines,
                dishes,
                issues,
            )
            self._validate_manifest_counts(
                bundle,
                len(ingredients),
                len(cuisines),
                len(dishes),
                len(graph),
                issues,
            )

        return KnowledgeBaseConsistencyReport(
            bundle.metadata.knowledge_base_id,
            tuple(issues),
        )

    @staticmethod
    def _read_index(
        path: Path,
        key_column: str,
        issues: list[ConsistencyIssue],
    ) -> dict[str, dict[str, str]]:
        index: dict[str, dict[str, str]] = {}
        for row_number, row in KnowledgeBaseConsistencyValidator._read_rows(
            path,
            issues,
        ):
            key = (row.get(key_column) or "").strip()
            if not key:
                issues.append(
                    ConsistencyIssue(
                        "EMPTY_PRIMARY_KEY",
                        f"Empty {key_column}",
                        path.name,
                        row_number,
                    )
                )
                continue
            if key in index:
                issues.append(
                    ConsistencyIssue(
                        "DUPLICATE_PRIMARY_KEY",
                        f"Duplicate {key_column} '{key}'",
                        path.name,
                        row_number,
                    )
                )
                continue
            index[key] = row
        return index

    @staticmethod
    def _read_rows(
        path: Path,
        issues: list[ConsistencyIssue],
    ) -> tuple[tuple[int, dict[str, str]], ...]:
        try:
            with path.open(encoding="utf-8-sig", newline="") as source:
                reader = csv.DictReader(source)
                if reader.fieldnames is None:
                    issues.append(
                        ConsistencyIssue(
                            "MISSING_CSV_HEADER",
                            "CSV file has no header",
                            path.name,
                        )
                    )
                    return ()
                return tuple(
                    (row_number, dict(row))
                    for row_number, row in enumerate(reader, start=2)
                )
        except (OSError, csv.Error) as error:
            issues.append(
                ConsistencyIssue(
                    "CSV_READ_ERROR",
                    str(error),
                    path.name,
                )
            )
            return ()

    @staticmethod
    def _validate_foreign_keys(
        path: Path,
        column: str,
        valid_values: set[str],
        issues: list[ConsistencyIssue],
        *,
        allow_empty: bool = False,
    ) -> None:
        for row_number, row in KnowledgeBaseConsistencyValidator._read_rows(
            path,
            issues,
        ):
            value = (row.get(column) or "").strip()
            if not value and allow_empty:
                continue
            if value not in valid_values:
                issues.append(
                    ConsistencyIssue(
                        "UNKNOWN_FOREIGN_KEY",
                        f"Unknown {column} '{value}'",
                        path.name,
                        row_number,
                    )
                )

    @staticmethod
    def _load_graph(
        path: Path,
        issues: list[ConsistencyIssue],
    ) -> Graph | None:
        graph = Graph()
        try:
            graph.parse(path, format="xml")
        except Exception as error:
            issues.append(
                ConsistencyIssue(
                    "RDF_PARSE_ERROR",
                    str(error),
                    path.name,
                )
            )
            return None
        return graph

    @staticmethod
    def _validate_ontology_entities(
        graph: Graph,
        base_iri: str,
        ingredients: dict[str, dict[str, str]],
        cuisines: dict[str, dict[str, str]],
        dishes: dict[str, dict[str, str]],
        issues: list[ConsistencyIssue],
    ) -> None:
        for file_name, records in (
            ("ingredients.csv", ingredients),
            ("cuisines.csv", cuisines),
            ("dishes.csv", dishes),
        ):
            for identifier, row in records.items():
                ontology_id = (row.get("ontology_id") or "").strip()
                if not ontology_id:
                    issues.append(
                        ConsistencyIssue(
                            "MISSING_ONTOLOGY_ID",
                            f"Missing ontology_id for '{identifier}'",
                            file_name,
                        )
                    )
                    continue
                iri = URIRef(base_iri + ontology_id)
                if not any(graph.triples((iri, None, None))):
                    issues.append(
                        ConsistencyIssue(
                            "MISSING_RDF_ENTITY",
                            f"RDF entity does not exist: {iri}",
                            file_name,
                        )
                    )

    @staticmethod
    def _validate_manifest_counts(
        bundle: KnowledgeBaseBundle,
        ingredient_count: int,
        cuisine_count: int,
        dish_count: int,
        triple_count: int,
        issues: list[ConsistencyIssue],
    ) -> None:
        expected = {
            "ingredient_count": ingredient_count,
            "cuisine_count": cuisine_count,
            "dish_count": dish_count,
            "triple_count": triple_count,
        }
        metadata = bundle.metadata
        for field_name, actual_count in expected.items():
            manifest_count = getattr(metadata, field_name)
            if manifest_count != actual_count:
                issues.append(
                    ConsistencyIssue(
                        "MANIFEST_COUNT_MISMATCH",
                        (
                            f"{field_name} is {manifest_count} in the manifest "
                            f"but {actual_count} in bundle files"
                        ),
                        "knowledge_base.json",
                    )
                )
``

---

## File: `src\cuisine_assistant\knowledge_base\file_registry.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.knowledge_base.manifest_loader import (
    JsonKnowledgeBaseManifestLoader,
)
from cuisine_assistant.knowledge_base.models import KnowledgeBaseBundle
from cuisine_assistant.knowledge_base.ports import (
    KnowledgeBaseRegistry,
    KnowledgeBaseValidator,
)


class FileKnowledgeBaseRegistry(KnowledgeBaseRegistry):
    """Discovers, validates, and resolves local knowledge base bundles."""

    def __init__(
        self,
        knowledge_bases_root: str | Path,
        manifest_loader: JsonKnowledgeBaseManifestLoader,
        validator: KnowledgeBaseValidator,
        *,
        strict: bool = False,
    ) -> None:
        self._root = Path(knowledge_bases_root)
        self._manifest_loader = manifest_loader
        self._validator = validator
        self._strict = strict
        self._bundles = self._discover_bundles()

    def list_available(self) -> tuple[KnowledgeBaseBundle, ...]:
        """Returns valid bundles sorted by display name and stable identifier."""
        return self._bundles

    def get_by_id(self, knowledge_base_id: str) -> KnowledgeBaseBundle | None:
        """Returns one valid bundle by its stable identifier."""
        normalized_id = knowledge_base_id.strip()
        return next(
            (
                bundle
                for bundle in self._bundles
                if bundle.metadata.knowledge_base_id == normalized_id
            ),
            None,
        )

    def refresh(self) -> tuple[KnowledgeBaseBundle, ...]:
        """Rescans the registry root and returns the updated valid bundles."""
        self._bundles = self._discover_bundles()
        return self._bundles

    def _discover_bundles(self) -> tuple[KnowledgeBaseBundle, ...]:
        if not self._root.exists():
            return ()
        if not self._root.is_dir():
            raise NotADirectoryError(
                f"Knowledge base registry root is not a directory: {self._root}"
            )

        bundles: list[KnowledgeBaseBundle] = []
        identifiers: dict[str, Path] = {}
        errors: list[str] = []

        for manifest_path in sorted(
            self._root.glob("*/knowledge_base.json"),
            key=lambda path: path.parent.name.lower(),
        ):
            try:
                bundle = self._manifest_loader.load(manifest_path)
                validation = self._validator.validate(bundle)
                if not validation.is_valid:
                    missing = ", ".join(
                        str(path.relative_to(bundle.paths.root))
                        for path in validation.missing_files
                    )
                    raise ValueError(
                        f"Incomplete knowledge base bundle: {missing}"
                    )

                knowledge_base_id = bundle.metadata.knowledge_base_id
                previous_manifest = identifiers.get(knowledge_base_id)
                if previous_manifest is not None:
                    raise ValueError(
                        "Duplicate knowledge_base_id "
                        f"'{knowledge_base_id}' in {previous_manifest} and "
                        f"{manifest_path}"
                    )
                identifiers[knowledge_base_id] = manifest_path
                bundles.append(bundle)
            except (OSError, ValueError) as error:
                message = f"{manifest_path}: {error}"
                if self._strict:
                    raise ValueError(
                        f"Failed to register knowledge base: {message}"
                    ) from error
                errors.append(message)

        bundles.sort(
            key=lambda bundle: (
                bundle.metadata.name.lower(),
                bundle.metadata.knowledge_base_id,
            )
        )
        return tuple(bundles)
``

---

## File: `src\cuisine_assistant\knowledge_base\file_validator.py`

``python
from __future__ import annotations

from cuisine_assistant.knowledge_base.models import (
    KnowledgeBaseBundle,
    KnowledgeBaseValidationResult,
)
from cuisine_assistant.knowledge_base.ports import KnowledgeBaseValidator


class FileKnowledgeBaseValidator(KnowledgeBaseValidator):
    """Validates that every mandatory knowledge base bundle file exists."""

    def validate(
        self,
        bundle: KnowledgeBaseBundle,
    ) -> KnowledgeBaseValidationResult:
        missing = tuple(
            path
            for path in bundle.paths.required_files()
            if not path.is_file()
        )
        return KnowledgeBaseValidationResult(
            is_valid=not missing,
            missing_files=missing,
        )
``

---

## File: `src\cuisine_assistant\knowledge_base\hybrid_builder.py`

``python
from __future__ import annotations

import csv
import json
import re
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from rdflib import Graph, Namespace, OWL, RDF, RDFS, URIRef

from cuisine_assistant.knowledge_base.models import KnowledgeBaseBundle


class HybridKnowledgeBaseBuilder:
    """Merges curated and imported bundles with curated records taking precedence."""

    _CATALOGS = {
        "ingredients.csv": "ingredient_id",
        "cuisines.csv": "cuisine_id",
        "dishes.csv": "dish_id",
        "recipes.csv": "recipe_id",
    }
    _RELATIONS = (
        "ingredient_aliases.csv",
        "cuisine_aliases.csv",
        "cuisine_ingredients.csv",
        "dish_ingredients.csv",
        "search_index.csv",
    )

    def build(
        self,
        curated: KnowledgeBaseBundle,
        imported: KnowledgeBaseBundle,
        destination: Path,
        *,
        ontology_base_iri: str,
        version: str = "1.0",
    ) -> Path:
        """Builds, validates structurally, and atomically installs a hybrid bundle."""
        if not ontology_base_iri.endswith(("#", "/")):
            raise ValueError("ontology_base_iri must end with '#' or '/'")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix="hybrid-build-", dir=destination.parent))
        try:
            counts = self._merge_csv_files(curated, imported, temporary)
            triple_count = self._generate_rdf(temporary, ontology_base_iri)
            self._write_manifest(
                temporary,
                curated,
                imported,
                ontology_base_iri,
                version,
                counts,
                triple_count,
            )
            self._validate_files(temporary)
            self._install_atomically(temporary, destination)
        except Exception:
            shutil.rmtree(temporary, ignore_errors=True)
            raise
        return destination
    
    @staticmethod
    def _merge_cuisine_ingredient_rows(
        curated_rows: list[dict[str, str]],
        imported_rows: list[dict[str, str]],
    ) -> list[dict[str, str]]:
        """Merges cuisine-ingredient relations with curated records winning conflicts."""
        merged: dict[tuple[str, str], dict[str, str]] = {}

        for row in imported_rows:
            key = (
                row["cuisine_id"].strip(),
                row["ingredient_id"].strip(),
            )
            merged[key] = row

        for row in curated_rows:
            key = (
                row["cuisine_id"].strip(),
                row["ingredient_id"].strip(),
            )
            merged[key] = row

        return [
            merged[key]
            for key in sorted(merged)
        ]

    def _merge_csv_files(self, curated, imported, target: Path) -> dict[str, int]:
        counts: dict[str, int] = {}
        for file_name, key in self._CATALOGS.items():
            curated_rows, curated_fields = self._read_csv(curated.paths.root / file_name)
            imported_rows, imported_fields = self._read_csv(imported.paths.root / file_name)
            merged = {row[key]: row for row in imported_rows if row.get(key)}
            merged.update({row[key]: row for row in curated_rows if row.get(key)})
            fields = self._union_fields(curated_fields, imported_fields)
            self._write_csv(target / file_name, fields, merged.values())
            counts[file_name] = len(merged)

        for file_name in self._RELATIONS:
            curated_rows, curated_fields = self._read_csv(
                curated.paths.root / file_name
            )
            imported_rows, imported_fields = self._read_csv(
                imported.paths.root / file_name
            )
            fields = self._union_fields(
                curated_fields,
                imported_fields,
            )

            if file_name == "cuisine_ingredients.csv":
                merged = self._merge_cuisine_ingredient_rows(
                    curated_rows=curated_rows,
                    imported_rows=imported_rows,
                )
            else:
                merged = []
                seen: set[tuple[str, ...]] = set()

                for row in (*curated_rows, *imported_rows):
                    signature = tuple(
                        (row.get(field) or "").strip()
                        for field in fields
                    )

                    if signature not in seen:
                        seen.add(signature)
                        merged.append(row)

            self._write_csv(
                target / file_name,
                fields,
                merged,
            )
        return counts

    def _generate_rdf(self, root: Path, base_iri: str) -> int:
        graph = Graph()
        namespace = Namespace(base_iri)
        graph.bind("cuisine", namespace)
        for class_name in ("Dish", "Ingredient", "Cuisine"):
            graph.add((namespace[class_name], RDF.type, OWL.Class))
        graph.add((namespace.hasIngredient, RDF.type, OWL.ObjectProperty))
        graph.add((namespace.belongsToCuisine, RDF.type, OWL.ObjectProperty))

        ingredients, _ = self._read_csv(root / "ingredients.csv")
        cuisines, _ = self._read_csv(root / "cuisines.csv")
        dishes, _ = self._read_csv(root / "dishes.csv")
        relations, _ = self._read_csv(root / "dish_ingredients.csv")
        ingredient_by_id = {row["ingredient_id"]: row for row in ingredients}
        cuisine_by_id = {row["cuisine_id"]: row for row in cuisines}
        dish_by_id = {row["dish_id"]: row for row in dishes}

        for row in ingredients:
            subject = namespace[row["ontology_id"]]
            graph.add((subject, RDF.type, namespace.Ingredient))
            graph.add((subject, RDFS.label, self._literal(row.get("canonical_name"))))
        for row in cuisines:
            subject = namespace[row["ontology_id"]]
            graph.add((subject, RDF.type, namespace.Cuisine))
            graph.add((subject, RDFS.label, self._literal(row.get("name"))))
        for row in dishes:
            subject = namespace[row["ontology_id"]]
            graph.add((subject, RDF.type, namespace.Dish))
            graph.add((subject, RDFS.label, self._literal(row.get("name"))))
            cuisine = cuisine_by_id.get(row.get("cuisine_id", ""))
            if cuisine:
                graph.add(
                    (subject, namespace.belongsToCuisine, namespace[cuisine["ontology_id"]])
                )
        for relation in relations:
            dish = dish_by_id.get(relation.get("dish_id", ""))
            ingredient = ingredient_by_id.get(relation.get("ingredient_id", ""))
            if dish and ingredient:
                graph.add(
                    (
                        namespace[dish["ontology_id"]],
                        namespace.hasIngredient,
                        namespace[ingredient["ontology_id"]],
                    )
                )
        graph.serialize(root / "cuisine.rdf", format="xml")
        return len(graph)

    def _write_manifest(
        self, root, curated, imported, base_iri, version, counts, triple_count
    ) -> None:
        document = {
            "knowledge_base_id": "hybrid",
            "name": "Hybrid Cuisine Knowledge Base",
            "version": version,
            "source": f"{curated.metadata.knowledge_base_id}+{imported.metadata.knowledge_base_id}",
            "language": "en",
            "ontology_base_iri": base_iri,
            "created_at": datetime.now(UTC).isoformat(),
            "merge": {
                "curated_bundle": curated.metadata.knowledge_base_id,
                "imported_bundle": imported.metadata.knowledge_base_id,
                "conflict_policy": "curated_wins",
                "images_included": False,
            },
            "counts": {
                "dish_count": counts["dishes.csv"],
                "ingredient_count": counts["ingredients.csv"],
                "cuisine_count": counts["cuisines.csv"],
                "triple_count": triple_count,
            },
            "files": {
                "ontology": "cuisine.rdf",
                "ingredients": "ingredients.csv",
                "ingredient_aliases": "ingredient_aliases.csv",
                "cuisines": "cuisines.csv",
                "cuisine_aliases": "cuisine_aliases.csv",
                "cuisine_ingredients": "cuisine_ingredients.csv",
                "dishes": "dishes.csv",
                "dish_ingredients": "dish_ingredients.csv",
                "recipes": "recipes.csv",
                "search_index": "search_index.csv",
                "manifest": "knowledge_base.json",
            },
        }
        (root / "knowledge_base.json").write_text(
            json.dumps(document, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            return list(reader), list(reader.fieldnames or ())

    @staticmethod
    def _union_fields(first: list[str], second: list[str]) -> list[str]:
        return list(dict.fromkeys((*first, *second)))

    @staticmethod
    def _write_csv(path: Path, fields: list[str], rows) -> None:
        with path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)

    @staticmethod
    def _literal(value: str | None):
        from rdflib import Literal
        return Literal(value or "")

    @staticmethod
    def _validate_files(root: Path) -> None:
        required = {
            "knowledge_base.json", "cuisine.rdf", "ingredients.csv",
            "ingredient_aliases.csv", "cuisines.csv", "cuisine_aliases.csv",
            "cuisine_ingredients.csv", "dishes.csv", "dish_ingredients.csv",
            "recipes.csv", "search_index.csv",
        }
        missing = required - {path.name for path in root.iterdir() if path.is_file()}
        if missing:
            raise ValueError("Hybrid bundle is incomplete: " + ", ".join(sorted(missing)))
        image_suffixes = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"}
        if any(path.suffix.lower() in image_suffixes for path in root.rglob("*")):
            raise ValueError("Images are not allowed in the hybrid bundle")

    @staticmethod
    def _install_atomically(temporary: Path, destination: Path) -> None:
        backup = destination.with_name(f"{destination.name}.backup-{uuid4().hex}")
        if destination.exists():
            destination.replace(backup)
        try:
            temporary.replace(destination)
        except Exception:
            if backup.exists() and not destination.exists():
                backup.replace(destination)
            raise
        if backup.exists():
            shutil.rmtree(backup, ignore_errors=True)
``

---

## File: `src\cuisine_assistant\knowledge_base\manifest_loader.py`

``python
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cuisine_assistant.knowledge_base.models import (
    KnowledgeBaseBundle,
    KnowledgeBaseMetadata,
    KnowledgeBasePaths,
)


class JsonKnowledgeBaseManifestLoader:
    """Loads and validates one knowledge base bundle from its JSON manifest."""

    _REQUIRED_FIELDS = {
        "knowledge_base_id",
        "name",
        "version",
        "source",
        "language",
        "ontology_base_iri",
    }
    _COUNT_FIELDS = {
        "dish_count",
        "ingredient_count",
        "cuisine_count",
        "triple_count",
    }
    _FORBIDDEN_IMAGE_FIELDS = {
        "image",
        "images",
        "image_url",
        "image_urls",
        "image_file",
        "image_files",
        "image_embedding",
        "image_embeddings",
    }

    def load(self, manifest_path: str | Path) -> KnowledgeBaseBundle:
        """Creates a bundle whose root is the manifest parent directory."""
        path = Path(manifest_path)
        if not path.is_file():
            raise FileNotFoundError(
                f"Knowledge base manifest does not exist: {path}"
            )

        try:
            document = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid knowledge base JSON manifest: {path}"
            ) from error

        if not isinstance(document, dict):
            raise ValueError("Knowledge base manifest root must be a JSON object")

        self._reject_image_fields(document)
        self._validate_required_fields(document)
        metadata = self._map_metadata(document)
        paths = self._map_paths(path.parent, document.get("files"))

        if paths.manifest.resolve() != path.resolve():
            raise ValueError(
                "Manifest file mapping must reference the loaded manifest itself"
            )
        return KnowledgeBaseBundle(metadata=metadata, paths=paths)

    def _map_metadata(self, document: dict[str, Any]) -> KnowledgeBaseMetadata:
        counts = document.get("counts", {})
        if counts is None:
            counts = {}
        if not isinstance(counts, dict):
            raise ValueError("counts must be a JSON object")

        return KnowledgeBaseMetadata(
            knowledge_base_id=self._required_text(
                document,
                "knowledge_base_id",
            ),
            name=self._required_text(document, "name"),
            version=self._required_text(document, "version"),
            source=self._required_text(document, "source"),
            language=self._required_text(document, "language"),
            ontology_base_iri=self._required_text(
                document,
                "ontology_base_iri",
            ),
            dish_count=self._non_negative_integer(counts, "dish_count"),
            ingredient_count=self._non_negative_integer(
                counts,
                "ingredient_count",
            ),
            cuisine_count=self._non_negative_integer(
                counts,
                "cuisine_count",
            ),
            triple_count=self._non_negative_integer(
                counts,
                "triple_count",
            ),
        )

    def _map_paths(
        self,
        root: Path,
        file_mapping: Any,
    ) -> KnowledgeBasePaths:
        defaults = KnowledgeBasePaths.from_root(root)
        if file_mapping is None:
            return defaults
        if not isinstance(file_mapping, dict):
            raise ValueError("files must be a JSON object")

        allowed = {
            "ontology",
            "ingredients",
            "ingredient_aliases",
            "cuisines",
            "cuisine_aliases",
            "cuisine_ingredients",
            "dishes",
            "dish_ingredients",
            "recipes",
            "search_index",
            "manifest",
        }
        unknown = set(file_mapping) - allowed
        if unknown:
            names = ", ".join(sorted(unknown))
            raise ValueError(f"Unsupported knowledge base file keys: {names}")

        values = {
            key: self._safe_bundle_path(
                root,
                file_mapping.get(key),
                getattr(defaults, key),
            )
            for key in allowed
        }
        return KnowledgeBasePaths(root=root, **values)

    def _safe_bundle_path(
        self,
        root: Path,
        value: Any,
        default: Path,
    ) -> Path:
        if value is None:
            return default
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Knowledge base file paths must be non-empty strings")

        relative = Path(value)
        if relative.is_absolute():
            raise ValueError("Knowledge base file paths must be relative")
        resolved = (root / relative).resolve()
        bundle_root = root.resolve()
        if resolved != bundle_root and bundle_root not in resolved.parents:
            raise ValueError("Knowledge base file path escapes the bundle root")
        return root / relative

    def _validate_required_fields(self, document: dict[str, Any]) -> None:
        missing = self._REQUIRED_FIELDS - set(document)
        if missing:
            names = ", ".join(sorted(missing))
            raise ValueError(
                f"Knowledge base manifest is missing required fields: {names}"
            )

    def _reject_image_fields(self, value: Any, path: str = "root") -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                normalized_key = key.lower().replace("-", "_")
                if normalized_key in self._FORBIDDEN_IMAGE_FIELDS:
                    raise ValueError(
                        f"Image-related manifest field is not allowed: {path}.{key}"
                    )
                self._reject_image_fields(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                self._reject_image_fields(child, f"{path}[{index}]")

    @staticmethod
    def _required_text(document: dict[str, Any], field_name: str) -> str:
        value = document.get(field_name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string")
        return value.strip()

    @classmethod
    def _non_negative_integer(
        cls,
        counts: dict[str, Any],
        field_name: str,
    ) -> int:
        value = counts.get(field_name, 0)
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{field_name} must be an integer")
        if value < 0:
            raise ValueError(f"{field_name} must not be negative")
        return value
``

---

## File: `src\cuisine_assistant\knowledge_base\models.py`

``python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class KnowledgeBaseMetadata:
    """Describes the identity, source, version, and size of one knowledge base."""

    knowledge_base_id: str
    name: str
    version: str
    source: str
    language: str
    ontology_base_iri: str
    dish_count: int = 0
    ingredient_count: int = 0
    cuisine_count: int = 0
    triple_count: int = 0

    def __post_init__(self) -> None:
        for field_name in (
            "knowledge_base_id",
            "name",
            "version",
            "source",
            "language",
            "ontology_base_iri",
        ):
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(f"{field_name} must not be empty")
        for field_name in (
            "dish_count",
            "ingredient_count",
            "cuisine_count",
            "triple_count",
        ):
            if getattr(self, field_name) < 0:
                raise ValueError(f"{field_name} must not be negative")


@dataclass(frozen=True)
class KnowledgeBasePaths:
    """Contains every file path belonging to one consistent knowledge base bundle."""

    root: Path
    ontology: Path
    ingredients: Path
    ingredient_aliases: Path
    cuisines: Path
    cuisine_aliases: Path
    cuisine_ingredients: Path
    dishes: Path
    dish_ingredients: Path
    recipes: Path
    search_index: Path
    manifest: Path

    @classmethod
    def from_root(cls, root: str | Path) -> "KnowledgeBasePaths":
        """Builds the standard bundle layout from its root directory."""
        bundle_root = Path(root)
        return cls(
            root=bundle_root,
            ontology=bundle_root / "cuisine.rdf",
            ingredients=bundle_root / "ingredients.csv",
            ingredient_aliases=bundle_root / "ingredient_aliases.csv",
            cuisines=bundle_root / "cuisines.csv",
            cuisine_aliases=bundle_root / "cuisine_aliases.csv",
            cuisine_ingredients=bundle_root / "cuisine_ingredients.csv",
            dishes=bundle_root / "dishes.csv",
            dish_ingredients=bundle_root / "dish_ingredients.csv",
            recipes=bundle_root / "recipes.csv",
            search_index=bundle_root / "search_index.csv",
            manifest=bundle_root / "knowledge_base.json",
        )

    def required_files(self) -> tuple[Path, ...]:
        """Returns every mandatory file that must switch with the active bundle."""
        return (
            self.ontology,
            self.ingredients,
            self.ingredient_aliases,
            self.cuisines,
            self.cuisine_aliases,
            self.cuisine_ingredients,
            self.dishes,
            self.dish_ingredients,
            self.recipes,
            self.search_index,
            self.manifest,
        )


@dataclass(frozen=True)
class KnowledgeBaseBundle:
    """Represents one selectable and internally consistent knowledge base bundle."""

    metadata: KnowledgeBaseMetadata
    paths: KnowledgeBasePaths


@dataclass(frozen=True)
class KnowledgeBaseValidationResult:
    """Reports whether a bundle is complete and lists missing mandatory files."""

    is_valid: bool
    missing_files: tuple[Path, ...] = ()
``

---

## File: `src\cuisine_assistant\knowledge_base\ports.py`

``python
from __future__ import annotations

from abc import ABC, abstractmethod

from cuisine_assistant.knowledge_base.models import (
    KnowledgeBaseBundle,
    KnowledgeBaseValidationResult,
)


class KnowledgeBaseRegistry(ABC):
    """Lists and resolves locally available knowledge base bundles."""

    @abstractmethod
    def list_available(self) -> tuple[KnowledgeBaseBundle, ...]:
        """Returns all registered local knowledge base bundles."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, knowledge_base_id: str) -> KnowledgeBaseBundle | None:
        """Returns one registered bundle by its stable identifier."""
        raise NotImplementedError


class KnowledgeBaseValidator(ABC):
    """Validates bundle completeness before it becomes active."""

    @abstractmethod
    def validate(
        self,
        bundle: KnowledgeBaseBundle,
    ) -> KnowledgeBaseValidationResult:
        """Checks that all mandatory files exist and belong to the bundle."""
        raise NotImplementedError


class KnowledgeBaseBuilder(ABC):
    """Builds a local knowledge base bundle from a supported textual data source."""

    @abstractmethod
    def build(self, source: str, target_id: str) -> KnowledgeBaseBundle:
        """Creates and validates a new local bundle without downloading images."""
        raise NotImplementedError
``

---

## File: `src\cuisine_assistant\knowledge_graph\__init__.py`

``python
from .rdflib_repository import RdfLibKnowledgeGraphRepository

__all__ = ["RdfLibKnowledgeGraphRepository"]
``

---

## File: `src\cuisine_assistant\knowledge_graph\rdflib_repository.py`

``python
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from urllib.parse import unquote

from rdflib import Graph, RDF, URIRef

from cuisine_assistant.domain.models import OntologyEntityReference
from cuisine_assistant.domain.ports import KnowledgeGraphRepository


class RdfLibKnowledgeGraphRepository(KnowledgeGraphRepository):
    """Reads cuisine knowledge from an RDF/XML OWL ontology using RDFLib."""

    def __init__(
        self,
        ontology_path: str | Path,
        base_iri: str,
        *,
        rdf_format: str = "xml",
        has_ingredient_property: str = "hasIngredient",
        belongs_to_cuisine_property: str = "belongsToCuisine",
    ) -> None:
        self._ontology_path = Path(ontology_path)
        self._base_iri = self._normalize_base_iri(base_iri)
        self._has_ingredient = self._entity_iri(has_ingredient_property)
        self._belongs_to_cuisine = self._entity_iri(
            belongs_to_cuisine_property
        )
        self._graph = self._load_graph(rdf_format)

    def get_entity_reference(
        self,
        ontology_id: str,
    ) -> OntologyEntityReference | None:
        entity_iri = self._entity_iri(ontology_id)
        if not self._entity_exists(entity_iri):
            return None
        return OntologyEntityReference(
            ontology_id=ontology_id,
            iri=str(entity_iri),
            rdf_types=self.get_entity_types(ontology_id),
            exists_in_knowledge_graph=True,
        )

    def get_entity_types(self, ontology_id: str) -> tuple[str, ...]:
        entity_iri = self._entity_iri(ontology_id)
        type_ids = {
            self._local_id(type_iri)
            for type_iri in self._graph.objects(entity_iri, RDF.type)
            if isinstance(type_iri, URIRef)
        }
        return tuple(sorted(type_ids))

    def find_dish_ids_by_ingredient_ids(
        self,
        ingredient_ontology_ids: Iterable[str],
    ) -> tuple[str, ...]:
        ingredient_iris = {
            self._entity_iri(ontology_id)
            for ontology_id in ingredient_ontology_ids
            if ontology_id and ontology_id.strip()
        }
        if not ingredient_iris:
            return ()

        dish_ids = {
            self._local_id(dish_iri)
            for ingredient_iri in ingredient_iris
            for dish_iri in self._graph.subjects(
                self._has_ingredient,
                ingredient_iri,
            )
            if isinstance(dish_iri, URIRef)
        }
        return tuple(sorted(dish_ids))

    def get_dish_ingredient_ids(
        self,
        dish_ontology_id: str,
    ) -> tuple[str, ...]:
        dish_iri = self._entity_iri(dish_ontology_id)
        ingredient_ids = {
            self._local_id(ingredient_iri)
            for ingredient_iri in self._graph.objects(
                dish_iri,
                self._has_ingredient,
            )
            if isinstance(ingredient_iri, URIRef)
        }
        return tuple(sorted(ingredient_ids))

    def get_dish_cuisine_id(self, dish_ontology_id: str) -> str | None:
        dish_iri = self._entity_iri(dish_ontology_id)
        cuisine_iris = sorted(
            (
                cuisine_iri
                for cuisine_iri in self._graph.objects(
                    dish_iri,
                    self._belongs_to_cuisine,
                )
                if isinstance(cuisine_iri, URIRef)
            ),
            key=str,
        )
        if not cuisine_iris:
            return None
        if len(cuisine_iris) > 1:
            raise ValueError(
                f"Dish has multiple cuisine relations: {dish_ontology_id}"
            )
        return self._local_id(cuisine_iris[0])

    def _load_graph(self, rdf_format: str) -> Graph:
        if not self._ontology_path.is_file():
            raise FileNotFoundError(
                f"Ontology file does not exist: {self._ontology_path}"
            )
        graph = Graph()
        try:
            graph.parse(self._ontology_path, format=rdf_format)
        except Exception as error:
            raise ValueError(
                f"Failed to parse ontology file: {self._ontology_path}"
            ) from error
        return graph

    def _entity_exists(self, entity_iri: URIRef) -> bool:
        return any(self._graph.triples((entity_iri, None, None))) or any(
            self._graph.triples((None, None, entity_iri))
        )

    def _entity_iri(self, ontology_id: str) -> URIRef:
        if not ontology_id or not ontology_id.strip():
            raise ValueError("ontology_id must not be empty")
        if ontology_id.startswith(("http://", "https://", "urn:")):
            return URIRef(ontology_id)
        return URIRef(f"{self._base_iri}{ontology_id.strip()}")

    @staticmethod
    def _normalize_base_iri(base_iri: str) -> str:
        if not base_iri or not base_iri.strip():
            raise ValueError("base_iri must not be empty")
        value = base_iri.strip()
        if not value.endswith(("#", "/")):
            value += "#"
        return value

    @staticmethod
    def _local_id(iri: URIRef) -> str:
        value = str(iri)
        if "#" in value:
            return unquote(value.rsplit("#", 1)[1])
        return unquote(value.rstrip("/").rsplit("/", 1)[-1])
``

---

## File: `src\cuisine_assistant\linking\__init__.py`

``python
from .ingredient_entity_linker import IngredientEntityLinker

__all__ = ["IngredientEntityLinker"]
``

---

## File: `src\cuisine_assistant\linking\ingredient_entity_linker.py`

``python
from __future__ import annotations

from collections.abc import Iterable

from cuisine_assistant.domain.models import (
    ExtractedIngredient,
    LinkedIngredient,
    MatchMethod,
)
from cuisine_assistant.domain.ports import (
    IngredientCatalog,
    KnowledgeGraphRepository,
)


class IngredientEntityLinker:
    """Links extracted ingredient IDs to catalog records and OWL entities."""

    def __init__(
        self,
        ingredient_catalog: IngredientCatalog,
        knowledge_graph: KnowledgeGraphRepository,
    ) -> None:
        self._ingredient_catalog = ingredient_catalog
        self._knowledge_graph = knowledge_graph

    def link(self, extracted: ExtractedIngredient) -> LinkedIngredient:
        if extracted.match_method is MatchMethod.UNMATCHED:
            return LinkedIngredient(
                extracted=extracted,
                ingredient=None,
                ontology_entity=None,
            )

        ingredient_id = extracted.matched_ingredient_id
        if ingredient_id is None:
            raise ValueError(
                "Matched extraction must contain matched_ingredient_id"
            )

        ingredient = self._ingredient_catalog.get_by_id(ingredient_id)
        if ingredient is None:
            raise LookupError(
                f"Ingredient is missing from the catalog: {ingredient_id}"
            )

        ontology_entity = self._knowledge_graph.get_entity_reference(
            ingredient.ontology_id
        )

        return LinkedIngredient(
            extracted=extracted,
            ingredient=ingredient,
            ontology_entity=ontology_entity,
        )

    def link_all(
        self,
        extracted_ingredients: Iterable[ExtractedIngredient],
    ) -> tuple[LinkedIngredient, ...]:
        return tuple(self.link(item) for item in extracted_ingredients)
``

---

## File: `src\cuisine_assistant\main.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.application import SelectKnowledgeBaseUseCase
from cuisine_assistant.bootstrap import (
    ApplicationSettings,
    build_application_container,
)
from cuisine_assistant.cli import (
    ClassificationResultFormatter,
    ConsoleApplication,
    KnowledgeBaseSelector,
    LinkIngredientsResultFormatter,
    RecipeSearchResultFormatter,
    RecommendationResultFormatter,
    GroundedAnswerFormatter
)
from cuisine_assistant.knowledge_base import (
    FileKnowledgeBaseRegistry,
    FileKnowledgeBaseValidator,
    JsonKnowledgeBaseManifestLoader,
)


def main() -> None:
    """Selects a complete knowledge base bundle and starts the CLI."""
    project_root = Path(__file__).resolve().parents[2]
    validator = FileKnowledgeBaseValidator()
    registry = FileKnowledgeBaseRegistry(
        knowledge_bases_root=project_root / "knowledge_bases",
        manifest_loader=JsonKnowledgeBaseManifestLoader(),
        validator=validator,
        strict=False,
    )
    selection_use_case = SelectKnowledgeBaseUseCase(
        registry=registry,
        validator=validator,
    )
    selected = KnowledgeBaseSelector(selection_use_case).select()
    container = build_application_container(
        bundle=selected.bundle,
        settings=ApplicationSettings(),
    )

    ConsoleApplication(
        knowledge_base=container.knowledge_base.metadata,
        link_ingredients=container.link_ingredients,
        classify_recipe=container.classify_recipe,
        recommend_dishes=container.recommend_dishes,
        search_recipes=container.search_recipes,
        ask_cuisine_question=container.ask_cuisine_question,
        link_formatter=LinkIngredientsResultFormatter(),
        classification_formatter=ClassificationResultFormatter(),
        recommendation_formatter=RecommendationResultFormatter(),
        recipe_search_formatter=RecipeSearchResultFormatter(),
        grounded_answer_formatter=GroundedAnswerFormatter(),
    ).run()



if __name__ == "__main__":
    main()
``

---

## File: `src\cuisine_assistant\nlp\__init__.py`

``python
from .alias_extractor import AliasIngredientExtractor
from .composite_extractor import CompositeIngredientExtractor
from .ingredient_line_parser import EnglishIngredientLineParser
from .lexical_cuisine_preference_extractor import (
    LexicalCuisinePreferenceExtractor,
)
from .normalizer import EnglishTextNormalizer
from .spacy_extractor import SpacyPhraseIngredientExtractor
from .structured_extractor import StructuredIngredientExtractor

__all__ = [
    "AliasIngredientExtractor",
    "CompositeIngredientExtractor",
    "EnglishIngredientLineParser",
    "EnglishTextNormalizer",
    "LexicalCuisinePreferenceExtractor",
    "SpacyPhraseIngredientExtractor",
    "StructuredIngredientExtractor",
]
``

---

## File: `src\cuisine_assistant\nlp\alias_extractor.py`

``python
from __future__ import annotations

import re

from cuisine_assistant.domain.models import ExtractedIngredient
from cuisine_assistant.domain.ports import EntitySearch, IngredientExtractor, TextNormalizer


class AliasIngredientExtractor(IngredientExtractor):
    def __init__(self, normalizer: TextNormalizer, search: EntitySearch) -> None:
        self._normalizer = normalizer
        self._search = search
        self._pattern = self._build_pattern(search.known_terms())

    @staticmethod
    def _build_pattern(terms) -> re.Pattern[str]:
        ordered = sorted(set(terms), key=lambda value: (-len(value.split()), -len(value)))
        alternatives = "|".join(re.escape(term) for term in ordered)
        return re.compile(
            rf"(?<![a-z0-9])(?:{alternatives})(?![a-z0-9])",
            re.IGNORECASE,
        ) if alternatives else re.compile(r"(?!x)x")

    def extract(self, recipe_text: str) -> list[ExtractedIngredient]:
        normalized_recipe = self._normalizer.normalize(recipe_text)
        results: list[ExtractedIngredient] = []

        for match in self._pattern.finditer(normalized_recipe):
            surface = match.group(0)
            normalized = self._normalizer.normalize(surface)
            candidates = self._search.find(normalized)
            if not candidates:
                continue
            best = candidates[0]
            results.append(
                ExtractedIngredient(
                    surface_form=surface,
                    normalized_text=normalized,
                    start_char=match.start(),
                    end_char=match.end(),
                    matched_ingredient_id=best.entity_id,
                    match_method=best.method,
                    match_score=best.score,
                    candidate_ids=[candidate.entity_id for candidate in candidates],
                )
            )
        return results
``

---

## File: `src\cuisine_assistant\nlp\composite_extractor.py`

``python
from __future__ import annotations

from cuisine_assistant.domain.models import ExtractedIngredient
from cuisine_assistant.domain.ports import IngredientExtractor


class CompositeIngredientExtractor(IngredientExtractor):
    """Combines extractors without coupling callers to concrete NLP methods."""

    def __init__(self, extractors: list[IngredientExtractor]) -> None:
        self._extractors = list(extractors)

    def extract(self, recipe_text: str) -> list[ExtractedIngredient]:
        best_by_span: dict[tuple[int, int, str], ExtractedIngredient] = {}
        for extractor in self._extractors:
            for item in extractor.extract(recipe_text):
                key = (item.start_char, item.end_char, item.normalized_text)
                previous = best_by_span.get(key)
                if previous is None or item.match_score > previous.match_score:
                    best_by_span[key] = item
        return sorted(best_by_span.values(), key=lambda item: (item.start_char, item.end_char))
``

---

## File: `src\cuisine_assistant\nlp\ingredient_line_parser.py`

``python
from __future__ import annotations

import re

from cuisine_assistant.domain.models import IngredientMention
from cuisine_assistant.domain.ports import IngredientMentionParser, TextNormalizer


class EnglishIngredientLineParser(IngredientMentionParser):
    """Parses structured English ingredient-list lines into clean mentions."""

    _LINE_SPLIT = re.compile(r"[\n;]+")
    _LEADING_BULLET = re.compile(r"^\s*[-*•]\s*")
    _QUANTITY = re.compile(
        r"^\s*(?:\d+\s*\/\s*\d+|\d+(?:[.,]\d+)?|[¼½¾⅓⅔⅛⅜⅝⅞])"
        r"(?:\s*[-–]\s*(?:\d+(?:[.,]\d+)?|\d+\s*\/\s*\d+))?\s*"
    )
    _UNITS = re.compile(
        r"^(?:cups?|tablespoons?|tbsp\.?|teaspoons?|tsp\.?|grams?|g|kilograms?|kg|"
        r"millilit(?:er|re)s?|ml|lit(?:er|re)s?|l|ounces?|oz|pounds?|lb|cloves?|cans?|"
        r"packages?|pinches?|slices?|pieces?|bunch(?:es)?|heads?)\b\.?\s*",
        re.IGNORECASE,
    )
    _LEADING_CONNECTOR = re.compile(r"^(?:of\s+)", re.IGNORECASE)
    _TRAILING_NOTE = re.compile(r"\s*(?:,|\(|\[).*?$")
    _PREPARATION_WORDS = {
        "fresh", "freshly", "chopped", "finely", "roughly", "diced", "sliced",
        "minced", "ground", "crushed", "grated", "peeled", "seeded", "drained",
        "rinsed", "melted", "softened", "divided", "optional", "large", "medium",
        "small", "thinly", "coarsely",
    }

    def __init__(self, normalizer: TextNormalizer) -> None:
        self._normalizer = normalizer

    def parse(self, text: str) -> list[IngredientMention]:
        mentions: list[IngredientMention] = []
        cursor = 0
        for raw_line in self._LINE_SPLIT.split(text):
            if not raw_line.strip():
                cursor += len(raw_line) + 1
                continue
            cleaned = self._clean_line(raw_line)
            if cleaned:
                start = text.find(raw_line, cursor)
                end = start + len(raw_line)
                mentions.append(
                    IngredientMention(
                        surface_form=raw_line.strip(),
                        normalized_text=cleaned,
                        start_char=max(start, 0),
                        end_char=max(end, 0),
                    )
                )
            cursor += len(raw_line) + 1
        return mentions

    def _clean_line(self, line: str) -> str:
        value = self._LEADING_BULLET.sub("", line)
        value = self._QUANTITY.sub("", value)
        value = self._UNITS.sub("", value)
        value = self._LEADING_CONNECTOR.sub("", value)
        value = self._TRAILING_NOTE.sub("", value)
        tokens = self._normalizer.normalize(value).split()
        while tokens and tokens[0] in self._PREPARATION_WORDS:
            tokens.pop(0)
        return " ".join(tokens)
``

---

## File: `src\cuisine_assistant\nlp\lexical_cuisine_preference_extractor.py`

``python
from __future__ import annotations

import re

from cuisine_assistant.domain.recommendation_models import CuisinePreference
from cuisine_assistant.domain.recommendation_ports import (
    CuisinePreferenceCatalog,
    CuisinePreferenceExtractor,
)


class LexicalCuisinePreferenceExtractor(CuisinePreferenceExtractor):
    """Extracts the longest explicit cuisine alias from English user input."""

    _STRICT_PATTERNS = (
        re.compile(r"\bonly\b", re.IGNORECASE),
        re.compile(r"\bstrictly\b", re.IGNORECASE),
        re.compile(r"\bmust be\b", re.IGNORECASE),
        re.compile(r"\bnothing but\b", re.IGNORECASE),
    )

    def __init__(self, catalog: CuisinePreferenceCatalog) -> None:
        self._catalog = catalog
        self._patterns = self._build_patterns(catalog)

    def extract(self, text: str) -> CuisinePreference | None:
        if not text or not text.strip():
            return None

        matches: list[tuple[int, int, str, str]] = []
        for alias, pattern in self._patterns:
            for match in pattern.finditer(text):
                matches.append(
                    (
                        match.end() - match.start(),
                        match.start(),
                        alias,
                        match.group(0),
                    )
                )

        if not matches:
            return None

        matches.sort(key=lambda item: (-item[0], item[1], item[2]))
        _, _, alias, source_text = matches[0]
        cuisine = self._catalog.find_by_alias(alias)
        if cuisine is None:
            return None

        return CuisinePreference(
            cuisine_id=cuisine.cuisine_id,
            ontology_id=cuisine.ontology_id,
            source_text=source_text,
            match_score=1.0,
            strict=self._is_strict_request(text),
        )

    @classmethod
    def _build_patterns(
        cls,
        catalog: CuisinePreferenceCatalog,
    ) -> tuple[tuple[str, re.Pattern[str]], ...]:
        aliases = sorted(
            {cls._normalize(alias) for alias in catalog.aliases()},
            key=lambda value: (-len(value.split()), -len(value), value),
        )
        return tuple(
            (
                alias,
                re.compile(
                    rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])",
                    re.IGNORECASE,
                ),
            )
            for alias in aliases
            if alias
        )

    @classmethod
    def _is_strict_request(cls, text: str) -> bool:
        return any(pattern.search(text) for pattern in cls._STRICT_PATTERNS)

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(value.lower().split())
``

---

## File: `src\cuisine_assistant\nlp\normalizer.py`

``python
from __future__ import annotations

import re

from cuisine_assistant.domain.ports import TextNormalizer


class EnglishTextNormalizer(TextNormalizer):
    def normalize(self, text: str) -> str:
        text = text.lower().replace("’", "'")
        text = re.sub(r"[^a-z0-9\s'-]", " ", text)
        return re.sub(r"\s+", " ", text).strip()
``

---

## File: `src\cuisine_assistant\nlp\spacy_extractor.py`

``python
from __future__ import annotations

from collections.abc import Iterable

import spacy
from spacy.language import Language
from spacy.matcher import PhraseMatcher

from cuisine_assistant.domain.models import ExtractedIngredient
from cuisine_assistant.domain.ports import EntitySearch, IngredientExtractor, TextNormalizer


class SpacyPhraseIngredientExtractor(IngredientExtractor):
    """Uses spaCy tokenization and PhraseMatcher with the search index terms."""

    def __init__(
        self,
        normalizer: TextNormalizer,
        search: EntitySearch,
        nlp: Language | None = None,
    ) -> None:
        self._normalizer = normalizer
        self._search = search
        self._nlp = nlp or spacy.blank("en")
        self._matcher = PhraseMatcher(self._nlp.vocab, attr="LOWER")
        self._add_patterns(search.known_terms())

    def _add_patterns(self, terms: Iterable[str]) -> None:
        patterns = [self._nlp.make_doc(term) for term in sorted(set(terms))]
        if patterns:
            self._matcher.add("INGREDIENT", patterns)

    def extract(self, recipe_text: str) -> list[ExtractedIngredient]:
        doc = self._nlp(recipe_text)
        spans = self._select_non_overlapping_spans(doc)
        results: list[ExtractedIngredient] = []
        for span in spans:
            normalized = self._normalizer.normalize(span.text)
            candidates = self._search.find(normalized)
            if not candidates:
                continue
            best = candidates[0]
            results.append(
                ExtractedIngredient(
                    surface_form=span.text,
                    normalized_text=normalized,
                    start_char=span.start_char,
                    end_char=span.end_char,
                    matched_ingredient_id=best.entity_id,
                    match_method=best.method,
                    match_score=best.score,
                    candidate_ids=tuple(candidate.entity_id for candidate in candidates),
                )
            )
        return sorted(results, key=lambda item: item.start_char)

    def _select_non_overlapping_spans(self, doc):
        spans = [doc[start:end] for _, start, end in self._matcher(doc)]
        spans.sort(key=lambda span: (-(span.end_char - span.start_char), span.start_char))
        selected = []
        occupied: list[tuple[int, int]] = []
        for span in spans:
            interval = (span.start_char, span.end_char)
            if any(interval[0] < end and interval[1] > start for start, end in occupied):
                continue
            selected.append(span)
            occupied.append(interval)
        return selected
``

---

## File: `src\cuisine_assistant\nlp\structured_extractor.py`

``python
from __future__ import annotations

from cuisine_assistant.domain.models import ExtractedIngredient, MatchMethod
from cuisine_assistant.domain.ports import (
    EntitySearch,
    IngredientExtractor,
    IngredientMentionParser,
)


class StructuredIngredientExtractor(IngredientExtractor):
    """Extracts and links ingredients from structured ingredient-list lines."""

    def __init__(
        self,
        parser: IngredientMentionParser,
        search: EntitySearch,
    ) -> None:
        self._parser = parser
        self._search = search

    def extract(self, recipe_text: str) -> list[ExtractedIngredient]:
        results: list[ExtractedIngredient] = []
        for mention in self._parser.parse(recipe_text):
            candidates = self._search.find(mention.normalized_text)
            best = candidates[0] if candidates else None
            results.append(
                ExtractedIngredient(
                    surface_form=mention.surface_form,
                    normalized_text=mention.normalized_text,
                    start_char=mention.start_char,
                    end_char=mention.end_char,
                    matched_ingredient_id=(best.entity_id if best else None),
                    match_method=(
                        best.method if best else MatchMethod.UNMATCHED
                    ),
                    match_score=best.score if best else 0.0,
                    candidate_ids=tuple(
                        candidate.entity_id for candidate in candidates
                    ),
                )
            )
        return results
``

---

## File: `src\cuisine_assistant\qa_bootstrap.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.application import AskCuisineQuestionUseCase
from cuisine_assistant.knowledge_base.models import KnowledgeBaseBundle
from cuisine_assistant.rag import (
    RagContextBuilder,
    RdfLibRagFactProvider,
    TemplateGroundedAnswerGenerator,
)


@dataclass(frozen=True)
class QuestionAnswerSettings:
    """Defines bounded RAG context and deterministic answer-generation limits."""

    maximum_rag_documents: int = 3
    maximum_rag_graph_facts: int = 20
    maximum_rag_excerpt_characters: int = 700
    maximum_answer_graph_facts: int = 4

    def __post_init__(self) -> None:
        for field_name in (
            "maximum_rag_documents",
            "maximum_rag_graph_facts",
            "maximum_answer_graph_facts",
        ):
            if getattr(self, field_name) < 1:
                raise ValueError(f"{field_name} must be at least 1")
        if self.maximum_rag_excerpt_characters < 50:
            raise ValueError(
                "maximum_rag_excerpt_characters must be at least 50"
            )


class QuestionAnswerUseCaseFactory:
    """Builds question answering from the selected bundle and recipe search."""

    def create(
        self,
        bundle: KnowledgeBaseBundle,
        search_recipes,
        settings: QuestionAnswerSettings,
    ) -> AskCuisineQuestionUseCase:
        """Creates bundle-scoped grounding and deterministic answer generation."""
        fact_provider = RdfLibRagFactProvider(
            ontology_path=bundle.paths.ontology,
            dishes_csv=bundle.paths.dishes,
            ontology_base_iri=bundle.metadata.ontology_base_iri,
        )
        context_builder = RagContextBuilder(
            fact_provider=fact_provider,
            maximum_documents=settings.maximum_rag_documents,
            maximum_graph_facts=settings.maximum_rag_graph_facts,
            maximum_excerpt_characters=(
                settings.maximum_rag_excerpt_characters
            ),
        )
        answer_generator = TemplateGroundedAnswerGenerator(
            maximum_graph_facts=settings.maximum_answer_graph_facts,
        )
        return AskCuisineQuestionUseCase(
            search_recipes=search_recipes,
            context_builder=context_builder,
            answer_generator=answer_generator,
        )
``

---

## File: `src\cuisine_assistant\rag\__init__.py`

``python
from .answer_models import (
    GroundedAnswer,
    GroundedCitation,
)
from .answer_ports import GroundedAnswerGenerator
from .context_builder import RagContextBuilder
from .models import (
    RagContext,
    RagDocumentEvidence,
    RagGraphFact,
    RagSourceReference,
)
from .ports import RagKnowledgeGraphFactProvider
from .rdflib_fact_provider import RdfLibRagFactProvider
from .template_answer_generator import (
    TemplateGroundedAnswerGenerator,
)

__all__ = [
    "GroundedAnswer",
    "GroundedAnswerGenerator",
    "GroundedCitation",
    "RagContext",
    "RagContextBuilder",
    "RagDocumentEvidence",
    "RagGraphFact",
    "RagKnowledgeGraphFactProvider",
    "RagSourceReference",
    "RdfLibRagFactProvider",
    "TemplateGroundedAnswerGenerator",
]
``

---

## File: `src\cuisine_assistant\rag\answer_models.py`

``python
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class GroundedCitation:
    """Identifies one document or graph fact supporting a generated statement."""

    reference_id: str
    reference_type: str
    description: str

    def __post_init__(self) -> None:
        if not self.reference_id or not self.reference_id.strip():
            raise ValueError("reference_id must not be empty")
        if self.reference_type not in {"document", "graph_fact", "source"}:
            raise ValueError(
                "reference_type must be document, graph_fact, or source"
            )
        if not self.description or not self.description.strip():
            raise ValueError("description must not be empty")


@dataclass(frozen=True)
class GroundedAnswer:
    """Contains a context-grounded answer and its explicit evidence references."""

    text: str
    citations: tuple[GroundedCitation, ...] = field(default_factory=tuple)
    source_recipe_ids: tuple[str, ...] = field(default_factory=tuple)
    insufficient_evidence: bool = False

    def __post_init__(self) -> None:
        if not self.text or not self.text.strip():
            raise ValueError("text must not be empty")
        citation_ids = tuple(citation.reference_id for citation in self.citations)
        if len(citation_ids) != len(set(citation_ids)):
            raise ValueError("citation reference IDs must be unique")
        if self.insufficient_evidence and self.citations:
            raise ValueError(
                "insufficient-evidence answers must not contain citations"
            )
``

---

## File: `src\cuisine_assistant\rag\answer_ports.py`

``python
from __future__ import annotations

from abc import ABC, abstractmethod

from cuisine_assistant.rag.answer_models import GroundedAnswer
from cuisine_assistant.rag.models import RagContext


class GroundedAnswerGenerator(ABC):
    """Generates an answer using only evidence supplied in a RAG context."""

    @abstractmethod
    def generate(self, context: RagContext) -> GroundedAnswer:
        """Returns a grounded answer with explicit evidence references."""
        raise NotImplementedError
``

---

## File: `src\cuisine_assistant\rag\context_builder.py`

``python
from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cuisine_assistant.rag.models import (
    RagContext,
    RagDocumentEvidence,
    RagSourceReference,
)
from cuisine_assistant.rag.ports import (
    RagKnowledgeGraphFactProvider,
)

if TYPE_CHECKING:
    from cuisine_assistant.application.search_recipes import (
        SearchRecipesResult,
    )


class RagContextBuilder:
    """Builds bounded grounded context from recipe retrieval and RDF facts."""

    def __init__(
        self,
        fact_provider: RagKnowledgeGraphFactProvider,
        *,
        maximum_documents: int = 3,
        maximum_graph_facts: int = 20,
        maximum_excerpt_characters: int = 700,
    ) -> None:
        if maximum_documents < 1:
            raise ValueError("maximum_documents must be at least 1")
        if maximum_graph_facts < 1:
            raise ValueError("maximum_graph_facts must be at least 1")
        if maximum_excerpt_characters < 50:
            raise ValueError(
                "maximum_excerpt_characters must be at least 50"
            )
        self._fact_provider = fact_provider
        self._maximum_documents = maximum_documents
        self._maximum_graph_facts = maximum_graph_facts
        self._maximum_excerpt_characters = maximum_excerpt_characters

    def build(self, result: SearchRecipesResult) -> RagContext:
        """Converts top retrieval hits and linked entities into prompt context."""
        selected_hits = result.search.hits[: self._maximum_documents]
        documents = tuple(
            RagDocumentEvidence(
                recipe_id=hit.document.recipe_id,
                title=hit.document.title,
                excerpt=self._excerpt(hit.document.searchable_text),
                ingredients=self._ingredients(
                    hit.document.ingredient_text
                ),
                cuisine_id=hit.document.cuisine_id,
                retrieval_score=hit.score,
            )
            for hit in selected_hits
        )
        sources = tuple(
            RagSourceReference(
                recipe_id=hit.document.recipe_id,
                dish_id=hit.document.dish_id,
                title=hit.document.title,
                source=hit.document.source,
                source_url=hit.document.source_url,
                license_name=hit.document.license_name,
                retrieval_score=hit.score,
            )
            for hit in selected_hits
        )
        graph_facts = self._fact_provider.facts_for_dishes(
            tuple(hit.document.dish_id for hit in selected_hits),
            self._maximum_graph_facts,
        )
        linked_ingredient_ids = tuple(
            dict.fromkeys(
                linked.ingredient.ingredient_id
                for linked in result.linking.linked_ingredients
                if linked.ingredient is not None
            )
        )
        cuisine_id = (
            result.cuisine_preference.cuisine_id
            if result.cuisine_preference is not None
            else None
        )
        return RagContext(
            question=result.query_text,
            documents=documents,
            graph_facts=graph_facts,
            sources=sources,
            linked_ingredient_ids=linked_ingredient_ids,
            cuisine_id=cuisine_id,
        )

    def _excerpt(self, text: str) -> str:
        normalized = " ".join(text.split())
        if len(normalized) <= self._maximum_excerpt_characters:
            return normalized
        shortened = normalized[: self._maximum_excerpt_characters + 1]
        boundary = shortened.rfind(" ")
        if boundary >= self._maximum_excerpt_characters // 2:
            shortened = shortened[:boundary]
        return shortened.rstrip(" ,.;:") + "..."

    @staticmethod
    def _ingredients(text: str) -> tuple[str, ...]:
        values = re.split(r"[;,|]", text)
        return tuple(
            dict.fromkeys(
                value.strip()
                for value in values
                if value.strip()
            )
        )
``

---

## File: `src\cuisine_assistant\rag\models.py`

``python
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RagSourceReference:
    """Identifies one recipe document used as grounded RAG evidence."""

    recipe_id: str
    dish_id: str
    title: str
    source: str
    source_url: str | None
    license_name: str | None
    retrieval_score: float

    def __post_init__(self) -> None:
        for field_name in ("recipe_id", "dish_id", "title", "source"):
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(f"{field_name} must not be empty")
        if not 0.0 <= self.retrieval_score <= 1.0:
            raise ValueError("retrieval_score must be between 0.0 and 1.0")


@dataclass(frozen=True)
class RagGraphFact:
    """Represents one human-readable fact grounded in the active RDF graph."""

    subject_id: str
    predicate: str
    object_value: str
    source_iri: str

    def __post_init__(self) -> None:
        for field_name in (
            "subject_id",
            "predicate",
            "object_value",
            "source_iri",
        ):
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(f"{field_name} must not be empty")


@dataclass(frozen=True)
class RagDocumentEvidence:
    """Contains one retrieved recipe excerpt prepared for grounded generation."""

    recipe_id: str
    title: str
    excerpt: str
    ingredients: tuple[str, ...]
    cuisine_id: str | None
    retrieval_score: float

    def __post_init__(self) -> None:
        if not self.recipe_id.strip():
            raise ValueError("recipe_id must not be empty")
        if not self.title.strip():
            raise ValueError("title must not be empty")
        if not self.excerpt.strip():
            raise ValueError("excerpt must not be empty")
        if not 0.0 <= self.retrieval_score <= 1.0:
            raise ValueError("retrieval_score must be between 0.0 and 1.0")


@dataclass(frozen=True)
class RagContext:
    """Contains bounded document evidence, RDF facts, and source references."""

    question: str
    documents: tuple[RagDocumentEvidence, ...] = field(default_factory=tuple)
    graph_facts: tuple[RagGraphFact, ...] = field(default_factory=tuple)
    sources: tuple[RagSourceReference, ...] = field(default_factory=tuple)
    linked_ingredient_ids: tuple[str, ...] = field(default_factory=tuple)
    cuisine_id: str | None = None

    def __post_init__(self) -> None:
        if not self.question or not self.question.strip():
            raise ValueError("question must not be empty")
        source_ids = {source.recipe_id for source in self.sources}
        document_ids = {document.recipe_id for document in self.documents}
        if source_ids != document_ids:
            raise ValueError(
                "RAG source references must match document evidence"
            )

    @property
    def is_empty(self) -> bool:
        """Returns whether no document and no graph evidence is available."""
        return not self.documents and not self.graph_facts

    def to_prompt_context(self) -> str:
        """Renders deterministic grounded context for a later answer generator."""
        sections: list[str] = [f"Question: {self.question}"]
        if self.linked_ingredient_ids:
            sections.append(
                "Linked ingredients: "
                + ", ".join(self.linked_ingredient_ids)
            )
        if self.cuisine_id:
            sections.append(f"Cuisine preference: {self.cuisine_id}")

        if self.documents:
            sections.append("\nRetrieved recipe documents:")
            for index, document in enumerate(self.documents, start=1):
                sections.append(
                    f"[D{index}] {document.title} "
                    f"(recipe_id={document.recipe_id}, "
                    f"score={document.retrieval_score:.4f})"
                )
                if document.cuisine_id:
                    sections.append(f"Cuisine: {document.cuisine_id}")
                if document.ingredients:
                    sections.append(
                        "Ingredients: " + ", ".join(document.ingredients)
                    )
                sections.append(f"Excerpt: {document.excerpt}")

        if self.graph_facts:
            sections.append("\nKnowledge graph facts:")
            for index, fact in enumerate(self.graph_facts, start=1):
                sections.append(
                    f"[G{index}] {fact.subject_id} "
                    f"{fact.predicate} {fact.object_value}"
                )

        if self.sources:
            sections.append("\nSources:")
            for index, source in enumerate(self.sources, start=1):
                location = source.source_url or source.source
                sections.append(
                    f"[S{index}] {source.title} | {location} | "
                    f"recipe_id={source.recipe_id}"
                )
        return "\n".join(sections)
``

---

## File: `src\cuisine_assistant\rag\ports.py`

``python
from __future__ import annotations

from abc import ABC, abstractmethod

from cuisine_assistant.rag.models import RagGraphFact


class RagKnowledgeGraphFactProvider(ABC):
    """Provides bounded human-readable RDF facts for RAG grounding."""

    @abstractmethod
    def facts_for_dishes(
        self,
        dish_ids: tuple[str, ...],
        maximum_facts: int,
    ) -> tuple[RagGraphFact, ...]:
        """Returns facts associated with the requested dish identifiers."""
        raise NotImplementedError
``

---

## File: `src\cuisine_assistant\rag\rdflib_fact_provider.py`

``python
from __future__ import annotations

import csv
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, RDFS

from cuisine_assistant.rag.models import RagGraphFact
from cuisine_assistant.rag.ports import RagKnowledgeGraphFactProvider


class RdfLibRagFactProvider(RagKnowledgeGraphFactProvider):
    """Extracts dish, cuisine, ingredient, type, and label facts from RDFLib."""

    def __init__(
        self,
        ontology_path: str | Path,
        dishes_csv: str | Path,
        ontology_base_iri: str,
    ) -> None:
        self._base_iri = ontology_base_iri
        self._graph = Graph()
        self._graph.parse(Path(ontology_path), format="xml")
        self._dish_ontology_ids = self._load_dish_ontology_ids(
            Path(dishes_csv)
        )

    def facts_for_dishes(
        self,
        dish_ids: tuple[str, ...],
        maximum_facts: int,
    ) -> tuple[RagGraphFact, ...]:
        """Returns deterministic outgoing facts for selected dish entities."""
        if maximum_facts < 1:
            raise ValueError("maximum_facts must be at least 1")
        facts: list[RagGraphFact] = []
        seen: set[tuple[str, str, str]] = set()
        for dish_id in dish_ids:
            ontology_id = self._dish_ontology_ids.get(dish_id)
            if not ontology_id:
                continue
            subject = URIRef(self._base_iri + ontology_id)
            predicates = (
                URIRef(self._base_iri + "belongsToCuisine"),
                URIRef(self._base_iri + "hasIngredient"),
                RDF.type,
                RDFS.label,
            )
            for predicate in predicates:
                objects = sorted(
                    self._graph.objects(subject, predicate),
                    key=str,
                )
                for obj in objects:
                    predicate_name = self._local_name(str(predicate))
                    object_value = self._display_value(obj)
                    if not object_value.strip():
                        continue
                    signature = (
                        ontology_id,
                        predicate_name,
                        object_value,
                    )
                    if signature in seen:
                        continue
                    seen.add(signature)
                    facts.append(
                        RagGraphFact(
                            subject_id=ontology_id,
                            predicate=predicate_name,
                            object_value=object_value,
                            source_iri=str(subject),
                        )
                    )
                    if len(facts) >= maximum_facts:
                        return tuple(facts)
        return tuple(facts)

    @staticmethod
    def _load_dish_ontology_ids(path: Path) -> dict[str, str]:
        with path.open(encoding="utf-8-sig", newline="") as source:
            rows = csv.DictReader(source)
            return {
                row["dish_id"].strip(): row["ontology_id"].strip()
                for row in rows
                if row.get("dish_id") and row.get("ontology_id")
            }

    def _display_value(self, value) -> str:
        """Returns a readable non-normalized RDF object value."""
        text = str(value).strip()

        if isinstance(value, URIRef):
            label = next(
                self._graph.objects(value, RDFS.label),
                None,
            )

            if label is not None:
                label_text = str(label).strip()

                if label_text:
                    return label_text

            return self._local_name(text).strip()

        return text

    @staticmethod
    def _local_name(iri: str) -> str:
        if "#" in iri:
            return iri.rsplit("#", 1)[1]
        return iri.rstrip("/").rsplit("/", 1)[-1]
``

---

## File: `src\cuisine_assistant\rag\template_answer_generator.py`

``python
from __future__ import annotations

from cuisine_assistant.rag.answer_models import (
    GroundedAnswer,
    GroundedCitation,
)
from cuisine_assistant.rag.answer_ports import GroundedAnswerGenerator
from cuisine_assistant.rag.models import RagContext, RagDocumentEvidence


class TemplateGroundedAnswerGenerator(GroundedAnswerGenerator):
    """Builds deterministic answers exclusively from retrieved documents and RDF facts."""

    _INSUFFICIENT_TEXT = (
        "I could not find enough grounded evidence to answer the question."
    )

    def __init__(self, maximum_graph_facts: int = 4) -> None:
        if maximum_graph_facts < 1:
            raise ValueError("maximum_graph_facts must be at least 1")
        self._maximum_graph_facts = maximum_graph_facts

    def generate(self, context: RagContext) -> GroundedAnswer:
        """Returns a concise answer whose claims point to context evidence IDs."""
        if context.is_empty or not context.documents:
            return GroundedAnswer(
                text=self._INSUFFICIENT_TEXT,
                insufficient_evidence=True,
            )

        best_document = context.documents[0]
        statements = [self._document_statement(best_document)]
        citations = [
            GroundedCitation(
                reference_id="D1",
                reference_type="document",
                description=best_document.title,
            )
        ]

        selected_facts = context.graph_facts[: self._maximum_graph_facts]
        for index, fact in enumerate(selected_facts, start=1):
            reference_id = f"G{index}"
            statements.append(
                f"The knowledge graph states that {fact.subject_id} "
                f"{self._humanize_predicate(fact.predicate)} "
                f"{fact.object_value}. [{reference_id}]"
            )
            citations.append(
                GroundedCitation(
                    reference_id=reference_id,
                    reference_type="graph_fact",
                    description=(
                        f"{fact.subject_id} {fact.predicate} "
                        f"{fact.object_value}"
                    ),
                )
            )

        source_recipe_ids = tuple(
            source.recipe_id for source in context.sources
        )
        return GroundedAnswer(
            text=" ".join(statements),
            citations=tuple(citations),
            source_recipe_ids=source_recipe_ids,
        )

    @staticmethod
    def _document_statement(document: RagDocumentEvidence) -> str:
        cuisine = (
            f" from {document.cuisine_id} cuisine"
            if document.cuisine_id
            else ""
        )
        ingredient_text = (
            ", ".join(document.ingredients)
            if document.ingredients
            else "the ingredients described in the retrieved recipe"
        )
        return (
            f"{document.title} is the strongest retrieved recipe{cuisine}. "
            f"The retrieved document lists {ingredient_text}. [D1]"
        )

    @staticmethod
    def _humanize_predicate(predicate: str) -> str:
        mapping = {
            "belongsToCuisine": "belongs to cuisine",
            "hasIngredient": "has ingredient",
            "type": "has RDF type",
            "label": "has label",
        }
        return mapping.get(predicate, predicate)
``

---

## File: `src\cuisine_assistant\recommendation\__init__.py`

``python
from .knowledge_based_recommender import KnowledgeBasedDishRecommender

__all__ = ["KnowledgeBasedDishRecommender"]
``

---

## File: `src\cuisine_assistant\recommendation\knowledge_based_recommender.py`

``python
from __future__ import annotations

from cuisine_assistant.domain.ports import (
    IngredientCatalog,
    KnowledgeGraphRepository,
)
from cuisine_assistant.domain.recommendation_models import (
    DishRecommendation,
    RecommendationEvidence,
    RecommendationRequest,
    RecommendationResult,
)
from cuisine_assistant.domain.recommendation_ports import (
    DishCatalog,
    DishRecommender,
)


class KnowledgeBasedDishRecommender(DishRecommender):
    """Ranks knowledge-graph dishes by ingredient and cuisine compatibility."""

    def __init__(
        self,
        dish_catalog: DishCatalog,
        ingredient_catalog: IngredientCatalog,
        knowledge_graph: KnowledgeGraphRepository,
        *,
        maximum_recommendations: int = 3,
        ingredient_weight: float = 0.70,
        inferred_cuisine_weight: float = 0.30,
        explicit_ingredient_weight: float = 0.65,
        explicit_cuisine_weight: float = 0.35,
        minimum_score: float = 0.0,
    ) -> None:
        if maximum_recommendations < 1:
            raise ValueError("maximum_recommendations must be at least 1")
        self._validate_weight_pair(
            ingredient_weight,
            inferred_cuisine_weight,
            "inferred cuisine",
        )
        self._validate_weight_pair(
            explicit_ingredient_weight,
            explicit_cuisine_weight,
            "explicit cuisine",
        )
        if not 0.0 <= minimum_score <= 1.0:
            raise ValueError("minimum_score must be between 0.0 and 1.0")

        self._dish_catalog = dish_catalog
        self._ingredient_catalog = ingredient_catalog
        self._knowledge_graph = knowledge_graph
        self._maximum_recommendations = maximum_recommendations
        self._ingredient_weight = ingredient_weight
        self._inferred_cuisine_weight = inferred_cuisine_weight
        self._explicit_ingredient_weight = explicit_ingredient_weight
        self._explicit_cuisine_weight = explicit_cuisine_weight
        self._minimum_score = minimum_score

    def recommend(self, request: RecommendationRequest) -> RecommendationResult:
        if not request.linked_ontology_ids:
            return RecommendationResult(request=request)

        candidate_ontology_ids = self._knowledge_graph.find_dish_ids_by_ingredient_ids(
            request.linked_ontology_ids
        )
        scored_candidates = []
        for dish_ontology_id in candidate_ontology_ids:
            dish = self._dish_catalog.get_by_ontology_id(dish_ontology_id)
            if dish is None:
                continue
            if self._is_excluded_by_strict_preference(request, dish.cuisine_id):
                continue

            score, evidence = self._score_dish(request, dish)
            if score > self._minimum_score:
                scored_candidates.append((dish, score, evidence))

        scored_candidates.sort(
            key=lambda item: (-item[1], item[0].dish_id)
        )
        selected = scored_candidates[: self._maximum_recommendations]
        recommendations = tuple(
            DishRecommendation(
                dish=dish,
                score=score,
                rank=rank,
                evidence=evidence,
            )
            for rank, (dish, score, evidence) in enumerate(selected, start=1)
        )
        return RecommendationResult(
            request=request,
            recommendations=recommendations,
        )

    def _score_dish(self, request, dish):
        input_ids = set(request.linked_ingredient_ids)
        dish_ontology_ids = self._knowledge_graph.get_dish_ingredient_ids(
            dish.ontology_id
        )
        dish_ids = {
            ingredient.ingredient_id
            for ontology_id in dish_ontology_ids
            if (
                ingredient := self._ingredient_catalog.get_by_ontology_id(
                    ontology_id
                )
            ) is not None
        }
        matched_ids = tuple(sorted(input_ids & dish_ids))
        missing_ids = tuple(sorted(dish_ids - input_ids))
        ingredient_score = len(matched_ids) / len(input_ids)

        cuisine_score, used_explicit = self._cuisine_score(
            request,
            dish.cuisine_id,
        )
        if used_explicit:
            score = (
                self._explicit_ingredient_weight * ingredient_score
                + self._explicit_cuisine_weight * cuisine_score
            )
        else:
            score = (
                self._ingredient_weight * ingredient_score
                + self._inferred_cuisine_weight * cuisine_score
            )

        evidence = RecommendationEvidence(
            matched_ingredient_ids=matched_ids,
            missing_ingredient_ids=missing_ids,
            ingredient_match_score=ingredient_score,
            cuisine_match_score=cuisine_score,
            used_explicit_cuisine_preference=used_explicit,
        )
        return score, evidence

    @staticmethod
    def _cuisine_score(
        request: RecommendationRequest,
        dish_cuisine_id: str,
    ) -> tuple[float, bool]:
        preference = request.preferred_cuisine
        if preference is not None:
            score = (
                preference.match_score
                if preference.cuisine_id == dish_cuisine_id
                else 0.0
            )
            return score, True

        for prediction in request.cuisine_predictions:
            if prediction.cuisine.cuisine_id == dish_cuisine_id:
                return prediction.score, False
        return 0.0, False

    @staticmethod
    def _is_excluded_by_strict_preference(
        request: RecommendationRequest,
        dish_cuisine_id: str,
    ) -> bool:
        preference = request.preferred_cuisine
        return bool(
            preference
            and preference.strict
            and preference.cuisine_id != dish_cuisine_id
        )

    @staticmethod
    def _validate_weight_pair(
        first: float,
        second: float,
        label: str,
    ) -> None:
        if not 0.0 <= first <= 1.0 or not 0.0 <= second <= 1.0:
            raise ValueError(f"{label} weights must be between 0.0 and 1.0")
        if abs((first + second) - 1.0) > 1e-9:
            raise ValueError(f"{label} weights must add up to 1.0")
``

---

## File: `src\cuisine_assistant\retrieval\__init__.py`

``python
from .bm25_retriever import Bm25RecipeRetriever
from .csv_repository import CsvRecipeDocumentRepository
from .embedding_retriever import (
    EmbeddingRecipeRetriever,
    SentenceTransformerTextEmbedder,
    TextEmbedder,
)
from .hybrid_retriever import HybridRecipeRetriever
from .models import (
    RecipeDocument,
    RecipeSearchEvidence,
    RecipeSearchHit,
    RecipeSearchQuery,
    RecipeSearchResult,
)
from .ports import (
    RecipeDocumentRepository,
    RecipeRetriever,
)

__all__ = [
    "Bm25RecipeRetriever",
    "CsvRecipeDocumentRepository",
    "EmbeddingRecipeRetriever",
    "HybridRecipeRetriever",
    "RecipeDocument",
    "RecipeDocumentRepository",
    "RecipeRetriever",
    "RecipeSearchEvidence",
    "RecipeSearchHit",
    "RecipeSearchQuery",
    "RecipeSearchResult",
    "SentenceTransformerTextEmbedder",
    "TextEmbedder",
]
``

---

## File: `src\cuisine_assistant\retrieval\bm25_retriever.py`

``python
from __future__ import annotations

import math
import re
from collections import Counter

from cuisine_assistant.retrieval.models import (
    RecipeDocument,
    RecipeSearchEvidence,
    RecipeSearchHit,
    RecipeSearchQuery,
    RecipeSearchResult,
)
from cuisine_assistant.retrieval.ports import (
    RecipeDocumentRepository,
    RecipeRetriever,
)


class Bm25RecipeRetriever(RecipeRetriever):
    """Ranks recipe documents with BM25 and optional cuisine and ingredient signals"""
    
    _STOP_WORDS = frozenset(
        {
            "a",
            "an",
            "and",
            "are",
            "dish",
            "find",
            "for",
            "in",
            "is",
            "of",
            "on",
            "please",
            "recipe",
            "recommend",
            "show",
            "the",
            "to",
            "with",
        }
    )

    _TOKEN_PATTERN = re.compile(r"[a-z0-9]+", re.IGNORECASE)

    def __init__(
        self,
        repository: RecipeDocumentRepository,
        *,
        k1: float = 1.5,
        b: float = 0.75,
        title_weight: float = 0.20,
        cuisine_weight: float = 0.15,
        ingredient_weight: float = 0.25,
    ) -> None:
        if k1 <= 0:
            raise ValueError("k1 must be greater than zero")
        if not 0.0 <= b <= 1.0:
            raise ValueError("b must be between 0.0 and 1.0")
        for name, value in (
            ("title_weight", title_weight),
            ("cuisine_weight", cuisine_weight),
            ("ingredient_weight", ingredient_weight),
        ):
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between 0.0 and 1.0")

        self._repository = repository
        self._k1 = k1
        self._b = b
        self._title_weight = title_weight
        self._cuisine_weight = cuisine_weight
        self._ingredient_weight = ingredient_weight
        self._documents = repository.list_all()
        self._document_tokens = tuple(
            self._tokenize(document.searchable_text)
            for document in self._documents
        )
        self._document_frequencies = self._build_document_frequencies(
            self._document_tokens
        )
        self._average_document_length = (
            sum(len(tokens) for tokens in self._document_tokens)
            / len(self._document_tokens)
            if self._document_tokens
            else 0.0
        )

    def search(self, query: RecipeSearchQuery) -> RecipeSearchResult:
        """Returns top-k documents using normalized BM25 and semantic boosts."""
        query_tokens = tuple(dict.fromkeys(self._tokenize(query.text)))
        if not query_tokens or not self._documents:
            return RecipeSearchResult(query=query)

        raw_candidates: list[tuple[RecipeDocument, float, tuple[str, ...]]] = []
        for document, tokens in zip(self._documents, self._document_tokens):
            if query.cuisine_id and document.cuisine_id != query.cuisine_id:
                continue
            raw_score, matched_terms = self._bm25_score(query_tokens, tokens)
            raw_candidates.append((document, raw_score, matched_terms))

        maximum_bm25 = max(
            (candidate[1] for candidate in raw_candidates),
            default=0.0,
        )
        scored = []
        for document, raw_score, matched_terms in raw_candidates:
            bm25_score = raw_score / maximum_bm25 if maximum_bm25 > 0 else 0.0
            title_score = self._term_overlap(
                query_tokens,
                self._tokenize(document.title),
            )
            matched_ingredients = self._matched_ingredients(query, document)
            ingredient_score = (
                len(matched_ingredients) / len(query.required_ingredient_ids)
                if query.required_ingredient_ids
                else 0.0
            )
            cuisine_score = (
                1.0
                if query.cuisine_id and document.cuisine_id == query.cuisine_id
                else 0.0
            )
            lexical_weight = 1.0 - (
                self._title_weight
                + (self._cuisine_weight if query.cuisine_id else 0.0)
                + (
                    self._ingredient_weight
                    if query.required_ingredient_ids
                    else 0.0
                )
            )
            lexical_weight = max(0.0, lexical_weight)
            score = (
                lexical_weight * bm25_score
                + self._title_weight * title_score
                + self._cuisine_weight * cuisine_score
                + self._ingredient_weight * ingredient_score
            )
            score = min(1.0, score)
            if score <= 0.0:
                continue
            evidence = RecipeSearchEvidence(
                matched_terms=matched_terms,
                matched_ingredient_ids=matched_ingredients,
                title_match_score=title_score,
                content_match_score=bm25_score,
                cuisine_match_score=cuisine_score,
            )
            scored.append((document, score, evidence))

        scored.sort(key=lambda item: (-item[1], item[0].recipe_id))
        hits = tuple(
            RecipeSearchHit(document, score, rank, evidence)
            for rank, (document, score, evidence) in enumerate(
                scored[: query.maximum_results],
                start=1,
            )
        )
        return RecipeSearchResult(query=query, hits=hits)

    def _bm25_score(
        self,
        query_tokens: tuple[str, ...],
        document_tokens: tuple[str, ...],
    ) -> tuple[float, tuple[str, ...]]:
        frequencies = Counter(document_tokens)
        document_length = len(document_tokens)
        matched_terms = tuple(
            token for token in query_tokens if frequencies[token] > 0
        )
        score = 0.0
        for token in matched_terms:
            document_frequency = self._document_frequencies[token]
            inverse_document_frequency = math.log(
                1.0
                + (
                    len(self._documents) - document_frequency + 0.5
                ) / (document_frequency + 0.5)
            )
            term_frequency = frequencies[token]
            length_ratio = (
                document_length / self._average_document_length
                if self._average_document_length > 0
                else 0.0
            )
            denominator = term_frequency + self._k1 * (
                1.0 - self._b + self._b * length_ratio
            )
            score += inverse_document_frequency * (
                term_frequency * (self._k1 + 1.0) / denominator
            )
        return score, matched_terms

    @classmethod
    def _tokenize(
        cls,
        text: str,
    ) -> tuple[str, ...]:
        """Returns normalized searchable terms without generic query words"""
        tokens = (
            token.lower()
            for token in cls._TOKEN_PATTERN.findall(text)
        )

        return tuple(
            token
            for token in tokens
            if token not in cls._STOP_WORDS
        )

    @staticmethod
    def _build_document_frequencies(
        documents: tuple[tuple[str, ...], ...],
    ) -> Counter[str]:
        frequencies: Counter[str] = Counter()
        for tokens in documents:
            frequencies.update(set(tokens))
        return frequencies

    @staticmethod
    def _term_overlap(
        query_tokens: tuple[str, ...],
        field_tokens: tuple[str, ...],
    ) -> float:
        if not query_tokens:
            return 0.0
        matches = set(query_tokens).intersection(field_tokens)
        return len(matches) / len(query_tokens)

    @classmethod
    def _matched_ingredients(
        cls,
        query: RecipeSearchQuery,
        document: RecipeDocument,
    ) -> tuple[str, ...]:
        ingredient_tokens = set(cls._tokenize(document.ingredient_text))
        return tuple(
            ingredient_id
            for ingredient_id in query.required_ingredient_ids
            if set(cls._tokenize(ingredient_id.replace("_", " "))).issubset(
                ingredient_tokens
            )
        )
``

---

## File: `src\cuisine_assistant\retrieval\csv_repository.py`

``python
from __future__ import annotations

import csv
from pathlib import Path

from cuisine_assistant.retrieval.models import RecipeDocument
from cuisine_assistant.retrieval.ports import RecipeDocumentRepository


class CsvRecipeDocumentRepository(RecipeDocumentRepository):
    """Loads searchable recipe documents from one bundle-scoped UTF-8 CSV file."""

    _REQUIRED_COLUMNS = {
        "recipe_id",
        "dish_id",
        "title",
        "raw_text",
        "source",
    }

    def __init__(self, csv_path: str | Path) -> None:
        self._csv_path = Path(csv_path)
        documents = self._load_documents()
        self._documents = tuple(documents)
        self._by_id = self._build_unique_index(documents)

    def get_by_id(self, recipe_id: str) -> RecipeDocument | None:
        """Returns one recipe document by its stable identifier."""
        return self._by_id.get(recipe_id.strip())

    def list_all(self) -> tuple[RecipeDocument, ...]:
        """Returns all recipe documents in deterministic CSV order."""
        return self._documents

    def _load_documents(self) -> list[RecipeDocument]:
        if not self._csv_path.is_file():
            raise FileNotFoundError(
                f"Recipe CSV file does not exist: {self._csv_path}"
            )

        with self._csv_path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            self._validate_header(reader.fieldnames)
            return [
                self._map_row(row, line_number)
                for line_number, row in enumerate(reader, start=2)
                if not self._is_empty_row(row)
            ]

    def _validate_header(self, fieldnames: list[str] | None) -> None:
        missing = self._REQUIRED_COLUMNS - set(fieldnames or ())
        if missing:
            names = ", ".join(sorted(missing))
            raise ValueError(
                f"Recipe CSV is missing required columns: {names}"
            )

    def _map_row(
        self,
        row: dict[str, str | None],
        line_number: int,
    ) -> RecipeDocument:
        try:
            return RecipeDocument(
                recipe_id=self._required(row, "recipe_id"),
                dish_id=self._required(row, "dish_id"),
                title=self._required(row, "title"),
                raw_text=self._required(row, "raw_text"),
                ingredient_text=self._optional(row.get("ingredient_text")) or "",
                instruction_text=self._optional(row.get("instruction_text")) or "",
                cuisine_id=self._optional(row.get("cuisine_id")),
                source=self._required(row, "source"),
                source_url=self._optional(row.get("source_url")),
                license_name=self._optional(row.get("license")),
            )
        except ValueError as error:
            raise ValueError(
                f"Invalid recipe data at CSV line {line_number}: {error}"
            ) from error

    @staticmethod
    def _required(
        row: dict[str, str | None],
        column: str,
    ) -> str:
        value = row.get(column)
        if value is None or not value.strip():
            raise ValueError(f"{column} must not be empty")
        return value.strip()

    @staticmethod
    def _optional(value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @staticmethod
    def _is_empty_row(row: dict[str, str | None]) -> bool:
        return not any((value or "").strip() for value in row.values())

    @staticmethod
    def _build_unique_index(
        documents: list[RecipeDocument],
    ) -> dict[str, RecipeDocument]:
        index: dict[str, RecipeDocument] = {}
        for document in documents:
            if document.recipe_id in index:
                raise ValueError(
                    "Duplicate recipe_id in recipe CSV: "
                    f"{document.recipe_id}"
                )
            index[document.recipe_id] = document
        return index
``

---

## File: `src\cuisine_assistant\retrieval\embedding_retriever.py`

``python
from __future__ import annotations
import math
from abc import ABC, abstractmethod
from collections.abc import Sequence
from cuisine_assistant.retrieval.models import RecipeSearchEvidence, RecipeSearchHit, RecipeSearchResult
from cuisine_assistant.retrieval.ports import RecipeDocumentRepository, RecipeRetriever

class TextEmbedder(ABC):
    """Creates compatible vectors for queries and documents."""
    @abstractmethod
    def embed_documents(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]: raise NotImplementedError
    @abstractmethod
    def embed_query(self, text: str) -> tuple[float, ...]: raise NotImplementedError

class SentenceTransformerTextEmbedder(TextEmbedder):
    """Creates local normalized embeddings with Sentence Transformers."""
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", *, device: str | None = None) -> None:
        if not model_name.strip(): raise ValueError("model_name must not be empty")
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise RuntimeError("sentence-transformers is required for embedding retrieval") from error
        self._model = SentenceTransformer(model_name, device=device)
    def embed_documents(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        if not texts: return ()
        encoder = getattr(self._model, "encode_document", self._model.encode)
        vectors = encoder(list(texts), normalize_embeddings=True, show_progress_bar=False)
        return tuple(tuple(float(x) for x in vector) for vector in vectors)
    def embed_query(self, text: str) -> tuple[float, ...]:
        if not text.strip(): raise ValueError("query text must not be empty")
        encoder = getattr(self._model, "encode_query", self._model.encode)
        vectors = encoder([text], normalize_embeddings=True, show_progress_bar=False)
        return tuple(float(x) for x in vectors[0])

class EmbeddingRecipeRetriever(RecipeRetriever):
    """Ranks recipe documents by cosine similarity and structured boosts."""
    def __init__(self, repository: RecipeDocumentRepository, embedder: TextEmbedder, *, minimum_similarity: float = 0.0, cuisine_weight: float = 0.15, ingredient_weight: float = 0.25) -> None:
        for name, value in (("minimum_similarity", minimum_similarity),("cuisine_weight", cuisine_weight),("ingredient_weight", ingredient_weight)):
            if not 0 <= value <= 1: raise ValueError(f"{name} must be between 0.0 and 1.0")
        if cuisine_weight + ingredient_weight > 1: raise ValueError("cuisine_weight and ingredient_weight must not exceed 1.0")
        self._documents = repository.list_all(); self._embedder = embedder
        self._minimum_similarity = minimum_similarity; self._cuisine_weight = cuisine_weight; self._ingredient_weight = ingredient_weight
        self._vectors = embedder.embed_documents(tuple(d.searchable_text for d in self._documents))
        if len(self._vectors) != len(self._documents): raise ValueError("embedder must return one vector for every recipe document")
        self._dimension = self._validate_vectors(self._vectors)
    def search(self, query):
        if not self._documents: return RecipeSearchResult(query=query)
        q = self._embedder.embed_query(query.text)
        if len(q) != self._dimension: raise ValueError("query embedding dimension must match document embeddings")
        scored=[]
        for doc, vector in zip(self._documents, self._vectors):
            if query.cuisine_id and doc.cuisine_id != query.cuisine_id: continue
            semantic=max(0.0,min(1.0,(self._cosine(q,vector)+1)/2))
            if semantic < self._minimum_similarity: continue
            matched=self._matched_ingredients(query.required_ingredient_ids, doc.ingredient_text)
            ingredient=len(matched)/len(query.required_ingredient_ids) if query.required_ingredient_ids else 0.0
            cuisine=1.0 if query.cuisine_id and doc.cuisine_id == query.cuisine_id else 0.0
            cw=self._cuisine_weight if query.cuisine_id else 0.0; iw=self._ingredient_weight if query.required_ingredient_ids else 0.0
            score=min(1.0,(1-cw-iw)*semantic+cw*cuisine+iw*ingredient)
            evidence=RecipeSearchEvidence((),matched,0.0,semantic,cuisine)
            scored.append((doc,score,evidence))
        scored.sort(key=lambda x:(-x[1],x[0].recipe_id))
        hits=tuple(RecipeSearchHit(d,s,i,e) for i,(d,s,e) in enumerate(scored[:query.maximum_results],1))
        return RecipeSearchResult(query=query,hits=hits)
    @staticmethod
    def _validate_vectors(vectors):
        if not vectors: return 0
        dimension=len(vectors[0])
        if dimension < 1: raise ValueError("embedding vectors must not be empty")
        if any(len(v)!=dimension or not all(math.isfinite(x) for x in v) for v in vectors): raise ValueError("embedding vectors must have equal finite dimensions")
        return dimension
    @staticmethod
    def _cosine(a,b):
        na=math.sqrt(sum(x*x for x in a)); nb=math.sqrt(sum(x*x for x in b))
        return 0.0 if not na or not nb else sum(x*y for x,y in zip(a,b))/(na*nb)
    @staticmethod
    def _matched_ingredients(required, ingredient_text):
        tokens=set(ingredient_text.lower().replace(";"," ").split())
        return tuple(i for i in required if set(i.lower().replace("_"," ").split()).issubset(tokens))
``

---

## File: `src\cuisine_assistant\retrieval\hybrid_retriever.py`

``python
from __future__ import annotations

from dataclasses import dataclass

from cuisine_assistant.retrieval.models import (
    RecipeSearchEvidence,
    RecipeSearchHit,
    RecipeSearchQuery,
    RecipeSearchResult,
)
from cuisine_assistant.retrieval.ports import RecipeRetriever


@dataclass(frozen=True)
class _FusedCandidate:
    """Stores accumulated reciprocal-rank evidence for one recipe document."""

    document: object
    score: float
    evidence: RecipeSearchEvidence


class HybridRecipeRetriever(RecipeRetriever):
    """Fuses BM25 and embedding rankings with weighted Reciprocal Rank Fusion."""

    def __init__(
        self,
        lexical_retriever: RecipeRetriever,
        embedding_retriever: RecipeRetriever,
        *,
        rrf_constant: int = 60,
        lexical_weight: float = 1.0,
        embedding_weight: float = 1.0,
        candidate_multiplier: int = 3,
    ) -> None:
        if rrf_constant < 1:
            raise ValueError("rrf_constant must be at least 1")
        if lexical_weight < 0:
            raise ValueError("lexical_weight must not be negative")
        if embedding_weight < 0:
            raise ValueError("embedding_weight must not be negative")
        if lexical_weight + embedding_weight == 0:
            raise ValueError("at least one retriever weight must be positive")
        if candidate_multiplier < 1:
            raise ValueError("candidate_multiplier must be at least 1")

        self._lexical_retriever = lexical_retriever
        self._embedding_retriever = embedding_retriever
        self._rrf_constant = rrf_constant
        self._lexical_weight = lexical_weight
        self._embedding_weight = embedding_weight
        self._candidate_multiplier = candidate_multiplier

    def search(self, query: RecipeSearchQuery) -> RecipeSearchResult:
        """Returns a deterministic top-k ranking fused from both retrievers."""
        candidate_limit = query.maximum_results * self._candidate_multiplier
        candidate_query = RecipeSearchQuery(
            text=query.text,
            maximum_results=candidate_limit,
            cuisine_id=query.cuisine_id,
            required_ingredient_ids=query.required_ingredient_ids,
        )
        lexical_result = self._lexical_retriever.search(candidate_query)
        embedding_result = self._embedding_retriever.search(candidate_query)

        accumulated_scores: dict[str, float] = {}
        documents: dict[str, object] = {}
        evidence: dict[str, RecipeSearchEvidence] = {}

        self._accumulate(
            lexical_result,
            self._lexical_weight,
            accumulated_scores,
            documents,
            evidence,
        )
        self._accumulate(
            embedding_result,
            self._embedding_weight,
            accumulated_scores,
            documents,
            evidence,
        )

        if not accumulated_scores:
            return RecipeSearchResult(query=query)

        maximum_score = max(accumulated_scores.values())
        candidates = [
            _FusedCandidate(
                document=documents[recipe_id],
                score=(score / maximum_score if maximum_score > 0 else 0.0),
                evidence=evidence[recipe_id],
            )
            for recipe_id, score in accumulated_scores.items()
        ]
        candidates.sort(
            key=lambda item: (-item.score, item.document.recipe_id)
        )
        hits = tuple(
            RecipeSearchHit(
                document=candidate.document,
                score=candidate.score,
                rank=rank,
                evidence=candidate.evidence,
            )
            for rank, candidate in enumerate(
                candidates[: query.maximum_results],
                start=1,
            )
        )
        return RecipeSearchResult(query=query, hits=hits)

    def _accumulate(
        self,
        result: RecipeSearchResult,
        weight: float,
        accumulated_scores: dict[str, float],
        documents: dict[str, object],
        evidence: dict[str, RecipeSearchEvidence],
    ) -> None:
        if weight == 0:
            return
        for hit in result.hits:
            recipe_id = hit.document.recipe_id
            contribution = weight / (self._rrf_constant + hit.rank)
            accumulated_scores[recipe_id] = (
                accumulated_scores.get(recipe_id, 0.0) + contribution
            )
            documents.setdefault(recipe_id, hit.document)
            prior = evidence.get(recipe_id)
            evidence[recipe_id] = self._merge_evidence(
                prior,
                hit.evidence,
            )

    @staticmethod
    def _merge_evidence(
        previous: RecipeSearchEvidence | None,
        current: RecipeSearchEvidence,
    ) -> RecipeSearchEvidence:
        if previous is None:
            return current
        return RecipeSearchEvidence(
            matched_terms=tuple(
                dict.fromkeys(
                    (*previous.matched_terms, *current.matched_terms)
                )
            ),
            matched_ingredient_ids=tuple(
                dict.fromkeys(
                    (
                        *previous.matched_ingredient_ids,
                        *current.matched_ingredient_ids,
                    )
                )
            ),
            title_match_score=max(
                previous.title_match_score,
                current.title_match_score,
            ),
            content_match_score=max(
                previous.content_match_score,
                current.content_match_score,
            ),
            cuisine_match_score=max(
                previous.cuisine_match_score,
                current.cuisine_match_score,
            ),
        )
``

---

## File: `src\cuisine_assistant\retrieval\models.py`

``python
from __future__ import annotations

from dataclasses import dataclass, field


def _require_text(field_name: str, value: str) -> None:
    """Validates that a required text field is not empty."""
    if not value or not value.strip():
        raise ValueError(f"{field_name} must not be empty")


def _require_score(field_name: str, value: float) -> None:
    """Validates that a normalized score remains between zero and one."""
    if not 0.0 <= value <= 1.0:
        raise ValueError(
            f"{field_name} must be between 0.0 and 1.0"
        )


@dataclass(frozen=True)
class RecipeDocument:
    """Represents one searchable recipe document from the active bundle."""

    recipe_id: str
    dish_id: str
    title: str
    raw_text: str
    ingredient_text: str
    instruction_text: str
    cuisine_id: str | None
    source: str
    source_url: str | None = None
    license_name: str | None = None

    def __post_init__(self) -> None:
        _require_text("recipe_id", self.recipe_id)
        _require_text("dish_id", self.dish_id)
        _require_text("title", self.title)
        _require_text("raw_text", self.raw_text)
        _require_text("source", self.source)

    @property
    def searchable_text(self) -> str:
        """Returns document fields used by lexical and embedding retrieval."""
        return " ".join(
            part.strip()
            for part in (
                self.title,
                self.raw_text,
                self.ingredient_text,
                self.instruction_text,
                self.cuisine_id or "",
            )
            if part and part.strip()
        )


@dataclass(frozen=True)
class RecipeSearchQuery:
    """Contains one textual retrieval request and semantic filters."""

    text: str
    maximum_results: int = 5
    cuisine_id: str | None = None
    required_ingredient_ids: tuple[str, ...] = field(
        default_factory=tuple
    )

    def __post_init__(self) -> None:
        _require_text("text", self.text)

        if self.maximum_results < 1:
            raise ValueError(
                "maximum_results must be at least 1"
            )


@dataclass(frozen=True)
class RecipeSearchEvidence:
    """Explains why one recipe document matched a retrieval query."""

    matched_terms: tuple[str, ...]
    matched_ingredient_ids: tuple[str, ...]
    title_match_score: float
    content_match_score: float
    cuisine_match_score: float

    def __post_init__(self) -> None:
        _require_score(
            "title_match_score",
            self.title_match_score,
        )
        _require_score(
            "content_match_score",
            self.content_match_score,
        )
        _require_score(
            "cuisine_match_score",
            self.cuisine_match_score,
        )


@dataclass(frozen=True)
class RecipeSearchHit:
    """Represents one ranked and explainable recipe retrieval result."""

    document: RecipeDocument
    score: float
    rank: int
    evidence: RecipeSearchEvidence

    def __post_init__(self) -> None:
        _require_score("score", self.score)

        if self.rank < 1:
            raise ValueError("rank must be at least 1")


@dataclass(frozen=True)
class RecipeSearchResult:
    """Contains ranked recipe documents returned for one search query."""

    query: RecipeSearchQuery
    hits: tuple[RecipeSearchHit, ...] = field(
        default_factory=tuple
    )

    def __post_init__(self) -> None:
        ranks = tuple(hit.rank for hit in self.hits)
        expected_ranks = tuple(
            range(1, len(self.hits) + 1)
        )

        if ranks != expected_ranks:
            raise ValueError(
                "hit ranks must be consecutive and start at 1"
            )

        scores = tuple(
            hit.score for hit in self.hits
        )
        expected_scores = tuple(
            sorted(scores, reverse=True)
        )

        if scores != expected_scores:
            raise ValueError(
                "hits must be ordered by descending score"
            )

        if len(self.hits) > self.query.maximum_results:
            raise ValueError(
                "hits exceed query maximum_results"
            )

    @property
    def best_hit(self) -> RecipeSearchHit | None:
        """Returns the highest-ranked recipe when available."""
        return self.hits[0] if self.hits else None
``

---

## File: `src\cuisine_assistant\retrieval\ports.py`

``python
from abc import ABC, abstractmethod
class RecipeDocumentRepository(ABC):
    """Provides recipe documents."""
    @abstractmethod
    def get_by_id(self, recipe_id: str): raise NotImplementedError
    @abstractmethod
    def list_all(self): raise NotImplementedError
class RecipeRetriever(ABC):
    """Retrieves ranked recipe documents."""
    @abstractmethod
    def search(self, query): raise NotImplementedError
``

---

## File: `src\cuisine_assistant\retrieval_factory.py`

``python
from __future__ import annotations
from cuisine_assistant.retrieval import (
    Bm25RecipeRetriever, EmbeddingRecipeRetriever, HybridRecipeRetriever,
    RecipeDocumentRepository, RecipeRetriever, SentenceTransformerTextEmbedder,
    TextEmbedder,
)
from cuisine_assistant.retrieval_strategy import RecipeRetrievalStrategy

class RecipeRetrieverFactory:
    """Creates the configured recipe retriever without changing use cases."""
    def __init__(self, embedder: TextEmbedder | None = None) -> None:
        self._embedder = embedder
    def create(self, repository: RecipeDocumentRepository, settings) -> RecipeRetriever:
        """Builds BM25, embedding, or hybrid retrieval from settings."""
        strategy = RecipeRetrievalStrategy(settings.recipe_retrieval_strategy)
        lexical = Bm25RecipeRetriever(
            repository, k1=settings.bm25_k1, b=settings.bm25_b,
            title_weight=settings.recipe_title_weight,
            cuisine_weight=settings.recipe_cuisine_weight,
            ingredient_weight=settings.recipe_ingredient_weight,
        )
        if strategy is RecipeRetrievalStrategy.BM25:
            return lexical
        embedder = self._embedder or SentenceTransformerTextEmbedder(
            settings.recipe_embedding_model_name,
            device=settings.recipe_embedding_device,
        )
        semantic = EmbeddingRecipeRetriever(
            repository, embedder,
            minimum_similarity=settings.recipe_embedding_minimum_similarity,
            cuisine_weight=settings.recipe_cuisine_weight,
            ingredient_weight=settings.recipe_ingredient_weight,
        )
        if strategy is RecipeRetrievalStrategy.EMBEDDING:
            return semantic
        return HybridRecipeRetriever(
            lexical, semantic,
            rrf_constant=settings.recipe_rrf_constant,
            lexical_weight=settings.recipe_lexical_weight,
            embedding_weight=settings.recipe_embedding_weight,
            candidate_multiplier=settings.recipe_candidate_multiplier,
        )
``

---

## File: `src\cuisine_assistant\retrieval_strategy.py`

``python
from __future__ import annotations
from enum import StrEnum

class RecipeRetrievalStrategy(StrEnum):
    """Defines supported recipe-document retrieval strategies."""
    BM25 = "bm25"
    EMBEDDING = "embedding"
    HYBRID = "hybrid"
``

---

## File: `src\cuisine_assistant\search\__init__.py`

``python

``

---

## File: `src\cuisine_assistant\search\lexical_search.py`

``python
from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from cuisine_assistant.domain.models import MatchMethod, SearchCandidate
from cuisine_assistant.domain.ports import EntitySearch, TextNormalizer


class CsvLexicalEntitySearch(EntitySearch):
    """Provides exact and alias-based ingredient lookup from a CSV file."""

    def __init__(self, aliases_csv: str | Path, normalizer: TextNormalizer) -> None:
        self._normalizer = normalizer
        self._index = self._load_index(Path(aliases_csv))

    def find(self, normalized_text: str) -> list[SearchCandidate]:
        return list(self._index.get(normalized_text, ()))

    def known_terms(self) -> Iterable[str]:
        return self._index.keys()

    def _load_index(
        self,
        path: Path,
    ) -> dict[str, tuple[SearchCandidate, ...]]:
        if not path.is_file():
            raise FileNotFoundError(f"Ingredient alias CSV does not exist: {path}")

        ranked_index: dict[
            str,
            list[tuple[bool, int, SearchCandidate]],
        ] = {}
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            self._validate_header(reader.fieldnames)
            for line_number, row in enumerate(reader, start=2):
                alias = self._normalizer.normalize(row.get("alias") or "")
                ingredient_id = (row.get("ingredient_id") or "").strip()
                if not alias or not ingredient_id:
                    raise ValueError(
                        f"Invalid ingredient alias data at CSV line {line_number}"
                    )
                verified = (row.get("verified") or "").strip().lower() == "true"
                priority = int((row.get("match_priority") or "0").strip())
                alias_type = (row.get("alias_type") or "").strip().lower()
                method = (
                    MatchMethod.EXACT
                    if alias_type == "canonical"
                    else MatchMethod.ALIAS
                )
                candidate = SearchCandidate(
                    entity_id=ingredient_id,
                    matched_text=alias,
                    method=method,
                    score=1.0,
                )
                ranked_index.setdefault(alias, []).append(
                    (verified, priority, candidate)
                )

        index: dict[str, tuple[SearchCandidate, ...]] = {}
        for alias, ranked in ranked_index.items():
            ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
            index[alias] = tuple(item[2] for item in ranked)
        return index

    @staticmethod
    def _validate_header(fieldnames: list[str] | None) -> None:
        required = {"ingredient_id", "alias", "alias_type"}
        missing = required - set(fieldnames or ())
        if missing:
            columns = ", ".join(sorted(missing))
            raise ValueError(
                f"Ingredient alias CSV is missing required columns: {columns}"
            )
``
