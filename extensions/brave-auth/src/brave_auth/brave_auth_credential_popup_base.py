"""Shared base for the credential auth popups on the generic workspace screen."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import ClassVar

from brave_tui_sdk.sdk_runtime import TuiSdkRuntime

ResultHandler = Callable[[dict[str, str] | None], None]


class AuthCredentialPopupBase:
    """Open a credential popup, track typed input, and report one result.

    Subclasses set ``KIND``, ``SCREEN_ID``, ``BSML_PATH``, ``TCSS_PATH``, ``MODEL``,
    and ``FIELDS``. ``MODEL`` is a model class with a static ``validate`` method.
    ``FIELDS`` maps each BSML input id to its payload key.

    The result is ``{"auth_type": KIND, **payload}`` on submit, or ``None`` on
    cancel or close.
    """

    KIND: ClassVar[str] = ""
    SCREEN_ID: ClassVar[str] = ""
    BSML_PATH: ClassVar[Path]
    TCSS_PATH: ClassVar[Path]
    MODEL: ClassVar[type]
    FIELDS: ClassVar[Mapping[str, str]] = {}
    KEY_BINDINGS: ClassVar[dict[str, str]] = {"enter": "submit", "escape": "cancel"}

    def __init__(self, runtime: TuiSdkRuntime, on_result: ResultHandler) -> None:
        self._runtime = runtime
        self._on_result = on_result
        self._values: dict[str, str] = {}
        self._feedback = ""
        self._finished = False

    def open(self) -> None:
        """Show the credential screen in the workspace."""
        self._runtime.open_workspace_screen(
            screen_id=self.SCREEN_ID,
            bsml_path=str(self.BSML_PATH),
            tcss_path=str(self.TCSS_PATH),
            model=self._placeholders(),
            on_event=self._on_event,
            key_bindings=self.KEY_BINDINGS,
        )

    def close(self) -> None:
        """Close the screen without reporting a result."""
        self._finished = True
        self._runtime.close_workspace_screen(self.SCREEN_ID)

    def _on_event(self, element_id: str, payload: dict[str, object]) -> None:
        event = str(payload.get("event", ""))
        if element_id == "" and event == "closed":
            if not self._finished:
                self._report(None)
            return
        if event == "change":
            key = self.FIELDS.get(element_id)
            if key is not None:
                self._values[key] = str(payload.get("value") or "")
            return
        if event != "click":
            return
        if element_id == "submit":
            self._submit()
        elif element_id == "cancel":
            self._finish(None)

    def _submit(self) -> None:
        try:
            payload = self.MODEL.validate(self._values)
        except ValueError as exc:
            self._feedback = str(exc)
            self._refresh()
            return
        self._finish({"auth_type": self.KIND, **payload})

    def _finish(self, result: dict[str, str] | None) -> None:
        if self._finished:
            return
        self._report(result)
        self._runtime.close_workspace_screen(self.SCREEN_ID)

    def _report(self, result: dict[str, str] | None) -> None:
        self._finished = True
        self._on_result(result)

    def _placeholders(self) -> dict[str, str]:
        return {"feedback": self._feedback}

    def _refresh(self) -> None:
        self._runtime.update_workspace_screen(self.SCREEN_ID, self._placeholders())
