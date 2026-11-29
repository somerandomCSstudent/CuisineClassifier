from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import scripts.run_rag_demos as run_rag_demos


class _FakeAskUseCase:
    def __init__(self) -> None:
        self.questions: list[str] = []

    def execute(self, question: str):
        self.questions.append(question)
        return SimpleNamespace(
            answer=SimpleNamespace(
                text=f"Answer for: {question}",
                insufficient_evidence=False,
                citations=(),
            ),
            context=SimpleNamespace(
                sources=(),
                linked_ingredient_ids=(),
                cuisine_id=None,
            ),
        )


class _FakeManifestLoader:
    def __init__(self, bundle) -> None:
        self._bundle = bundle
        self.loaded_paths: list[Path] = []

    def load(self, manifest_path: str | Path):
        self.loaded_paths.append(Path(manifest_path))
        return self._bundle


def test_run_rag_demos_writes_report_and_runs_all_demos(
    tmp_path: Path,
    monkeypatch,
    capsys,
) -> None:
    fake_use_case = _FakeAskUseCase()
    fake_bundle = SimpleNamespace(
        metadata=SimpleNamespace(
            name="Hybrid Cuisine Knowledge Base",
            version="1.0",
            ontology_base_iri="urn:cuisine:hybrid#",
            dish_count=504,
            ingredient_count=928,
            cuisine_count=207,
            triple_count=5481,
        )
    )
    fake_loader = _FakeManifestLoader(fake_bundle)

    monkeypatch.setattr(
        run_rag_demos,
        "JsonKnowledgeBaseManifestLoader",
        lambda: fake_loader,
    )
    monkeypatch.setattr(
        run_rag_demos,
        "build_application_container",
        lambda bundle, settings: SimpleNamespace(
            ask_cuisine_question=fake_use_case
        ),
    )

    output_file = tmp_path / "rag_demo_report.md"
    exit_code = run_rag_demos.main(
        ["--kb", "hybrid", "--output", str(output_file)]
    )

    assert exit_code == 0
    assert len(fake_loader.loaded_paths) == 1
    assert fake_loader.loaded_paths[0].parts[-3:] == (
        "knowledge_bases",
        "hybrid",
        "knowledge_base.json",
    )
    assert len(fake_use_case.questions) == len(run_rag_demos.DEMO_QUESTIONS)

    stdout = capsys.readouterr().out
    assert "# Grounded RAG Demo Report — `hybrid`" in stdout
    assert output_file.is_file()
    written = output_file.read_text(encoding="utf-8")
    assert written.rstrip("\r\n") == stdout.rstrip("\r\n")
    for _, question in run_rag_demos.DEMO_QUESTIONS:
        assert question in written