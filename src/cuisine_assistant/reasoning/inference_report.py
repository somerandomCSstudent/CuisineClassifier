from __future__ import annotations
import csv
from pathlib import Path
from cuisine_assistant.reasoning.models import InferredFact


class CsvInferenceReportRepository:
    """Persists deterministic inference provenance in CSV."""

    FIELDS = (
        "fact_id",
        "rule_id",
        "subject_id",
        "predicate",
        "object_id",
        "supporting_facts",
    )

    def write(self, path, facts):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=self.FIELDS)
            writer.writeheader()
            for f in facts:
                writer.writerow(
                    {
                        "fact_id": f.fact_id,
                        "rule_id": f.rule_id,
                        "subject_id": f.subject_id,
                        "predicate": f.predicate,
                        "object_id": f.object_id,
                        "supporting_facts": " || ".join(f.supporting_facts),
                    }
                )

    def read(self, path):
        target = Path(path)
        if not target.is_file():
            return ()
        with target.open(encoding="utf-8-sig", newline="") as source:
            return tuple(
                InferredFact(
                    r["fact_id"],
                    r["rule_id"],
                    r["subject_id"],
                    r["predicate"],
                    r["object_id"],
                    tuple(
                        x.strip()
                        for x in r["supporting_facts"].split("||")
                        if x.strip()
                    ),
                )
                for r in csv.DictReader(source)
            )
