"""Base auth mode popup screen contract."""

from __future__ import annotations

from threading import Event

from auth_popup_screens import Key, ModalScreen, Static


class _AuthModePopupScreen(ModalScreen[None]):
    """Shared base for auth mode popup forms."""

    def __init__(
        self,
        *,
        screen_id: str,
        auth_type: str,
        provider: str,
        message: str,
        result_holder: dict[str, str],
        done_event: Event,
    ) -> None:
        super().__init__(id=screen_id)
        self._auth_type = auth_type
        self._provider = provider.strip() or "provider"
        self._message = message.strip()
        self._result_holder = result_holder
        self._done_event = done_event

    def _cancel(self) -> None:
        self._result_holder.clear()
        self._result_holder["cancelled"] = "true"
        self._done_event.set()
        self.dismiss(None)

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if key == "escape":
            self._cancel()
            event.stop()
            return
        if key == "enter" and self._submit_form():
            event.stop()

    def _submit_form(self) -> bool:
        raise NotImplementedError

    def _feedback(self, text: str) -> None:
        self.query_one("#auth-mode-feedback", Static).update(text)

    def _complete(self, **payload: str) -> bool:
        self._result_holder.clear()
        self._result_holder["auth_type"] = self._auth_type
        for key, value in payload.items():
            if str(value).strip():
                self._result_holder[key] = str(value).strip()
        self._done_event.set()
        self.dismiss(None)
        return True
