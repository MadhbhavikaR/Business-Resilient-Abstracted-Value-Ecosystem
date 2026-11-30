"""Input events and the expected payload for one credential kind."""

from __future__ import annotations

from brave_auth.brave_auth_credential_popup_base import AuthCredentialPopupBase


class InputCase:
    def __init__(
        self,
        controller_class: type[AuthCredentialPopupBase],
        changes: tuple[tuple[str, str], ...],
        payload: dict[str, str],
        error_text: str,
    ) -> None:
        self.controller_class = controller_class
        self.changes = changes
        self.payload = payload
        self.error_text = error_text
