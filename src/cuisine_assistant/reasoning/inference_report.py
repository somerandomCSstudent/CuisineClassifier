from __future__ import annotations

import csv
from pathlib import Path

from cuisine_assistant.reasoning.models import InferredFact


_REPORT_FIELDS = (
    "fact_id",
    "rule_id",
    "subject_id",
    "predicate",
    "object_id",
    "supporting_facts",
)


class CsvInferenceReportRepository:
    """Reads and writes deterministic inferred-fact provenance reports."""

    def write(
        self,
        path: str | Path,
        facts: tuple[InferredFact, ...],
    ) -> None:
        """Writes inferred fact provenance as UTF-8 CSV."""
        target_path = Path(path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with target_path.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=_REPORT_FIELDS)
            writer.writeheader()
            for fact in facts:
                writer.writerow(
                    {
                        "fact_id": fact.fact_id,
                        "rule_id": fact.rule_id,
                        "subject_id": fact.subject_id,
                        "predicate": fact.predicate,
                        "object_id": fact.object_id,
                        "supporting_facts": " | ".join(
                            fact.supporting_facts
                        ),
                    }
                )

    def load(self, path: str | Path) -> tuple[InferredFact, ...]:
        """Loads inferred fact provenance from CSV when the report exists."""
        source_path = Path(path)
        if not source_path.is_file():
            return ()
        with source_path.open(
            encoding="utf-8-sig",
            newline="",
        ) as source:
            rows = csv.DictReader(source)
            return tuple(
                InferredFact(
                    fact_id=row["fact_id"].strip(),
                    rule_id=row["rule_id"].strip(),
                    subject_id=row["subject_id"].strip(),
                    predicate=row["predicate"].strip(),
                    object_id=row["object_id"].strip(),
                    supporting_facts=tuple(
                        value.strip()
                        for value in row["supporting_facts"].split("|")
                        if value.strip()
                    ),
                )
                for row in rows
            )
