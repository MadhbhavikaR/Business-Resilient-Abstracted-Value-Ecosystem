"""Tests for framework-level workflow DSL engine."""

import pytest

from brave.core.workflow.workflow_dsl_engine import WorkflowDslEngine


def test_workflow_engine_runs_steps_in_order_and_mutates_context():
    calls: list[str] = []

    def _first(_app, context):
        calls.append("first")
        context["value"] = 1

    def _second(_app, context):
        calls.append("second")
        context["value"] = int(context.get("value", 0)) + 2

    workflow = {
        "steps": [
            {"action": "demo.first"},
            {"action": "demo.second"},
        ]
    }

    engine = WorkflowDslEngine(
        workflow=workflow,
        action_handlers={
            "demo.first": _first,
            "demo.second": _second,
        },
    )

    context = engine.run(app=None, initial_context={"value": 0})

    assert calls == ["first", "second"]
    assert context["value"] == 3


def test_workflow_engine_requires_non_empty_steps():
    engine = WorkflowDslEngine(workflow={}, action_handlers={})

    try:
        engine.run()
    except ValueError as exc:
        assert str(exc) == "workflow.yaml must contain non-empty steps"
    else:  # pragma: no cover - defensive branch
        raise AssertionError("expected ValueError for missing steps")


def test_workflow_engine_rejects_unknown_action():
    engine = WorkflowDslEngine(
        workflow={"steps": [{"action": "missing.action"}]},
        action_handlers={},
    )

    try:
        engine.run()
    except ValueError as exc:
        assert str(exc) == "unsupported workflow action: missing.action"
    else:  # pragma: no cover - defensive branch
        raise AssertionError("expected ValueError for unknown action")


def test_workflow_engine_rejects_non_mapping_step() -> None:
    engine = WorkflowDslEngine(
        workflow={"steps": ["not-a-mapping"]},
        action_handlers={},
    )

    with pytest.raises(ValueError, match="workflow step at index 0 must be a mapping"):
        engine.run()


def test_workflow_engine_rejects_step_without_action() -> None:
    engine = WorkflowDslEngine(
        workflow={"steps": [{"owner": "ext"}]},
        action_handlers={},
    )

    with pytest.raises(ValueError, match="workflow step is missing required 'action'"):
        engine.run()
