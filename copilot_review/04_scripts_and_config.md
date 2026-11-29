
---

## File: `pyproject.toml`

``toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "cuisine-assistant"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "spacy>=3.8,<4",
    "rdflib>=7,<8",
]

[project.optional-dependencies]
dev = [
    "pytest>=8",
]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["test"]
markers = [
    "integration: tests that use the real project CSV and OWL files",
]
``

---

## File: `README.md`

``markdown
# CuisineClassifier

Project for VIMIAC22 course

## Run

```bash
python -m venv .venv
# activate the environment
pip install -e ".[dev]"
pytest
python -m cuisine_assistant.main
```

Example input:

```text
Fresh tomatoes, mozzarella and basil with extra virgin olive oil
```

The application can later receive `SpacyIngredientExtractor`, `HybridEntitySearch`, or an embedding search implementation without changing the use case or CLI
``

---

## File: `scripts\build_hybrid_knowledge_base.py`

``python
from __future__ import annotations

import argparse
from pathlib import Path

from cuisine_assistant.knowledge_base import (
    HybridKnowledgeBaseBuilder,
    JsonKnowledgeBaseManifestLoader,
)


def main() -> None:
    """Builds the hybrid bundle from curated and imported local bundles."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--ontology-base-iri", default="urn:cuisine:hybrid#")
    parser.add_argument("--version", default="1.0")
    arguments = parser.parse_args()
    root = arguments.project_root.resolve()
    loader = JsonKnowledgeBaseManifestLoader()
    curated = loader.load(root / "knowledge_bases/curated/knowledge_base.json")
    imported = loader.load(root / "knowledge_bases/world_cuisines/knowledge_base.json")
    destination = root / "knowledge_bases/hybrid"
    HybridKnowledgeBaseBuilder().build(
        curated,
        imported,
        destination,
        ontology_base_iri=arguments.ontology_base_iri,
        version=arguments.version,
    )
    print(f"Hybrid knowledge base created: {destination}")


if __name__ == "__main__":
    main()
``

---

## File: `scripts\build_world_cuisines_bundle.py`

``python
from __future__ import annotations

import argparse
from pathlib import Path

from cuisine_assistant.application import SelectKnowledgeBaseUseCase
from cuisine_assistant.bootstrap import ApplicationSettings, build_application_container
from cuisine_assistant.importing import (
    DefaultTextualKnowledgeImporter,
    HuggingFaceDatasetServerClient,
    HuggingFaceTextualRecordSource,
    ImportSourceType,
    ImportedKnowledgeBaseBundleBuilder,
    TextualImportOptions,
    TextualImportSource,
    WorldCuisinesBundleBuilder,
    WorldCuisinesRecordMapper,
)
from cuisine_assistant.knowledge_base import (
    FileKnowledgeBaseRegistry,
    FileKnowledgeBaseValidator,
    JsonKnowledgeBaseManifestLoader,
)


class WorldCuisinesBuildCommand:
    """Builds a local image-free World Cuisines knowledge base bundle."""

    def __init__(self, project_root: Path) -> None:
        self._project_root = project_root

    def run(
        self,
        *,
        maximum_records: int,
        ontology_base_iri: str,
        curated_knowledge_base_id: str,
        version: str,
        timeout_seconds: float,
    ) -> Path:
        """Imports bounded text rows and atomically installs the generated bundle."""
        curated_container = self._build_curated_container(
            curated_knowledge_base_id
        )
        record_source = HuggingFaceTextualRecordSource(
            HuggingFaceDatasetServerClient(
                timeout_seconds=timeout_seconds,
                page_size=100,
            )
        )
        mapper = WorldCuisinesRecordMapper(
            ingredient_extractor=curated_container.link_ingredients._extractor
        )
        importer = DefaultTextualKnowledgeImporter(
            record_source=record_source,
            record_mapper=mapper,
        )
        source = TextualImportSource(
            source_type=ImportSourceType.HUGGING_FACE,
            source_id="worldcuisines/food-kb",
            dataset_name="default",
            split="main",
            revision=None,
            language="en",
            license_name="CC BY-SA 4.0",
        )
        options = TextualImportOptions(
            maximum_records=maximum_records,
            extract_ingredients_from_description=True,
            include_descriptions=True,
            include_aliases=True,
            deduplicate_records=True,
        )
        batch = importer.import_records(source, options)
        if not batch.records:
            raise RuntimeError("The World Cuisines import returned no usable records")

        destination = (
            self._project_root / "knowledge_bases" / "world_cuisines"
        )
        built_path = WorldCuisinesBundleBuilder(
            ImportedKnowledgeBaseBundleBuilder()
        ).build(
            batch=batch,
            destination=destination,
            ontology_base_iri=ontology_base_iri,
            version=version,
        )
        self._validate_generated_bundle(built_path)
        self._print_summary(batch, built_path)
        return built_path

    def _build_curated_container(self, knowledge_base_id: str):
        validator = FileKnowledgeBaseValidator()
        registry = FileKnowledgeBaseRegistry(
            self._project_root / "knowledge_bases",
            JsonKnowledgeBaseManifestLoader(),
            validator,
            strict=False,
        )
        selected = SelectKnowledgeBaseUseCase(
            registry,
            validator,
        ).execute(knowledge_base_id)
        return build_application_container(
            bundle=selected.bundle,
            settings=ApplicationSettings(),
        )

    @staticmethod
    def _validate_generated_bundle(bundle_root: Path) -> None:
        loader = JsonKnowledgeBaseManifestLoader()
        validator = FileKnowledgeBaseValidator()
        bundle = loader.load(bundle_root / "knowledge_base.json")
        result = validator.validate(bundle)
        if not result.is_valid:
            missing = ", ".join(str(path) for path in result.missing_files)
            raise RuntimeError(f"Generated bundle is incomplete: {missing}")

    @staticmethod
    def _print_summary(batch, built_path: Path) -> None:
        print(f"World Cuisines bundle created: {built_path}")
        print(f"Imported records: {len(batch.records)}")
        print(f"Skipped records: {batch.skipped_record_count}")
        print(f"Duplicate records: {batch.duplicate_record_count}")
        print("Images downloaded: 0")
        print("Images processed: 0")


def parse_arguments() -> argparse.Namespace:
    """Parses options for an explicit offline World Cuisines build."""
    parser = argparse.ArgumentParser(
        description=(
            "Build an image-free World Cuisines knowledge base bundle from "
            "Hugging Face text and structured fields."
        )
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    parser.add_argument(
        "--maximum-records",
        type=int,
        default=500,
    )
    parser.add_argument(
        "--ontology-base-iri",
        default="http://example.org/world-cuisines#",
    )
    parser.add_argument(
        "--curated-knowledge-base-id",
        default="curated",
    )
    parser.add_argument("--version", default="1.0")
    parser.add_argument("--timeout-seconds", type=float, default=30.0)
    return parser.parse_args()


def main() -> None:
    """Runs the bounded Hugging Face import and complete bundle build."""
    arguments = parse_arguments()
    if arguments.maximum_records < 1:
        raise ValueError("maximum_records must be at least 1")
    command = WorldCuisinesBuildCommand(arguments.project_root.resolve())
    command.run(
        maximum_records=arguments.maximum_records,
        ontology_base_iri=arguments.ontology_base_iri,
        curated_knowledge_base_id=arguments.curated_knowledge_base_id,
        version=arguments.version,
        timeout_seconds=arguments.timeout_seconds,
    )


if __name__ == "__main__":
    main()
``

---

## File: `scripts\evaluate_cuisine_classifier.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.evaluation import (
    ClassificationEvaluationFormatter,
    CuisineClassificationEvaluator,
    JsonClassificationDatasetLoader,
)
from evaluation_runtime import EvaluationRuntime


def main() -> None:
    """Evaluates cuisine classification with the selected knowledge base bundle."""
    project_root = Path(__file__).resolve().parents[1]
    container = EvaluationRuntime(project_root).build_container()
    examples = JsonClassificationDatasetLoader().load(
        project_root / "data/evaluation/cuisine_classification_examples.json"
    )
    evaluation = CuisineClassificationEvaluator(
        container.classify_recipe,
        top_k=3,
    ).evaluate(examples)
    print(
        f"Knowledge base: {container.knowledge_base.metadata.name} "
        f"({container.knowledge_base.metadata.version})"
    )
    print(ClassificationEvaluationFormatter().format(evaluation))


if __name__ == "__main__":
    main()
``

---

## File: `scripts\evaluate_dish_recommender.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.evaluation import (
    DishRecommendationEvaluator,
    JsonRecommendationDatasetLoader,
    RecommendationEvaluationFormatter,
)
from evaluation_runtime import EvaluationRuntime


def main() -> None:
    """Evaluates dish recommendation with the selected knowledge base bundle."""
    project_root = Path(__file__).resolve().parents[1]
    container = EvaluationRuntime(project_root).build_container()
    examples = JsonRecommendationDatasetLoader().load(
        project_root / "data/evaluation/dish_recommendation_examples.json"
    )
    evaluation = DishRecommendationEvaluator(
        container.recommend_dishes,
        top_k=3,
    ).evaluate(examples)
    print(
        f"Knowledge base: {container.knowledge_base.metadata.name} "
        f"({container.knowledge_base.metadata.version})"
    )
    print(RecommendationEvaluationFormatter().format(evaluation))


if __name__ == "__main__":
    main()
``

---

## File: `scripts\evaluate_grounded_qa.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.evaluation import (
    GroundedQaEvaluationFormatter,
    GroundedQaEvaluator,
    JsonGroundedQaDatasetLoader,
)
from evaluation_runtime import EvaluationRuntime


def main() -> None:
    """Evaluates deterministic grounded QA with the selected knowledge base."""
    project_root = Path(__file__).resolve().parents[1]
    container = EvaluationRuntime(project_root).build_container()
    examples = JsonGroundedQaDatasetLoader().load(
        project_root / "data/evaluation/grounded_qa_examples.json"
    )
    evaluation = GroundedQaEvaluator(
        container.ask_cuisine_question
    ).evaluate(examples)
    print(
        f"Knowledge base: {container.knowledge_base.metadata.name} "
        f"({container.knowledge_base.metadata.version})"
    )
    print(GroundedQaEvaluationFormatter().format(evaluation))


if __name__ == "__main__":
    main()
``

---

## File: `scripts\evaluate_recipe_retrieval.py`

``python
from __future__ import annotations

from pathlib import Path

from cuisine_assistant.evaluation import (
    JsonRecipeRetrievalDatasetLoader,
    RecipeRetrievalEvaluationFormatter,
    RecipeRetrievalEvaluator,
)
from evaluation_runtime import EvaluationRuntime


def main() -> None:
    """Evaluates BM25 recipe retrieval with the selected knowledge base bundle."""
    project_root = Path(__file__).resolve().parents[1]
    container = EvaluationRuntime(project_root).build_container()
    examples = JsonRecipeRetrievalDatasetLoader().load(
        project_root / "data/evaluation/recipe_retrieval_examples.json"
    )
    evaluation = RecipeRetrievalEvaluator(
        container.search_recipes
    ).evaluate(examples)
    print(
        f"Knowledge base: {container.knowledge_base.metadata.name} "
        f"({container.knowledge_base.metadata.version})"
    )
    print(RecipeRetrievalEvaluationFormatter().format(evaluation))


if __name__ == "__main__":
    main()
``

---

## File: `scripts\evaluation_runtime.py`

``python
from __future__ import annotations

import os
from pathlib import Path

from cuisine_assistant.application import (
    ResolveKnowledgeBaseUseCase,
    SelectKnowledgeBaseUseCase,
)
from cuisine_assistant.bootstrap import (
    ApplicationSettings,
    build_application_container,
)
from cuisine_assistant.knowledge_base import (
    FileKnowledgeBaseRegistry,
    FileKnowledgeBaseValidator,
    JsonKnowledgeBaseManifestLoader,
)


class EvaluationRuntime:
    """Builds evaluation commands from one validated knowledge base bundle."""

    def __init__(self, project_root: Path) -> None:
        self._project_root = project_root

    def build_container(self):
        """Resolves a bundle from the environment and builds the application."""
        validator = FileKnowledgeBaseValidator()
        registry = FileKnowledgeBaseRegistry(
            self._project_root / "knowledge_bases",
            JsonKnowledgeBaseManifestLoader(),
            validator,
            strict=False,
        )
        selector = SelectKnowledgeBaseUseCase(registry, validator)
        resolver = ResolveKnowledgeBaseUseCase(selector)
        requested_id = os.environ.get("CUISINE_KNOWLEDGE_BASE_ID")
        bundle = resolver.execute(requested_id).bundle
        return build_application_container(
            bundle=bundle,
            settings=ApplicationSettings(),
        )
``

---

## File: `scripts\package_curated_knowledge_base.py`

``python
from __future__ import annotations

import argparse
import csv
import json
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
from rdflib import Graph


@dataclass(frozen=True)
class BundleSource:
    """Defines the existing project files used to build the curated bundle."""

    project_root: Path

    @property
    def ontology(self) -> Path:
        """Returns the existing curated RDF/XML ontology path."""
        return self.project_root / "ontology" / "cuisine.rdf"

    @property
    def processed_data(self) -> Path:
        """Returns the existing processed CSV directory."""
        return self.project_root / "data" / "processed"

    def search_index(self) -> Path:
        """Returns the first supported existing lexical search index path."""
        candidates = (
            self.project_root / "data" / "processed" / "search_index.csv",
            self.project_root / "data" / "indexes" / "search_index.csv",
        )
        return next((path for path in candidates if path.is_file()), candidates[0])


class CuratedKnowledgeBasePackager:
    """Builds and atomically installs a complete curated knowledge base bundle."""

    REQUIRED_CSV_FILES = (
        "ingredients.csv",
        "ingredient_aliases.csv",
        "cuisines.csv",
        "cuisine_aliases.csv",
        "cuisine_ingredients.csv",
        "dishes.csv",
        "dish_ingredients.csv",
        "recipes.csv",
    )

    def __init__(
        self,
        source: BundleSource,
        destination: Path,
        ontology_base_iri: str,
    ) -> None:
        self._source = source
        self._destination = destination
        self._ontology_base_iri = ontology_base_iri.strip()
        if not self._ontology_base_iri:
            raise ValueError("ontology_base_iri must not be empty")

    def package(self) -> Path:
        """Copies all required files, writes metadata, validates, and installs the bundle."""
        source_files = self._resolve_source_files()
        self._validate_sources(source_files)
        parent = self._destination.parent
        parent.mkdir(parents=True, exist_ok=True)

        temporary_root = Path(
            tempfile.mkdtemp(prefix="curated-build-", dir=parent)
        )
        try:
            self._copy_bundle_files(source_files, temporary_root)
            manifest = self._create_manifest(temporary_root)
            (temporary_root / "knowledge_base.json").write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            self._validate_built_bundle(temporary_root)
            self._install_atomically(temporary_root)
        except Exception:
            shutil.rmtree(temporary_root, ignore_errors=True)
            raise
        return self._destination

    def _resolve_source_files(self) -> dict[str, Path]:
        files = {
            "cuisine.rdf": self._source.ontology,
            "search_index.csv": self._source.search_index(),
        }
        files.update(
            {
                name: self._source.processed_data / name
                for name in self.REQUIRED_CSV_FILES
            }
        )
        return files

    @staticmethod
    def _validate_sources(source_files: dict[str, Path]) -> None:
        missing = tuple(path for path in source_files.values() if not path.is_file())
        if missing:
            details = "\n".join(f"- {path}" for path in missing)
            raise FileNotFoundError(
                "Cannot build the curated bundle because required files are missing:\n"
                f"{details}"
            )

    @staticmethod
    def _copy_bundle_files(source_files: dict[str, Path], target: Path) -> None:
        for target_name, source_path in source_files.items():
            shutil.copy2(source_path, target / target_name)

    def _create_manifest(self, bundle_root: Path) -> dict:
        graph = Graph()
        graph.parse(bundle_root / "cuisine.rdf", format="xml")
        return {
            "knowledge_base_id": "curated",
            "name": "Curated Demo Knowledge Base",
            "version": "1.0",
            "source": "manual",
            "language": "en",
            "ontology_base_iri": self._ontology_base_iri,
            "counts": {
                "dish_count": self._csv_record_count(bundle_root / "dishes.csv"),
                "ingredient_count": self._csv_record_count(
                    bundle_root / "ingredients.csv"
                ),
                "cuisine_count": self._csv_record_count(bundle_root / "cuisines.csv"),
                "triple_count": len(graph),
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

    @staticmethod
    def _csv_record_count(path: Path) -> int:
        with path.open(encoding="utf-8-sig", newline="") as source:
            return sum(1 for _ in csv.DictReader(source))

    @classmethod
    def _validate_built_bundle(cls, bundle_root: Path) -> None:
        required = (
            "knowledge_base.json",
            "cuisine.rdf",
            "search_index.csv",
            *cls.REQUIRED_CSV_FILES,
        )
        missing = tuple(name for name in required if not (bundle_root / name).is_file())
        if missing:
            raise ValueError(
                "Built curated bundle is incomplete: " + ", ".join(missing)
            )

        forbidden_extensions = {
            ".bmp",
            ".gif",
            ".jpeg",
            ".jpg",
            ".png",
            ".svg",
            ".webp",
        }
        image_files = tuple(
            path
            for path in bundle_root.rglob("*")
            if path.is_file() and path.suffix.lower() in forbidden_extensions
        )
        if image_files:
            raise ValueError("Image files are not allowed in a knowledge base bundle")

    def _install_atomically(self, temporary_root: Path) -> None:
        """Installs the bundle atomically and treats backup cleanup as best effort."""
        backup = self._destination.with_name(
            f"{self._destination.name}.backup-{uuid4().hex}"
        )

        if self._destination.exists():
            self._destination.replace(backup)

        try:
            temporary_root.replace(self._destination)
        except Exception:
            if backup.exists() and not self._destination.exists():
                backup.replace(self._destination)
            raise

        if backup.exists():
            shutil.rmtree(backup, ignore_errors=True)


def parse_arguments() -> argparse.Namespace:
    """Parses command-line options for curated bundle packaging."""
    parser = argparse.ArgumentParser(
        description="Build the complete curated knowledge base bundle."
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    parser.add_argument(
        "--ontology-base-iri",
        required=True,
    )
    return parser.parse_args()


def main() -> None:
    """Builds the curated bundle from the current project data."""
    arguments = parse_arguments()
    project_root = arguments.project_root.resolve()
    destination = project_root / "knowledge_bases" / "curated"
    packaged_path = CuratedKnowledgeBasePackager(
        source=BundleSource(project_root),
        destination=destination,
        ontology_base_iri=arguments.ontology_base_iri,
    ).package()
    print(f"Curated knowledge base bundle created: {packaged_path}")


if __name__ == "__main__":
    main()
``

---

## File: `scripts\synchronize_curated_ontology.py`

``python
from __future__ import annotations

import csv
import json
from pathlib import Path

from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ONTOLOGY_PATH = PROJECT_ROOT / "ontology" / "cuisine.rdf"
DATA_ROOT = PROJECT_ROOT / "data" / "processed"
MANIFEST_PATH = (
    PROJECT_ROOT
    / "knowledge_bases"
    / "curated"
    / "knowledge_base.json"
)


def read_rows(file_name: str) -> list[dict[str, str]]:
    """Loads one processed CSV catalog as dictionaries."""
    path = DATA_ROOT / file_name
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def load_base_iri() -> str:
    """Loads the curated ontology base IRI from the current manifest."""
    document = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    base_iri = document["ontology_base_iri"]

    if "<a " in base_iri or "</a>" in base_iri:
        raise ValueError(
            "The curated ontology_base_iri contains HTML markup."
        )

    return base_iri


def add_individual(
    graph: Graph,
    namespace: Namespace,
    ontology_id: str,
    class_id: str,
    label: str,
) -> None:
    """Adds one named individual and its readable English label."""
    subject = namespace[ontology_id]

    graph.add((subject, RDF.type, OWL.NamedIndividual))
    graph.add((subject, RDF.type, namespace[class_id]))
    graph.add((subject, RDFS.label, Literal(label, lang="en")))


def main() -> None:
    """Synchronizes curated CSV entities and relations into the ontology."""
    base_iri = load_base_iri()
    namespace = Namespace(base_iri)

    graph = Graph()
    graph.parse(ONTOLOGY_PATH, format="xml")
    graph.bind("cuisine", namespace)

    graph.add((namespace.Ingredient, RDF.type, OWL.Class))
    graph.add((namespace.Cuisine, RDF.type, OWL.Class))
    graph.add((namespace.Dish, RDF.type, OWL.Class))
    graph.add((namespace.hasIngredient, RDF.type, OWL.ObjectProperty))
    graph.add((namespace.belongsToCuisine, RDF.type, OWL.ObjectProperty))

    ingredient_rows = read_rows("ingredients.csv")
    cuisine_rows = read_rows("cuisines.csv")
    dish_rows = read_rows("dishes.csv")
    relation_rows = read_rows("dish_ingredients.csv")

    ingredients = {
        row["ingredient_id"]: row
        for row in ingredient_rows
    }
    cuisines = {
        row["cuisine_id"]: row
        for row in cuisine_rows
    }
    dishes = {
        row["dish_id"]: row
        for row in dish_rows
    }

    for row in ingredient_rows:
        class_id = row.get("ingredient_category") or "Ingredient"

        graph.add((namespace[class_id], RDF.type, OWL.Class))
        graph.add(
            (
                namespace[class_id],
                RDFS.subClassOf,
                namespace.Ingredient,
            )
        )

        add_individual(
            graph=graph,
            namespace=namespace,
            ontology_id=row["ontology_id"],
            class_id=class_id,
            label=row["canonical_name"],
        )

    for row in cuisine_rows:
        class_id = row.get("cuisine_group") or "Cuisine"

        graph.add((namespace[class_id], RDF.type, OWL.Class))
        graph.add(
            (
                namespace[class_id],
                RDFS.subClassOf,
                namespace.Cuisine,
            )
        )

        add_individual(
            graph=graph,
            namespace=namespace,
            ontology_id=row["ontology_id"],
            class_id=class_id,
            label=row["name"],
        )

    for row in dish_rows:
        class_id = row.get("dish_category") or "Dish"

        graph.add((namespace[class_id], RDF.type, OWL.Class))
        graph.add(
            (
                namespace[class_id],
                RDFS.subClassOf,
                namespace.Dish,
            )
        )

        add_individual(
            graph=graph,
            namespace=namespace,
            ontology_id=row["ontology_id"],
            class_id=class_id,
            label=row["name"],
        )

        cuisine = cuisines.get(row["cuisine_id"])
        if cuisine is not None:
            graph.add(
                (
                    namespace[row["ontology_id"]],
                    namespace.belongsToCuisine,
                    namespace[cuisine["ontology_id"]],
                )
            )

    for row in relation_rows:
        dish = dishes.get(row["dish_id"])
        ingredient = ingredients.get(row["ingredient_id"])

        if dish is None or ingredient is None:
            continue

        graph.add(
            (
                namespace[dish["ontology_id"]],
                namespace.hasIngredient,
                namespace[ingredient["ontology_id"]],
            )
        )

    graph.serialize(ONTOLOGY_PATH, format="xml")

    print(f"Curated ontology synchronized: {ONTOLOGY_PATH}")
    print(f"RDF triples: {len(graph)}")


if __name__ == "__main__":
    main()
``

---

## File: `scripts\validate_knowledge_base.py`

``python
from __future__ import annotations

import argparse
from pathlib import Path

from cuisine_assistant.knowledge_base import (
    FileKnowledgeBaseValidator,
    JsonKnowledgeBaseManifestLoader,
    KnowledgeBaseConsistencyValidator,
)


def main() -> None:
    """Validates bundle completeness and CSV-RDF cross-file consistency."""
    parser = argparse.ArgumentParser()
    parser.add_argument("bundle_root", type=Path)
    arguments = parser.parse_args()
    bundle = JsonKnowledgeBaseManifestLoader().load(
        arguments.bundle_root / "knowledge_base.json"
    )
    completeness = FileKnowledgeBaseValidator().validate(bundle)
    if not completeness.is_valid:
        for path in completeness.missing_files:
            print(f"MISSING FILE: {path}")
        raise SystemExit(1)
    report = KnowledgeBaseConsistencyValidator().validate(bundle)
    if not report.is_valid:
        for issue in report.issues:
            location = issue.file_name
            if issue.row_number is not None:
                location += f":{issue.row_number}"
            print(f"{issue.code} | {location} | {issue.message}")
        raise SystemExit(1)
    print(f"Knowledge base is consistent: {report.knowledge_base_id}")


if __name__ == "__main__":
    main()
``
