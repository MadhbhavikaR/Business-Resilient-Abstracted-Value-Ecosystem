"""Footer text service backed by BSML contracts."""

from brave_tui.tui_dashboard.brave_tui_screen_contract_service import required_screen_text


class FooterTextService:
    """Exposes footer user-facing text from BSML."""

    def default_key_hints(self) -> str:
        return required_screen_text("footer-key-hints-default")
