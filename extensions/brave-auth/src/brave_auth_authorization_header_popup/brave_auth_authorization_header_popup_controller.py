"""Controller for the authorization header auth popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from brave_auth.brave_auth_credential_popup_base import AuthCredentialPopupBase
from brave_auth_authorization_header_popup.brave_auth_authorization_header_popup_model import (
    AuthAuthorizationHeaderPopupModel,
)


class AuthAuthorizationHeaderPopupController(AuthCredentialPopupBase):
    """Collect the full Authorization header value."""

    KIND: ClassVar[str] = "authorization_header"
    SCREEN_ID: ClassVar[str] = "brave-auth-authorization-header-screen"
    BSML_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_authorization_header_popup.bsml")
    TCSS_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_authorization_header_popup.tcss")
    MODEL: ClassVar[type[AuthAuthorizationHeaderPopupModel]] = AuthAuthorizationHeaderPopupModel
    FIELDS: ClassVar[Mapping[str, str]] = {
        "brave-auth-authorization-header-value": "authorization_header",
    }
