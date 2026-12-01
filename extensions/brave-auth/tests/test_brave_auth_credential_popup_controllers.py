"""Tests for the credential auth popup controllers on the generic workspace screen."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar
from unittest.mock import MagicMock

import pytest
from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator
from brave_tui_sdk.parser.bsml_xml import parse_bsml_root
from brave_tui_sdk.sdk_runtime import TuiSdkRuntime

from brave_auth_authorization_header_popup.brave_auth_authorization_header_popup_controller import (
    AuthAuthorizationHeaderPopupController,
)
from brave_auth_basic_popup.brave_auth_basic_popup_controller import AuthBasicPopupController
from brave_auth_client_credentials_popup.brave_auth_client_credentials_popup_controller import (
    AuthClientCredentialsPopupController,
)
from brave_auth.brave_auth_credential_popup_base import AuthCredentialPopupBase
from brave_auth_environment_popup.brave_auth_environment_popup_controller import (
    AuthEnvironmentPopupController,
)
from brave_auth_personal_access_token_popup.brave_auth_personal_access_token_popup_controller import (
    AuthPersonalAccessTokenPopupController,
)
from doubles.extensions.brave_auth.input_case import InputCase

_ALL_CONTROLLERS = (
    AuthBasicPopupController,
    AuthPersonalAccessTokenPopupController,
    AuthAuthorizationHeaderPopupController,
    AuthEnvironmentPopupController,
    AuthClientCredentialsPopupController,
)


def _controller(
    controller_class: type[AuthCredentialPopupBase],
) -> tuple[AuthCredentialPopupBase, MagicMock, list[dict[str, str] | None]]:
    runtime = MagicMock(spec=TuiSdkRuntime)
    results: list[dict[str, str] | None] = []
    return controller_class(runtime, results.append), runtime, results


def _click(controller: AuthCredentialPopupBase, element_id: str) -> None:
    controller._on_event(element_id, {"event": "click"})


def _change(controller: AuthCredentialPopupBase, element_id: str, value: str) -> None:
    controller._on_event(element_id, {"event": "change", "value": value})


_CASES: ClassVar[list[InputCase]] = [
    InputCase(
        AuthBasicPopupController,
        (("brave-auth-basic-username", "alice"), ("brave-auth-basic-password", "pw")),
        {"auth_type": "basic", "username": "alice", "password": "pw"},
        "basic auth requires username and password",
    ),
    InputCase(
        AuthPersonalAccessTokenPopupController,
        (("brave-auth-pat-token", "tok"),),
        {"auth_type": "personal_access_token", "token": "tok"},
        "personal access token is required",
    ),
    InputCase(
        AuthAuthorizationHeaderPopupController,
        (("brave-auth-authorization-header-value", "Bearer x"),),
        {"auth_type": "authorization_header", "authorization_header": "Bearer x"},
        "authorization header value is required",
    ),
]


@pytest.mark.parametrize("controller_class", _ALL_CONTROLLERS)
def test_open_passes_screen_paths_and_feedback_placeholder(
    controller_class: type[AuthCredentialPopupBase],
) -> None:
    controller, runtime, _ = _controller(controller_class)

    controller.open()

    kwargs = runtime.open_workspace_screen.call_args.kwargs
    assert kwargs["screen_id"] == controller_class.SCREEN_ID
    assert Path(kwargs["bsml_path"]).is_file()
    assert Path(kwargs["tcss_path"]).is_file()
    assert kwargs["model"] == {"feedback": ""}
    assert kwargs["key_bindings"] == {"enter": "submit", "escape": "cancel"}


@pytest.mark.parametrize("controller_class", _ALL_CONTROLLERS)
def test_bsml_screen_root_matches_screen_id_and_is_schema_valid(
    controller_class: type[AuthCredentialPopupBase],
) -> None:
    markup = Path(controller_class.BSML_PATH).read_text(encoding="utf-8")
    root = parse_bsml_root(markup)

    assert root.get("id") == controller_class.SCREEN_ID
    BsmlSchemaValidator(create_default_registry()).validate_screen_document(markup)


@pytest.mark.parametrize("case", _CASES, ids=lambda case: case.controller_class.KIND)
def test_input_changes_are_submitted_as_payload(case: InputCase) -> None:
    controller, runtime, results = _controller(case.controller_class)
    controller.open()

    for element_id, value in case.changes:
        _change(controller, element_id, value)
    _click(controller, "submit")

    assert results == [case.payload]
    runtime.close_workspace_screen.assert_called_once_with(case.controller_class.SCREEN_ID)


@pytest.mark.parametrize("case", _CASES, ids=lambda case: case.controller_class.KIND)
def test_missing_input_shows_fix_feedback_and_keeps_screen_open(case: InputCase) -> None:
    controller, runtime, results = _controller(case.controller_class)
    controller.open()

    _click(controller, "submit")

    assert results == []
    runtime.close_workspace_screen.assert_not_called()
    feedback = runtime.update_workspace_screen.call_args.args[1]["feedback"]
    assert case.error_text in feedback
    assert "fix:" in feedback


@pytest.mark.parametrize(
    "controller_class",
    [AuthEnvironmentPopupController, AuthClientCredentialsPopupController],
)
def test_input_free_popups_submit_their_kind(controller_class: type[AuthCredentialPopupBase]) -> None:
    controller, runtime, results = _controller(controller_class)
    controller.open()

    _click(controller, "submit")

    assert results == [{"auth_type": controller_class.KIND}]
    runtime.close_workspace_screen.assert_called_once_with(controller_class.SCREEN_ID)


@pytest.mark.parametrize("controller_class", _ALL_CONTROLLERS)
def test_cancel_reports_none_and_closes_screen(
    controller_class: type[AuthCredentialPopupBase],
) -> None:
    controller, runtime, results = _controller(controller_class)
    controller.open()

    _click(controller, "cancel")

    assert results == [None]
    runtime.close_workspace_screen.assert_called_once_with(controller_class.SCREEN_ID)


@pytest.mark.parametrize("controller_class", _ALL_CONTROLLERS)
def test_host_close_reports_none_once_without_closing_again(
    controller_class: type[AuthCredentialPopupBase],
) -> None:
    controller, runtime, results = _controller(controller_class)
    controller.open()

    controller._on_event("", {"event": "closed"})
    controller._on_event("", {"event": "closed"})
    _click(controller, "submit")

    assert results == [None]
    runtime.close_workspace_screen.assert_not_called()


def test_change_for_unknown_element_is_ignored() -> None:
    controller, _, results = _controller(AuthBasicPopupController)
    controller.open()

    _change(controller, "not-a-field", "value")
    _click(controller, "submit")

    assert results == []


def test_every_controller_declares_a_model_with_validate() -> None:
    for controller in _ALL_CONTROLLERS:
        assert callable(controller.MODEL.validate), controller.__name__


def test_popup_kinds_are_unique() -> None:
    kinds = [controller.KIND for controller in _ALL_CONTROLLERS]

    assert len(kinds) == len(set(kinds))
