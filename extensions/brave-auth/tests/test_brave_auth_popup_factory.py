"""Tests for the auth mode popup factory."""

from __future__ import annotations

import pytest

from brave_auth.brave_auth_mode_popup.brave_auth_mode_popup_factory import AuthModePopupFactory


def test_factory_lists_five_kinds() -> None:
    assert set(AuthModePopupFactory.kinds()) == {
        "basic",
        "personal_access_token",
        "authorization_header",
        "environment",
        "client_credentials",
    }


def test_factory_returns_one_cli_per_kind() -> None:
    clis = AuthModePopupFactory.kind_clis()

    assert {cli.kind for cli in clis} == set(AuthModePopupFactory.kinds())


def test_factory_rejects_unknown_kind_without_fallback() -> None:
    with pytest.raises(ValueError, match="fix:") as info:
        AuthModePopupFactory.cli_for("unknown-type")

    assert "unknown auth popup kind 'unknown-type'" in str(info.value)


def test_merged_parameters_lists_each_name_once() -> None:
    names = [param.name for param in AuthModePopupFactory.merged_parameters()]

    assert len(names) == len(set(names))
    assert {"username", "password", "token", "authorization_header"} <= set(names)
