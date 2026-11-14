"""Contract tests for the TUI SDK facade attribute errors."""

import pytest
from brave_tui_sdk.extension_sdk import TuiExtensionSdk

from doubles.brave_tui_sdk.fake_runtime import FakeRuntime
from doubles.brave_tui_sdk.workspace_runtime import WorkspaceRuntime


def test_facade_runtime_namespace_exposes_runtime_methods():
    sdk = TuiExtensionSdk(FakeRuntime())

    assert callable(sdk.runtime.register_prefix_completer)
    assert callable(sdk.runtime.register_input_prefix)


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
