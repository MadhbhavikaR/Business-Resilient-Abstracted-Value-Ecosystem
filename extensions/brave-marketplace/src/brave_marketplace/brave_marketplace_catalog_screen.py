"""Workspace screen that lists catalog extensions with an install or remove button per row."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from brave_marketplace.brave_marketplace_catalog_markup import TOGGLE_ID_PREFIX, BraveMarketplaceCatalogMarkup
from brave_marketplace_services.brave_marketplace_service import MarketplaceService

SCREEN_ID = "brave-marketplace-catalog"
TCSS_PATH = Path(__file__).with_name("brave_marketplace_catalog_screen.tcss")
CLOSE_ID = "close"


class MarketplaceCatalogScreen:
    """Show catalog rows and install or remove each row through the marketplace service."""

    def __init__(self, runtime: Any, service: MarketplaceService, app: object, state_dir: Path) -> None:
        self._runtime = runtime
        self._service = service
        self._app = app
        self._markup_path = state_dir / "brave_marketplace_catalog.bsml"
        self._rows: list[dict[str, object]] = []
        self._feedback = ""

    def open(self, rows: list[dict[str, object]]) -> None:
        """Show the table for the given catalog rows."""
        self._rows = rows
        self._render()
        self._runtime.open_workspace_screen(
            screen_id=SCREEN_ID,
            bsml_path=str(self._markup_path),
            tcss_path=str(TCSS_PATH),
            model={},
            on_event=self._on_event,
            key_bindings={"escape": CLOSE_ID},
        )

    def _on_event(self, element_id: str, payload: dict[str, object]) -> None:
        event = str(payload.get("event", ""))
        if element_id == "" and event == "closed":
            self._feedback = ""
            return
        if event != "click":
            return
        if element_id == CLOSE_ID:
            self._runtime.close_workspace_screen(SCREEN_ID)
            return
        if element_id.startswith(TOGGLE_ID_PREFIX):
            self._toggle(int(element_id[len(TOGGLE_ID_PREFIX) :]))

    def _toggle(self, index: int) -> None:
        name = str(self._rows[index]["name"])
        try:
            if name in self._service.loaded_extension_names():
                mode = self._service.parse_uninstall_mode(self._service.cli_default("uninstall.mode"), "mode")
                self._service.uninstall_extension(name, mode=mode, app=self._app)
                self._feedback = f"removed {name}"
            else:
                version = str(self._rows[index]["version"])
                self._service.install_extension(name, refresh=False, app=self._app, version=version)
                self._feedback = f"installed {name} {version}"
        except (ValueError, RuntimeError) as error:
            self._feedback = str(error)
        self._refresh()

    def _refresh(self) -> None:
        # Re-open so the table shows the new install state.
        self._runtime.close_workspace_screen(SCREEN_ID)
        self.open(self._rows)

    def _render(self) -> None:
        self._markup_path.parent.mkdir(parents=True, exist_ok=True)
        markup = BraveMarketplaceCatalogMarkup().render(
            rows=self._rows,
            loaded=self._service.loaded_extension_names(),
            feedback=self._feedback,
        )
        self._markup_path.write_text(markup, encoding="utf-8")
