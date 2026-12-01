"""Controller for the personal access token auth popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from brave_auth.brave_auth_credential_popup_base import AuthCredentialPopupBase
from brave_auth_personal_access_token_popup.brave_auth_personal_access_token_popup_model import (
    AuthPersonalAccessTokenPopupModel,
)


class AuthPersonalAccessTokenPopupController(AuthCredentialPopupBase):
    """Collect a personal access token for the provider."""

    KIND: ClassVar[str] = "personal_access_token"
    SCREEN_ID: ClassVar[str] = "brave-auth-personal-access-token-screen"
    BSML_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_personal_access_token_popup.bsml")
    TCSS_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_personal_access_token_popup.tcss")
    MODEL: ClassVar[type[AuthPersonalAccessTokenPopupModel]] = AuthPersonalAccessTokenPopupModel
    FIELDS: ClassVar[Mapping[str, str]] = {"brave-auth-pat-token": "token"}
