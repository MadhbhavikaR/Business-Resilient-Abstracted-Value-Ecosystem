"""Runtime test for the workflow DSL demo across the playground and inter-extension demos."""

from __future__ import annotations

from pathlib import Path

from doubles.extensions.commands import Commands
from doubles.extensions.context import Context
from doubles.extensions.example_extension_loader import load_example_extension_class
from doubles.extensions.fake_app import FakeApp
from doubles.extensions.tui_sdk import TuiSdk


def test_workflow_orchestrates_capabilities_and_persists_summary(tmp_path: Path) -> None:
    hello_world_class = load_example_extension_class(
        "component-playground",
        "component_playground/component_playground.py",
        "ComponentPlaygroundExtension",
    )
    writer_class = load_example_extension_class(
        "inter-extension-communication-demo",
        "inter_extension_communication_demo/inter_extension_communication_demo_ext.py",
        "InterExtensionCommunicationDemoExtension",
    )
    workflow_class = load_example_extension_class(
        "workflow-dsl-demo",
        "workflow_dsl_demo/workflow_dsl_demo_ext.py",
        "WorkflowDslDemoExtension",
    )

    commands = Commands()
    sdk = TuiSdk(commands)
    app = FakeApp()

    hello_world = hello_world_class()
    writer = writer_class()
    workflow = workflow_class()

    hello_world.on_initialize({})
    writer.on_initialize(
        {
            "message": "Workflow hello payload",
            "file_name": "workflow-shared.json",
            "relative_output_dir": str(tmp_path),
        }
    )
    workflow.on_initialize({"default_track": "full"})

    playground_root = Path(__file__).resolve().parents[2] / "component-playground"
    hello_world.run(Context({"tui.sdk": sdk}, root=playground_root))
    examples_root = Path(__file__).resolve().parents[2]
    writer.run(Context({"tui.sdk": sdk}, root=examples_root / "inter-extension-communication-demo"))
    workflow_root = examples_root / "workflow-dsl-demo"
    workflow.provide_services(Context({"tui.sdk": sdk}, root=workflow_root))
    workflow.run(Context({"tui.sdk": sdk}, root=workflow_root))

    start = commands.registered["/workflow-dsl-demo:start"]["handler"]
    opened = start(app, [])
    assert opened == "opened onboarding wizard"
    popup = sdk.runtime.popup_calls[-1]
    submit = popup["on_done"]
    submit({"developer": "Grace", "track": "integration"})

    summary_page = sdk.runtime.workspace_page_calls[-1]
    assert summary_page["title"] == "Workflow Step-by-Step"
    assert "sdk_onboarding" in summary_page["markdown"]
    persisted = sdk.state.get("workflow-dsl-demo", "workflow.last_execution")
    assert isinstance(persisted, dict)
    assert persisted["track"] == "integration"

    summary = commands.registered["/workflow-dsl-demo:summary"]["handler"]
    assert summary(app, []) == "opened workflow summary"
