"""Tests for notification store and notification center behavior."""

from datetime import datetime, timezone
from types import SimpleNamespace

from tui_shell.notifications_page_screen import NotificationsPageScreen
from tui_state.persistence_schema import PersistenceSchema
from tui_runtime_pkg.tui_runtime import TuiRuntime
from tui_workflows.workflow import STATE_INTERRUPTED, Workflow


class _OverlayApp:
    def __init__(self) -> None:
        self.notification_overlay_lines: list[str] = []
        self.footer_message = ""
        self.unread = 0
        self.runtime_center = ""
        self.page_entries: list[dict[str, object]] = []
        self.on_toggle_read = None
        self.on_action_requested = None

    def set_footer_message(self, text: str) -> None:
        self.footer_message = text

    def set_unread_count(self, unread: int) -> None:
        self.unread = unread

    def set_footer_runtime_center(self, text: str) -> None:
        self.runtime_center = text

    def call_from_thread(self, callback, *args, **kwargs):  # noqa: ANN001
        return callback(*args, **kwargs)

    def open_notifications_page(
        self,
        entries: list[dict[str, object]],
        on_toggle_read=None,
        on_action_requested=None,
    ) -> None:
        self.page_entries = list(entries)
        self.on_toggle_read = on_toggle_read
        self.on_action_requested = on_action_requested


def test_notification_store_tracks_unread_and_mark_read(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})

    first = runtime.push_notification("info", "ext-a", "hello")
    second = runtime.push_notification("warning", "ext-b", "check")

    assert runtime.notifications.unread_count() == 2
    assert runtime.notifications.mark_read(first) is True
    assert runtime.notifications.unread_count() == 1
    assert runtime.notifications.mark_unread(first) is True
    assert runtime.notifications.unread_count() == 2
    assert runtime.notifications.mark_read(second) is True
    assert runtime.notifications.unread_count() == 1


