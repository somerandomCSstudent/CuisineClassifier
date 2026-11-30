from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import scripts.run_rag_demos as run_rag_demos


class _FakeAskUseCase:
    """Records demo questions and returns deterministic grounded results."""

    def __init__(self) -> None:
        self.questions: list[str] = []

    def execute(self, question: str):
        """Returns a deterministic formatted-result fixture."""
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
    """Records manifest paths and returns a configured bundle fixture."""

    def __init__(self, bundle) -> None:
        self._bundle = bundle
        self.loaded_paths: list[Path] = []

    def load(self, manifest_path: str | Path):
        """Records the requested path and returns the configured bundle."""
        self.loaded_paths.append(Path(manifest_path))
        return self._bundle


def _fake_bundle():
    """Creates deterministic bundle metadata for demo-script tests."""
    return SimpleNamespace(
        metadata=SimpleNamespace(
            knowledge_base_id="hybrid",
            name="Hybrid Cuisine Knowledge Base",
            version="1.0",
            ontology_base_iri="urn:cuisine:hybrid#",
            dish_count=504,
            ingredient_count=890,
            cuisine_count=207,
            triple_count=5356,
        )
    )


def _install_fakes(monkeypatch):
    """Installs deterministic manifest and application-container fakes."""
    fake_use_case = _FakeAskUseCase()
    fake_loader = _FakeManifestLoader(_fake_bundle())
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
    return fake_use_case, fake_loader


def test_run_rag_demos_writes_valid_markdown_report(
    tmp_path: Path,
    monkeypatch,
    capsys,
) -> None:
    """Verifies report persistence, Markdown fences, and all demo questions."""
    fake_use_case, fake_loader = _install_fakes(
        monkeypatch
    )
    output_file = tmp_path / "rag_demo_report.md"

    exit_code = run_rag_demos.main(
        [
            "--kb",
            "hybrid",
            "--output",
            str(output_file),
        ]
    )

    assert exit_code == 0
    assert len(fake_loader.loaded_paths) == 1
    assert fake_loader.loaded_paths[0].parts[-3:] == (
        "knowledge_bases",
        "hybrid",
        "knowledge_base.json",
    )
    assert len(fake_use_case.questions) == len(
        run_rag_demos.DEMO_QUESTIONS
    )
    stdout = capsys.readouterr().out
    written = output_file.read_text(encoding="utf-8")
    assert written == stdout
    assert "# Grounded RAG Demo Report — `hybrid`" in written
    assert "```text" in written
    assert "\\hybrid\\" not in written
    assert "\\\\text" not in written

    for _, question in run_rag_demos.DEMO_QUESTIONS:
        assert question in written


def test_run_rag_demos_supports_stdout_only(
    monkeypatch,
    capsys,
) -> None:
    """Verifies the report prints successfully without an output file."""
    fake_use_case, _ = _install_fakes(monkeypatch)

    exit_code = run_rag_demos.main(
        ["--kb", "hybrid"]
    )

    assert exit_code == 0
    assert len(fake_use_case.questions) == len(
        run_rag_demos.DEMO_QUESTIONS
    )
    stdout = capsys.readouterr().out
    assert "# Grounded RAG Demo Report — `hybrid`" in stdout
    assert "```text" in stdout
