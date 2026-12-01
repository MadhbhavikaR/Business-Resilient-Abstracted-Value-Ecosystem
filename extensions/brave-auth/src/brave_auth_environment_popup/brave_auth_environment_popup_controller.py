"""Controller for the environment auth popup workspace screen."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from brave_auth.brave_auth_credential_popup_base import AuthCredentialPopupBase
from brave_auth_environment_popup.brave_auth_environment_popup_model import AuthEnvironmentPopupModel


class AuthEnvironmentPopupController(AuthCredentialPopupBase):
    """Confirm the environment auth mode. The popup takes no input."""

    KIND: ClassVar[str] = "environment"
    SCREEN_ID: ClassVar[str] = "brave-auth-environment-screen"
    BSML_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_environment_popup.bsml")
    TCSS_PATH: ClassVar[Path] = Path(__file__).with_name("brave_auth_environment_popup.tcss")
    MODEL: ClassVar[type[AuthEnvironmentPopupModel]] = AuthEnvironmentPopupModel
