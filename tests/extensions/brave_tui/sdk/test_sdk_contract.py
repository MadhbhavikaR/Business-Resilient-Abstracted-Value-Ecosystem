"""Contract tests for SDK package namespace."""

import asyncio

from brave_tui_sdk import LIFETIME_STEP, SurfaceDescriptor, WorkflowDefinition
from tui_runtime_pkg.tui_runtime import TuiRuntime


class _WorkspaceApp:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str, str]] = []
        self.layout_calls: list[tuple[str, str, int, str, str]] = []
        self.command_center_visible: bool | None = None

    def render_workspace_markdown(
        self,
        title: str,
        markdown: str,
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self.calls.append((title, markdown, next_command, previous_command))

    def render_workspace_layout(
        self,
        title: str,
        layout: dict[str, object],
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        children = layout.get("children")
        child_count = len(children) if isinstance(children, list) else 0
        self.layout_calls.append(
            (
                title,
                str(layout.get("type", "")),
                child_count,
                next_command,
                previous_command,
            )
        )

    def set_workspace_command_center_visible(self, visible: bool) -> None:
        self.command_center_visible = bool(visible)


def test_sdk_namespaces_cover_approved_methods(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    sdk = runtime.extension_sdk()

    sdk.commands.register("/x", handler=lambda _app, _args: "ok", allow_when_locked=True)
    assert runtime.commands.execute("/x", object(), [], locked_mode=True) == "ok"

    sdk.capabilities.register("ext-a", "cap.a", lambda payload: {"ok": payload.get("k")})
    assert sdk.capabilities.invoke("cap.a", {"k": 1}) == {"ok": 1}

    events: list[str] = []
    unsub = sdk.events.subscribe("*", lambda e: events.append(e.event_type))

    async def _publish() -> None:
        await sdk.events.publish("ext-a", "custom.event", {"x": 1})

    asyncio.run(_publish())
    unsub()
    assert "custom.event" in events

    descriptor = SurfaceDescriptor(
        id="surface-1",
        owner_extension="ext-a",
        title="Surface",
        kind="panel",
        lifetime=LIFETIME_STEP,
    )
    sdk.surfaces.mount(descriptor, host=object(), workflow_id="wf-1")
    assert "surface-1" in sdk.surfaces.list_mounted_ids()
    sdk.surfaces.unmount("surface-1")

    sdk.status.set("ext-a", "left", "tenant:retail", priority=5)
    assert any(item.extension_id == "ext-a" for item in runtime.status_contributions())
    sdk.status.clear("ext-a")
    sdk.status.set_icon(
        extension_id="ext-a",
        icon_id="context",
        icon="🧠",
        value="32k",
        tooltip="Context window size",
        active=True,
        priority=5,
    )
    assert any(item.extension_id == "ext-a" for item in runtime.status_icons())
    sdk.status.clear_icon("ext-a", "context")

    note_id = sdk.notifications.push("info", "ext-a", "hello", action_command="/status")
    assert note_id
    listed = sdk.notifications.list()
    assert len(listed) == 1
    assert listed[0]["action_command"] == "/status"
    assert sdk.notifications.mark_read(note_id) is True
    assert sdk.notifications.mark_unread(note_id) is True

    artifact_id = sdk.artifacts.create("wf-1", "out.txt", b"content")
    assert artifact_id in sdk.artifacts.list_ids("wf-1")

    sdk.state.set("ext-a", "mode", "safe")
    assert sdk.state.get("ext-a", "mode") == "safe"
    sdk.state.clear("ext-a", "mode")
    assert sdk.state.get("ext-a", "mode") is None

    async def _run_empty_workflow() -> None:
        workflow = await sdk.workflow.run(
            WorkflowDefinition(id="wf.empty", command="/wf", steps=tuple()),
            context={"a": 1},
        )
        assert workflow.status == "COMPLETED"

    asyncio.run(_run_empty_workflow())

    app = _WorkspaceApp()
    runtime._active_app = app  # noqa: SLF001 - contract test wiring
    sdk.runtime.show_workspace_markdown_page(
        title="Bounded",
        markdown="# Page",
        next_command="/hello-world:next",
    )
    sdk.runtime.show_workspace_layout_page(
        title="Sectioned",
        layout={
            "type": "container",
            "direction": "horizontal",
            "children": [
                {"type": "text", "value": "left"},
                {"type": "markdown", "value": "right"},
            ],
        },
        next_command="/component-playground:next",
    )
    sdk.runtime.hide_command_center()
    assert app.command_center_visible is False
    sdk.runtime.show_command_center()
    assert app.command_center_visible is True
    assert app.calls == [("Bounded", "# Page", "/hello-world:next", "")]
    assert app.layout_calls == [("Sectioned", "container", 2, "/component-playground:next", "")]

    style_contract = sdk.runtime.style_contract()
    assert style_contract["scope"] == "#workspace"
    assert "command-center" in style_contract["restricted_tokens"]

    violations = sdk.runtime.validate_stylesheet(
        "odcs-contracts",
        "#header { color: red; }\n",
    )
    assert violations
