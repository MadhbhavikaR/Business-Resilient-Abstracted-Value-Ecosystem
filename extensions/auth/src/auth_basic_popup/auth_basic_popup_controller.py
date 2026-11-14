"""Controller for the basic auth credential popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from auth.auth_credential_popup_base import AuthCredentialPopupBase
from auth_basic_popup.auth_basic_popup_model import AuthBasicPopupModel


class AuthBasicPopupController(AuthCredentialPopupBase):
    """Collect a username and a password for HTTP basic auth."""

    KIND: ClassVar[str] = "basic"
    SCREEN_ID: ClassVar[str] = "auth-basic-screen"
    BSML_PATH: ClassVar[Path] = Path(__file__).with_name("auth_basic_popup.bsml")
    TCSS_PATH: ClassVar[Path] = Path(__file__).with_name("auth_basic_popup.tcss")
    MODEL: ClassVar[type[AuthBasicPopupModel]] = AuthBasicPopupModel
    FIELDS: ClassVar[Mapping[str, str]] = {
        "auth-basic-username": "username",
        "auth-basic-password": "password",
    }
