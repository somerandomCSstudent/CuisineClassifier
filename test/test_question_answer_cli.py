from __future__ import annotations

from types import SimpleNamespace

from cuisine_assistant.cli.console import ConsoleApplication


class StubUseCase:
    """Captures one CLI input and returns a configured result."""

    def __init__(self, result) -> None:
        self.result = result
        self.received_input: str | None = None

    def execute(self, user_input: str):
        """Stores the input and returns the configured result."""
        self.received_input = user_input
        return self.result


class StubFormatter:
    """Returns fixed text and captures the formatted result."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.received = None

    def format(self, result):
        """Stores the result and returns fixed formatted text."""
        self.received = result
        return self.text


def create_application(
    *,
    qa_use_case=None,
    qa_formatter=None,
    inference_use_case=None,
    inference_formatter=None,
) -> ConsoleApplication:
    """Creates a console application with configurable QA components."""
    return ConsoleApplication(
        knowledge_base=SimpleNamespace(
            name="Test KB",
            version="1.0",
        ),
        link_ingredients=SimpleNamespace(),
        classify_recipe=SimpleNamespace(),
        recommend_dishes=SimpleNamespace(),
        search_recipes=SimpleNamespace(),
        ask_cuisine_question=(
            qa_use_case or SimpleNamespace()
        ),
        explain_semantic_inference=(
            inference_use_case or SimpleNamespace()
        ),
        link_formatter=SimpleNamespace(),
        classification_formatter=SimpleNamespace(),
        recommendation_formatter=SimpleNamespace(),
        recipe_search_formatter=SimpleNamespace(),
        grounded_answer_formatter=(
            qa_formatter or SimpleNamespace()
        ),
        semantic_inference_formatter=(
            inference_formatter or SimpleNamespace()
        ),
    )


def test_cli_option_five_runs_grounded_question_answering(
    monkeypatch,
    capsys,
) -> None:
    """Verifies menu option five sends the question through the QA pipeline."""
    qa_result = SimpleNamespace()
    qa_use_case = StubUseCase(qa_result)
    qa_formatter = StubFormatter(
        "Grounded answer [D1]"
    )

    inputs = iter(
        (
            "5",
            "What dish uses paprika?",
            "7",
        )
    )

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    application = create_application(
        qa_use_case=qa_use_case,
        qa_formatter=qa_formatter,
    )

    application.run()

    output = capsys.readouterr().out

    assert (
        "5. Ask a grounded cuisine question"
        in output
    )
    assert "6. Explain semantic inference" in output
    assert "7. Exit" in output
    assert "Grounded answer [D1]" in output
    assert qa_use_case.received_input == (
        "What dish uses paprika?"
    )
    assert qa_formatter.received is qa_result


def test_cli_option_six_explains_semantic_inference(
    monkeypatch,
    capsys,
) -> None:
    """Verifies menu option six explains semantic inference for one dish."""
    inference_result = SimpleNamespace()
    inference_use_case = StubUseCase(
        inference_result
    )
    inference_formatter = StubFormatter(
        "Semantic inference explanation"
    )

    inputs = iter(
        (
            "6",
            "Chicken Paprikash",
            "7",
        )
    )

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    application = create_application(
        inference_use_case=inference_use_case,
        inference_formatter=inference_formatter,
    )

    application.run()

    output = capsys.readouterr().out

    assert "6. Explain semantic inference" in output
    assert "Semantic inference explanation" in output
    assert inference_use_case.received_input == (
        "Chicken Paprikash"
    )
    assert (
        inference_formatter.received
        is inference_result
    )


def test_cli_option_seven_exits_application(
    monkeypatch,
    capsys,
) -> None:
    """Verifies menu option seven exits without invoking a use case."""
    inputs = iter(("7",))

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(inputs),
    )

    application = create_application()

    application.run()

    output = capsys.readouterr().out

    assert "7. Exit" in output