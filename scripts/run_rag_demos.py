from __future__ import annotations

import argparse
from pathlib import Path

from cuisine_assistant.bootstrap import ApplicationSettings, build_application_container
from cuisine_assistant.cli.grounded_answer_formatter import GroundedAnswerFormatter
from cuisine_assistant.knowledge_base import JsonKnowledgeBaseManifestLoader


DEMO_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Multi-relation dish + cuisine + ingredients (world_cuisines/hybrid)",
        "What dish uses pork and onion?",
    ),
    (
        "Curated/hybrid dish + ingredient query",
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run reproducible grounded RAG demonstrations for a knowledge base bundle."
    )
    parser.add_argument(
        "--kb",
        default="hybrid",
        choices=["curated", "world_cuisines", "hybrid"],
        help="Knowledge base bundle ID under knowledge_bases/.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional output Markdown/text file path.",
    )
    args = parser.parse_args(argv)

    project_root = Path(__file__).resolve().parents[1]
    manifest_path = project_root / "knowledge_bases" / args.kb / "knowledge_base.json"

    bundle = JsonKnowledgeBaseManifestLoader().load(manifest_path)
    container = build_application_container(
        bundle=bundle,
        settings=ApplicationSettings(),
    )
    formatter = GroundedAnswerFormatter()

    sections: list[str] = [
        f"# Grounded RAG Demo Report — `{args.kb}`",
        f"- Knowledge base: **{bundle.metadata.name}** (`v{bundle.metadata.version}`)",
        f"- Ontology base IRI: `{bundle.metadata.ontology_base_iri}`",
        f"- Counts: dishes={bundle.metadata.dish_count}, ingredients={bundle.metadata.ingredient_count}, "
        f"cuisines={bundle.metadata.cuisine_count}, triples={bundle.metadata.triple_count}",
        "",
    ]

    for index, (label, question) in enumerate(DEMO_QUESTIONS, start=1):
        result = container.ask_cuisine_question.execute(question)
        formatted = formatter.format(result)
        sections.extend(
            [
                f"## Demo {index}: {label}",
                f"**Question:** `{question}`",
                "",
                "```text",
                formatted,
                "```",
                "",
            ]
        )

    report = "\n".join(sections)
    print(report)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())