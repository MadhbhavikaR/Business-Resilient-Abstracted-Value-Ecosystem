"""Controller for the basic auth credential popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from brave_auth.brave_auth_credential_popup_base import AuthCredentialPopupBase
from brave_auth_basic_popup.brave_auth_basic_popup_model import AuthBasicPopupModel


class AuthBasicPopupController(AuthCredentialPopupBase):
    """Collect a username and a password for HTTP basic auth."""

    KIND: ClassVar[str] = "basic"
    SCREEN_ID: ClassVar[str] = "brave-auth-basic-screen"
    BSML_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_basic_popup.bsml")
    TCSS_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_basic_popup.tcss")
    MODEL: ClassVar[type[AuthBasicPopupModel]] = AuthBasicPopupModel
    FIELDS: ClassVar[Mapping[str, str]] = {
        "brave-auth-basic-username": "username",
        "brave-auth-basic-password": "password",
    }
