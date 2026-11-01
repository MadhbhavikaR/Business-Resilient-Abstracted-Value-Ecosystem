"""CLI commands exposed by workflow screens."""


class WorkflowCliContract:
    """CLI contract surface for workflow screens."""

    COMMANDS = (
        "/workflow-dsl-demo:start",
        "/workflow-dsl-demo:summary",
        "/workflow-dsl-demo:step",
    )
