"""Tests for the generic workspace screen contract on TuiSdkRuntime."""

from __future__ import annotations

import pytest

from brave_tui_sdk.sdk_runtime import TuiSdkRuntime


class _FakeHost:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, object]]] = []

    def open_workspace_screen(self, **kwargs) -> None:
        self.calls.append(("open_workspace_screen", kwargs))

    def update_workspace_screen(self, **kwargs) -> None:
        self.calls.append(("update_workspace_screen", kwargs))

    def close_workspace_screen(self, **kwargs) -> None:
        self.calls.append(("close_workspace_screen", kwargs))

    def copy_text_to_clipboard(self, text: str) -> None:
        self.calls.append(("copy_text_to_clipboard", {"text": text}))


def test_open_workspace_screen_passes_owner_and_copies_key_bindings():
    host = _FakeHost()
    sdk = TuiSdkRuntime(host, owner="auth")
    events: list[tuple[str, dict[str, object]]] = []

    sdk.open_workspace_screen(
        screen_id="auth-device",
        bsml_path="/tmp/device.bsml",
        tcss_path="/tmp/device.tcss",
        model={"user_code": "ABCD-1234"},
        on_event=lambda element, payload: events.append((element, payload)),
        key_bindings={"c": "copy-code"},
    )

    name, kwargs = host.calls[0]
    assert name == "open_workspace_screen"
    assert kwargs["screen_id"] == "auth-device"
    assert kwargs["owner"] == "auth"
    assert kwargs["key_bindings"] == {"c": "copy-code"}
    assert kwargs["model"] == {"user_code": "ABCD-1234"}


def test_open_workspace_screen_defaults_key_bindings_to_empty_dict():
    host = _FakeHost()
    sdk = TuiSdkRuntime(host, owner="auth")

    sdk.open_workspace_screen(
        screen_id="s",
        bsml_path="b",
        tcss_path="t",
        model={},
        on_event=lambda element, payload: None,
    )

    assert host.calls[0][1]["key_bindings"] == {}


def test_update_close_and_copy_delegate_to_host():
    host = _FakeHost()
    sdk = TuiSdkRuntime(host, owner="auth")

    sdk.update_workspace_screen("s", {"x": "1"})
    sdk.close_workspace_screen("s")
    sdk.copy_text_to_clipboard("ABCD-1234")

    assert host.calls == [
        ("update_workspace_screen", {"screen_id": "s", "model": {"x": "1"}}),
        ("close_workspace_screen", {"screen_id": "s"}),
        ("copy_text_to_clipboard", {"text": "ABCD-1234"}),
    ]


@pytest.mark.parametrize(
    ("call", "method"),
    [
        (lambda sdk: sdk.update_workspace_screen("s", {}), "update_workspace_screen"),
        (lambda sdk: sdk.close_workspace_screen("s"), "close_workspace_screen"),
        (lambda sdk: sdk.copy_text_to_clipboard("x"), "copy_text_to_clipboard"),
    ],
)
def test_missing_host_method_raises_with_fix_line(call, method):
    sdk = TuiSdkRuntime(object(), owner="auth")

    with pytest.raises(RuntimeError, match=f"no method '{method}'") as info:
        call(sdk)

    assert "fix:" in str(info.value)
