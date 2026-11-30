"""Workspace screen that moves extension names between the proxy whitelist and blacklist."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from brave_proxy.brave_proxy_lists import BLACKLIST, WHITELIST, BraveProxyLists
from brave_proxy.brave_proxy_settings_markup import NONE_VALUE, BraveProxySettingsMarkup

SCREEN_ID = "brave-proxy-settings"
TCSS_PATH = Path(__file__).with_name("brave_proxy_settings.tcss")
BLACKLIST_LIST_ID = "blacklist"
WHITELIST_LIST_ID = "whitelist"
MOVE_RIGHT_ID = "move-right"
MOVE_LEFT_ID = "move-left"
CLOSE_ID = "close"
_LIST_LABELS = {BLACKLIST_LIST_ID: "blacklist", WHITELIST_LIST_ID: "whitelist"}


class BraveProxySettingsScreen:
    """Open the list page and apply each move to the persisted lists."""

    def __init__(self, runtime: Any, lists: BraveProxyLists, state_dir: Path) -> None:
        self._runtime = runtime
        self._lists = lists
        self._markup_path = state_dir / "brave_proxy_settings.bsml"
        self._selected: tuple[str, str] | None = None
        self._feedback = ""

    def open(self) -> None:
        """Show the list page in the workspace."""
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
            self._selected = None
            self._feedback = ""
            return
        if event == "change" and element_id in _LIST_LABELS:
            value = str(payload.get("value") or "")
            self._selected = None if value in ("", NONE_VALUE) else (element_id, value)
            return
        if event != "click":
            return
        if element_id == MOVE_RIGHT_ID:
            self._move(BLACKLIST_LIST_ID, WHITELIST)
        elif element_id == MOVE_LEFT_ID:
            self._move(WHITELIST_LIST_ID, BLACKLIST)
        elif element_id == CLOSE_ID:
            self._runtime.close_workspace_screen(SCREEN_ID)

    def _move(self, source_id: str, target: str) -> None:
        if self._selected is None or self._selected[0] != source_id:
            self._feedback = f"Select a name in the {_LIST_LABELS[source_id]} list first."
            self._refresh()
            return
        self._lists.move(self._selected[1], target)
        self._selected = None
        self._feedback = ""
        self._refresh()

    def _refresh(self) -> None:
        # Re-open so the BSML lists show the moved names.
        self._runtime.close_workspace_screen(SCREEN_ID)
        self.open()

    def _render(self) -> None:
        self._markup_path.parent.mkdir(parents=True, exist_ok=True)
        markup = BraveProxySettingsMarkup().render(
            whitelist=self._lists.whitelist(),
            blacklist=self._lists.blacklist(),
            feedback=self._feedback,
        )
        self._markup_path.write_text(markup, encoding="utf-8")
