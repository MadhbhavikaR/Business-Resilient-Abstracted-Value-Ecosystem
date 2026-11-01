"""Tests for workflow definition model module."""

from tui_workflows.step_def import StepDef
from tui_workflows.workflow_definition import WorkflowDefinition


class TestWorkflowDefinition:
    """Verify workflow definition data model behavior."""

    def test_preserves_constructor_values(self) -> None:
        first = StepDef(
            id="auth",
            capability="auth.login",
            owner_extension="ext.auth",
        )
        second = StepDef(
            id="create",
            capability="resource.create",
            owner_extension="ext.resource",
        )

        definition = WorkflowDefinition(
            id="resource.create",
            command="/resource create",
            steps=(first, second),
        )

        assert definition.id == "resource.create"
        assert definition.command == "/resource create"
        assert definition.steps == (first, second)

    def test_keeps_step_order_in_tuple(self) -> None:
        first = StepDef(
            id="validate",
            capability="resource.validate",
            owner_extension="ext.resource",
        )
        second = StepDef(
            id="persist",
            capability="resource.persist",
            owner_extension="ext.resource",
        )

        definition = WorkflowDefinition(
            id="resource.save",
            command="/resource save",
            steps=(first, second),
        )

        assert isinstance(definition.steps, tuple)
        assert [step.id for step in definition.steps] == ["validate", "persist"]
