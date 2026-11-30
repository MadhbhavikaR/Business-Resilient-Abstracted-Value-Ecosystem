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


def test_plain_text_is_unchanged() -> None:
    assert TemplateRenderer().render("no expressions here", _SCOPE) == "no expressions here"
