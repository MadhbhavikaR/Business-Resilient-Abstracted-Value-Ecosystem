"""Header text service backed by BSML contracts."""

from brave_tui.tui_dashboard.brave_tui_screen_contract_service import required_screen_text


class HeaderTextService:
    """Exposes header user-facing text from BSML."""

    def brand(self) -> str:
        return required_screen_text("header-brand")

    def subtitle(self) -> str:
        return required_screen_text("header-subtitle")

    def notification_prefix(self) -> str:
        return required_screen_text("header-notification-prefix")
