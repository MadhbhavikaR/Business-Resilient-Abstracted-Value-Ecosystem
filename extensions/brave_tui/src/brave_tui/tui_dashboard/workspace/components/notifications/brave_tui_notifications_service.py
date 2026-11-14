"""Business service for notifications screen state and data transformations."""

from __future__ import annotations

from brave_tui.tui_dashboard.workspace.components.notifications.brave_tui_notifications_model import (
    NotificationsScreenModel,
)


class NotificationsService:
    """Encapsulates notifications filtering, sorting, and pagination rules."""

    def component_name(self) -> str:
        return "notifications"

    @staticmethod
    def csv_setting(raw: str) -> list[str]:
        values = [item.strip() for item in raw.split(",")]
        return [value for value in values if value]

    @staticmethod
    def key_setting(raw: str, *, element_id: str) -> str:
        value = raw.strip().lower()
        if not value:
            raise ValueError(f"Empty required key setting: {element_id}")
        return value

    @staticmethod
    def int_setting(raw: str, *, element_id: str) -> int:
        value = raw.strip()
        if not value:
            raise ValueError(f"Empty required integer setting: {element_id}")
        try:
            return int(value)
        except ValueError as exc:
            raise ValueError(f"Invalid integer setting for {element_id}: {value}") from exc

    @staticmethod
    def sort_specs_setting(raw: str) -> dict[str, tuple[str, str]]:
        specs: dict[str, tuple[str, str]] = {}
        for item in raw.split(","):
            token = item.strip()
            if not token:
                continue
            parts = [part.strip() for part in token.split(":")]
            if len(parts) != 3:
                continue
            mode, field_name, direction = parts
            normalized = direction.lower()
            if normalized not in {"asc", "desc"}:
                continue
            specs[mode] = (field_name, normalized)
        return specs

    @staticmethod
    def cycle_sort(current: str, order: list[str]) -> str:
        if not order:
            return current
        index = order.index(current)
        return order[(index + 1) % len(order)]

    @staticmethod
    def sorted_entries(
        entries: list[dict[str, object]],
        *,
        sort_mode: str,
        sort_specs: dict[str, tuple[str, str]],
    ) -> list[dict[str, object]]:
        field_name, direction = sort_specs.get(sort_mode, ("created_at_epoch", "desc"))
        reverse = direction == "desc"
        if field_name == "created_at_epoch":
            return sorted(
                entries,
                key=lambda item: float(item.get("created_at_epoch", 0.0) or 0.0),
                reverse=reverse,
            )
        if field_name == "read":
            return sorted(
                entries,
                key=lambda item: bool(item.get("read", False)),
                reverse=reverse,
            )
        return sorted(
            entries,
            key=lambda item: str(item.get(field_name, "")),
            reverse=reverse,
        )

    @staticmethod
    def filtered_entries(
        entries: list[dict[str, object]],
        *,
        search_query: str,
    ) -> list[dict[str, object]]:
        if not search_query:
            return entries
        query = search_query.strip().lower()
        if not query:
            return entries
        return [
            item
            for item in entries
            if query in str(item.get("severity", "")).lower()
            or query in str(item.get("text", "")).lower()
            or query in str(item.get("source", "")).lower()
            or query in str(item.get("action_command", "")).lower()
        ]

    @staticmethod
    def paged_entries(
        entries: list[dict[str, object]],
        *,
        page_index: int,
        page_size: int,
    ) -> list[dict[str, object]]:
        if not entries:
            return []
        start = max(0, page_index) * max(1, page_size)
        end = min(len(entries), start + max(1, page_size))
        return entries[start:end]

    @staticmethod
    def max_page_index(total_items: int, page_size: int) -> int:
        size = max(1, page_size)
        if total_items <= 0:
            return 0
        return (total_items - 1) // size

    def clamp_state_page(
        self,
        state: NotificationsScreenModel,
        *,
        total_items: int,
    ) -> NotificationsScreenModel:
        bounded = min(max(0, state.page_index), self.max_page_index(total_items, state.page_size))
        if bounded == state.page_index:
            return state
        return NotificationsScreenModel(
            page_index=bounded,
            page_size=state.page_size,
            search_query=state.search_query,
            sort_mode=state.sort_mode,
            selected_id=state.selected_id,
            table_mode=state.table_mode,
            selected_column=state.selected_column,
        )
