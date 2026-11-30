from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.widgets import Static


class _GenericModal(ModalScreen[None]):
    def compose(self) -> ComposeResult:
        yield Static("Generic popup", id="generic-popup-label")
