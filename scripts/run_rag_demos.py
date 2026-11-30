from __future__ import annotations

import argparse
from pathlib import Path

from cuisine_assistant.bootstrap import (
    ApplicationSettings,
    build_application_container,
)
from cuisine_assistant.cli.grounded_answer_formatter import (
    GroundedAnswerFormatter,
)
from cuisine_assistant.knowledge_base import (
    JsonKnowledgeBaseManifestLoader,
)


DEMO_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Multi-ingredient dish query (world_cuisines/hybrid)",
        "What dish uses pork and onion?",
    ),
    (
        "Dish + cuisine + multiple ingredients (curated/hybrid)",
        "What Hungarian dish uses chicken and paprika?",
    ),
    (
        "Ingredient-driven dish discovery",
        "Which dish uses lime and soy sauce?",
    ),
    (
        "Ungrounded / out-of-domain guard check",
        "Which Martian dish uses moon dust?",
    ),
)


def build_report(bundle, ask_use_case) -> str:
    """Runs all demonstrations and returns a valid UTF-8 Markdown report."""
    formatter = GroundedAnswerFormatter()
    metadata = bundle.metadata
    sections: list[str] = [
        f"# Grounded RAG Demo Report — `{metadata.knowledge_base_id}`",
        "",
        f"- Knowledge base: **{metadata.name}** (`v{metadata.version}`)",
        f"- Ontology base IRI: `{metadata.ontology_base_iri}`",
        (
            f"- Counts: dishes={metadata.dish_count}, "
            f"ingredients={metadata.ingredient_count}, "
            f"cuisines={metadata.cuisine_count}, "
            f"triples={metadata.triple_count}"
        ),
        "",
    ]

    for index, (label, question) in enumerate(
        DEMO_QUESTIONS,
        start=1,
    ):
        result = ask_use_case.execute(question)
        sections.extend(
            (
                f"## Demo {index}: {label}",
                "",
                f"**Question:** `{question}`",
                "",
                "```text",
                formatter.format(result),
                "```",
                "",
            )
        )

    return "\n".join(sections).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    """Runs reproducible grounded RAG demonstrations for one bundle."""
    parser = argparse.ArgumentParser(
        description=(
            "Run reproducible grounded RAG demonstrations for a "
            "knowledge-base bundle."
        )
    )
    parser.add_argument(
        "--kb",
        default="hybrid",
        choices=(
            "curated",
            "world_cuisines",
            "hybrid",
        ),
        help="Knowledge-base bundle ID under knowledge_bases/.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional UTF-8 Markdown output path.",
    )
    arguments = parser.parse_args(argv)
    project_root = Path(__file__).resolve().parents[1]
    manifest_path = (
        project_root
        / "knowledge_bases"
        / arguments.kb
        / "knowledge_base.json"
    )
    bundle = JsonKnowledgeBaseManifestLoader().load(
        manifest_path
    )
    container = build_application_container(
        bundle=bundle,
        settings=ApplicationSettings(),
    )
    report = build_report(
        bundle,
        container.ask_cuisine_question,
    )
    print(report, end="")

    if arguments.output is not None:
        arguments.output.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        arguments.output.write_text(
            report,
            encoding="utf-8",
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
