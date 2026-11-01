"""Factory for auth mode popup screens."""

from __future__ import annotations

from threading import Event

from auth_authorization_header_popup_screen import AuthAuthorizationHeaderPopupScreen
from auth_popup_screens import ModalScreen
from auth_basic_popup_screen import AuthBasicPopupScreen
from auth_client_credentials_popup_screen import AuthClientCredentialsPopupScreen
from auth_environment_popup_screen import AuthEnvironmentPopupScreen
from auth_personal_access_token_popup_screen import AuthPersonalAccessTokenPopupScreen


class AuthModePopupFactory:
    """Creates the auth popup screen implementation for each auth mode."""

    @staticmethod
    def build_auth_mode_popup(
        auth_type: str,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> ModalScreen[None]:
        normalized = str(auth_type or "").strip().lower()
        if normalized == "basic":
            return AuthBasicPopupScreen(provider, message, result_holder, done_event)
        if normalized == "bearer":
            normalized = "authorization_header"
        if normalized == "personal_access_token":
            return AuthPersonalAccessTokenPopupScreen(
                provider,
                message,
                result_holder,
                done_event,
            )
        if normalized == "authorization_header":
            return AuthAuthorizationHeaderPopupScreen(
                provider,
                message,
                result_holder,
                done_event,
            )
        if normalized == "environment":
            return AuthEnvironmentPopupScreen(provider, message, result_holder, done_event)
        if normalized == "client_credentials":
            return AuthClientCredentialsPopupScreen(
                provider,
                message,
                result_holder,
                done_event,
            )
        return AuthAuthorizationHeaderPopupScreen(provider, message, result_holder, done_event)


build_auth_mode_popup = AuthModePopupFactory.build_auth_mode_popup
