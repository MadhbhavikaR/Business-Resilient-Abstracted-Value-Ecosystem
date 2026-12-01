"""Controller for the client credentials auth popup workspace screen."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from brave_auth.brave_auth_credential_popup_base import AuthCredentialPopupBase
from brave_auth_client_credentials_popup.brave_auth_client_credentials_popup_model import (
    AuthClientCredentialsPopupModel,
)


class AuthClientCredentialsPopupController(AuthCredentialPopupBase):
    """Confirm the client credentials auth mode. The popup takes no input."""

    KIND: ClassVar[str] = "client_credentials"
    SCREEN_ID: ClassVar[str] = "brave-auth-client-credentials-screen"
    BSML_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_client_credentials_popup.bsml")
    TCSS_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_client_credentials_popup.tcss")
    MODEL: ClassVar[type[AuthClientCredentialsPopupModel]] = AuthClientCredentialsPopupModel
