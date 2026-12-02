"""Template rendering: embedded expressions, nested values, and types."""

import pytest
from brave_workflows.workflow.brave_workflows_template_renderer import TemplateRenderer

_SCOPE = {"inputs": {"topic": "BRAVE", "count": 3}, "steps": {"draft": {"data": {"title": "T"}}}}


@pytest.mark.parametrize(
    ("template", "expected"),
    [
        ("${ .inputs.topic }", "BRAVE"),
        ("Write about ${ .inputs.topic } now", "Write about BRAVE now"),
        ("${ .steps.draft.data.title }", "T"),
        ("${ .inputs.count }", 3),
    ],
)
def test_expressions_resolve(template: str, expected: object) -> None:
    assert TemplateRenderer().render(template, _SCOPE) == expected


def test_nested_dicts_and_lists_are_rendered() -> None:
    value = {
        "prompt": "Topic ${ .inputs.topic }",
        "schema": {"required": ["title"], "enum": ["${ .inputs.topic }"]},
        "items": ["${ .steps.draft.data.title }", 7, True],
    }

    rendered = TemplateRenderer().render(value, _SCOPE)

    assert rendered == {
        "prompt": "Topic BRAVE",
        "schema": {"required": ["title"], "enum": ["BRAVE"]},
        "items": ["T", 7, True],
    }



def test_spec_runtime_variables_are_available_to_jq() -> None:
    scope = {
        "context": {"answer": 42},
        "input": {"message": "hello"},
        "task": {"name": "consume"},
        "workflow": {"definition": {"document": {"name": "sample"}}},
        "runtime": {"name": "BRAVE", "version": "2.0.0"},
        "item": "first",
    }
    renderer = TemplateRenderer()

    assert renderer.render("${ $context.answer }", scope) == 42
    assert renderer.render("${ $input.message }", scope) == "hello"
    assert renderer.render("${ $task.name }", scope) == "consume"
    assert renderer.render("${ $workflow.definition.document.name }", scope) == "sample"
    assert renderer.render("${ $runtime.version }", scope) == "2.0.0"
    assert renderer.render("${ $item }", scope) == "first"


def test_plain_text_is_unchanged() -> None:
    assert TemplateRenderer().render("no expressions here", _SCOPE) == "no expressions here"


def test_jq_filter_and_arithmetic_expressions_are_evaluated() -> None:
    renderer = TemplateRenderer()

    assert renderer.render("${ .inputs.count + 1 }", _SCOPE) == 4
    assert renderer.render("${ .inputs | keys | sort }", _SCOPE) == ["count", "topic"]


def test_jq_object_and_array_expressions_preserve_json_types() -> None:
    renderer = TemplateRenderer()

    assert renderer.render("${ {topic: .inputs.topic, count: .inputs.count} }", _SCOPE) == {
        "topic": "BRAVE",
        "count": 3,
    }
    assert renderer.render("${ [.inputs.topic, .inputs.count] }", _SCOPE) == ["BRAVE", 3]


def test_jq_expression_with_no_result_fails_in_strict_mode() -> None:
    from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

    with pytest.raises(WorkflowError, match="produced no result"):
        TemplateRenderer().render("${ empty }", _SCOPE)


def test_unterminated_expression_fails() -> None:
    from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

    with pytest.raises(WorkflowError, match="unterminated runtime expression"):
        TemplateRenderer().render("${ .inputs.topic", _SCOPE)
