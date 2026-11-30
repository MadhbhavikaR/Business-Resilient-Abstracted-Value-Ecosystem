"""Contract tests for the TUI SDK facade attribute errors."""

import logging
import sys

import pytest
from brave_tui_sdk.extension_sdk import TuiExtensionSdk

from doubles.brave_tui_sdk.fake_runtime import FakeRuntime
from doubles.brave_tui_sdk.workspace_runtime import WorkspaceRuntime


def test_facade_runtime_namespace_exposes_runtime_methods():
    sdk = TuiExtensionSdk(FakeRuntime())

    assert callable(sdk.runtime.register_prefix_completer)
    assert callable(sdk.runtime.register_input_prefix)


def test_facade_canvas_namespace_delegates_mermaid_rendering_to_runtime():
    class _Canvas:
        def render_mermaid(self, source, **options):
            return f"{source}|{options['direction']}"

    runtime = FakeRuntime()
    runtime.canvas = _Canvas()
    sdk = TuiExtensionSdk(runtime)

    assert sdk.canvas.render_mermaid("flowchart LR", direction="TB") == "flowchart LR|TB"


def test_facade_canvas_namespace_forwards_viewer_and_attach_to_runtime():
    class _Canvas:
        def __init__(self):
            self.calls = []

        def open_viewer(self, source, **options):
            self.calls.append(("open_viewer", source, options))

        def attach_diagram(self, screen_id, element_id, source, **options):
            self.calls.append(("attach_diagram", screen_id, element_id, source, options))

    runtime = FakeRuntime()
    runtime.canvas = _Canvas()
    sdk = TuiExtensionSdk(runtime)

    sdk.canvas.open_viewer("flowchart LR", zoom="compact")
    sdk.canvas.attach_diagram("screen", "diagram", "flowchart LR", direction="TB")

    assert runtime.canvas.calls == [
        (
            "open_viewer",
            "flowchart LR",
            {
                "direction": "source",
                "ascii_only": False,
                "theme": "default",
                "zoom": "compact",
                "width": None,
                "height": None,
            },
        ),
        (
            "attach_diagram",
            "screen",
            "diagram",
            "flowchart LR",
            {
                "direction": "TB",
                "ascii_only": False,
                "theme": "default",
                "zoom": "auto",
                "width": None,
                "height": None,
            },
        ),
    ]


def test_facade_hints_sdk_runtime_for_runtime_method():
    sdk = TuiExtensionSdk(FakeRuntime())

    with pytest.raises(AttributeError, match=r"Use 'sdk\.runtime\.register_prefix_completer'"):
        _ = sdk.register_prefix_completer


def test_facade_forwards_owner_to_workspace_pages():
    runtime = WorkspaceRuntime()
    sdk = TuiExtensionSdk(runtime, owner="lcap-sttm")

    sdk.runtime.show_workspace_markdown_page(title="Page", markdown="# x")

    assert runtime.owners == ["lcap-sttm"]


def test_facade_without_owner_passes_no_label():
    runtime = WorkspaceRuntime()
    sdk = TuiExtensionSdk(runtime)

    sdk.runtime.show_workspace_markdown_page(title="Page", markdown="# x")

    assert runtime.owners == [None]


def test_facade_unknown_attribute_keeps_plain_error():
    sdk = TuiExtensionSdk(FakeRuntime())

    with pytest.raises(AttributeError, match=r"object has no attribute 'no_such_method'") as info:
        _ = sdk.no_such_method
    assert "Use 'sdk.runtime" not in str(info.value)
    assert "(loaded from " in str(info.value)


def test_facade_logs_install_name_when_devtools_missing(monkeypatch, caplog):
    monkeypatch.setitem(sys.modules, "brave_tui_devtools_sdk", None)

    with caplog.at_level(logging.INFO, logger="brave_tui_sdk.extension_sdk"):
        sdk = TuiExtensionSdk(FakeRuntime())

    assert not hasattr(sdk, "devtools")
    assert "brave-tui-devtools-sdk is not installed" in caplog.text