def test_notification_store_sorts_descending_by_epoch_and_keeps_action(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    runtime.notifications.add(
        severity="info",
        source="ext-a",
        text="older",
        action_command="/status",
        created_at_epoch=1.0,
    )
    runtime.notifications.add(
        severity="warning",
        source="ext-b",
        text="newer",
        action_command="/workflow:cancel",
        created_at_epoch=2.0,
    )

    listed = runtime.notifications.list_items()

    assert listed[0]["text"] == "newer"
    assert listed[0]["action_command"] == "/workflow:cancel"
    assert float(listed[0]["created_at_epoch"]) == 2.0


def test_notifications_command_opens_page_without_auto_marking_read(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    runtime.push_notification("info", "ext-a", "render ready")
    app = _OverlayApp()
    runtime._active_app = app

    message = runtime.commands.execute("/notifications", app, [])

    assert message == "notifications: 1 item(s)"
    assert runtime.notification_center.is_open is True
    assert app.footer_message == "notifications: 1 item(s)"
    assert len(app.page_entries) == 1
    assert callable(app.on_toggle_read)
    assert callable(app.on_action_requested)
    assert runtime.notifications.unread_count() == 1


def test_notifications_callbacks_toggle_read_and_execute_action(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    note_id = runtime.push_notification(
        "warning",
        "ext-a",
        "resume available",
        action_command="/tui:notifications",
    )
    app = _OverlayApp()
    runtime._active_app = app
    runtime.commands.execute("/notifications", app, [])

    toggled = app.on_toggle_read(note_id, True)
    action_message = app.on_action_requested("/tui:notifications")

    assert bool(toggled) is True
    assert runtime.notifications.unread_count() == 0
    assert action_message == "notifications: 1 item(s)"


def test_notification_unread_count_updates_header_and_runtime_center(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    app = _OverlayApp()
    runtime._active_app = app

    note_id = runtime.push_notification("info", "ext-a", "hello")
    assert app.unread == 1
    assert "unread:1" in app.runtime_center

    runtime._set_notification_read(note_id, True)  # noqa: SLF001
    assert app.unread == 0
    assert "unread:" not in app.runtime_center


def test_notification_action_unknown_command_is_handled_without_crash(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    app = _OverlayApp()
    runtime._active_app = app

    message = runtime._notification_action_requested("/missing:command")  # noqa: SLF001

    assert message == "notification action ignored: unknown command /missing:command"


def test_notifications_page_auto_page_size_fits_available_table_height():
    entries = [
        {
            "id": f"note-{index}",
            "severity": "info",
            "source": "ext-a",
            "text": f"item {index}",
            "read": False,
            "action_command": "",
            "created_at_epoch": float(index),
        }
        for index in range(15)
    ]
    screen = NotificationsPageScreen(entries, page_size=None)
    screen.query_one = lambda *_args, **_kwargs: SimpleNamespace(  # type: ignore[method-assign]
        size=SimpleNamespace(height=20)
    )

    changed = screen._sync_page_size_to_table()  # noqa: SLF001

    assert changed is True
    state = screen._pagination_state()  # noqa: SLF001
    assert state.page_count == 1
    assert state.next_enabled is False


def test_notifications_page_toggle_uses_selected_row_not_first_row():
    entries = [
        {
            "id": "note-1",
            "severity": "info",
            "source": "ext-a",
            "text": "first",
            "read": False,
            "action_command": "",
            "created_at_epoch": 3.0,
        },
        {
            "id": "note-2",
            "severity": "warning",
            "source": "ext-b",
            "text": "second",
            "read": False,
            "action_command": "",
            "created_at_epoch": 2.0,
        },
    ]
    screen = NotificationsPageScreen(entries, page_size=10)
    screen.post_message = lambda _message: None  # type: ignore[method-assign]
    screen._set_message = lambda _text: None  # noqa: SLF001
    screen._render_page = lambda: None  # noqa: SLF001

    screen._sync_selected_from_table(row=1)  # noqa: SLF001
    screen._toggle_selected_read()  # noqa: SLF001

    first = next(item for item in screen._entries if item["id"] == "note-1")  # noqa: SLF001
    second = next(item for item in screen._entries if item["id"] == "note-2")  # noqa: SLF001
    assert bool(first["read"]) is False
    assert bool(second["read"]) is True


def test_notifications_page_toggle_uses_current_cursor_after_prior_toggle():
    entries = [
        {
            "id": "note-1",
            "severity": "info",
            "source": "ext-a",
            "text": "first",
            "read": False,
            "action_command": "",
            "created_at_epoch": 3.0,
        },
        {
            "id": "note-2",
            "severity": "warning",
            "source": "ext-b",
            "text": "second",
            "read": False,
            "action_command": "",
            "created_at_epoch": 2.0,
        },
    ]
    screen = NotificationsPageScreen(entries, page_size=10)
    screen.post_message = lambda _message: None  # type: ignore[method-assign]
    screen._set_message = lambda _text: None  # noqa: SLF001
    screen._render_page = lambda: None  # noqa: SLF001

    # Toggle first row.
    screen.query_one = lambda *_args, **_kwargs: SimpleNamespace(  # type: ignore[method-assign]
        cursor_coordinate=SimpleNamespace(row=0)
    )
    screen._toggle_selected_read()  # noqa: SLF001

    # Move cursor to second row and toggle again.
    screen.query_one = lambda *_args, **_kwargs: SimpleNamespace(  # type: ignore[method-assign]
        cursor_coordinate=SimpleNamespace(row=1)
    )
    screen._toggle_selected_read()  # noqa: SLF001

    first = next(item for item in screen._entries if item["id"] == "note-1")  # noqa: SLF001
    second = next(item for item in screen._entries if item["id"] == "note-2")  # noqa: SLF001
    assert bool(first["read"]) is True
    assert bool(second["read"]) is True


def test_notifications_command_reports_empty_state(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    app = _OverlayApp()
    runtime._active_app = app

    message = runtime.commands.execute("/notifications", app, [])

    assert message == "no notifications"
    assert app.footer_message == "no notifications"
    assert app.page_entries == []


def test_reading_notifications_does_not_extend_workflow_expiry(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    schema = PersistenceSchema()
    workflow = Workflow(
        workflow_id="wf-1",
        workflow_type="sample",
        command="/sample",
        status=STATE_INTERRUPTED,
    )
    record = schema.from_workflow(
        workflow,
        now=datetime(2099, 1, 1, tzinfo=timezone.utc),
        retention_days=3,
    )
    runtime.persistence.save_interrupted(record)

    items_before = runtime.persistence.list_resumable(now=datetime(2099, 1, 2, tzinfo=timezone.utc))
    expires_before = items_before[0].expires_at

    note_id = runtime.push_notification("info", "ext-a", "resume available")
    runtime.notifications.mark_read(note_id)

    items_after = runtime.persistence.list_resumable(now=datetime(2099, 1, 2, tzinfo=timezone.utc))
    assert items_after[0].expires_at == expires_before


def test_notifications_action_start_cell_mode_transitions_and_activates() -> None:
    screen = NotificationsPageScreen(entries=[], page_size=1)
    calls: list[str] = []

    screen._enter_cell_mode_for_selected_row = lambda: calls.append("enter")  # type: ignore[method-assign]
    screen._activate_selected_cell = lambda: calls.append("activate")  # type: ignore[method-assign]

    screen._table_mode = "row"  # noqa: SLF001
    screen.action_start_cell_mode()
    assert calls == ["enter"]

    calls.clear()
    screen._table_mode = "cell"  # noqa: SLF001
    screen.action_start_cell_mode()
    assert calls == ["activate"]
