"""Runtime tests for the inter-extension communication demo."""

from __future__ import annotations

from pathlib import Path

from doubles.extensions.commands import Commands
from doubles.extensions.context import Context
from doubles.extensions.example_extension_loader import load_example_extension_class
from doubles.extensions.fake_app import FakeApp
from doubles.extensions.tui_sdk import TuiSdk


def test_inter_extension_demo_exposes_path_and_read_capabilities(tmp_path: Path) -> None:
    demo_class = load_example_extension_class(
        "inter-extension-communication-demo",
        "inter_extension_communication_demo/inter_extension_communication_demo_ext.py",
        "InterExtensionCommunicationDemoExtension",
    )
    demo = demo_class()
    demo.on_initialize(
        {
            "message": "Hello from writer",
            "file_name": "shared.json",
            "relative_output_dir": str(tmp_path),
        }
    )
    commands = Commands()
    sdk = TuiSdk(commands)
    outputs = demo.run(Context({"tui.sdk": sdk}, root=Path(__file__).resolve().parents[1]))
    assert outputs == []
    assert "/inter-extension-demo:screen" in commands.registered
    path_payload = sdk.capabilities.invoke("inter.demo.path", {})
    read_payload = sdk.capabilities.invoke("inter.demo.read", {})
    assert path_payload["message"] == "Hello from writer"
    assert str(tmp_path) in path_payload["path"]
    assert read_payload["message"] == "Hello from writer"
    assert "generated_at" in read_payload
    assert "preview" in read_payload

    screen_handler = commands.registered["/inter-extension-demo:screen"]["handler"]
    message = screen_handler(FakeApp(), [])
    assert message == "rendered inter-extension demo screen"
    rendered = sdk.runtime.workspace_page_calls[-1]
    assert rendered["title"] == "Inter-Extension Demo Screen"
    layout = rendered["layout"]
    assert layout["type"] == "bsml"
    assert "<accordion" in layout["value"]
    assert "<tabs" in layout["value"]
