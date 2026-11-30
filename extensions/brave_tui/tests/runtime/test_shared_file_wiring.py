"""Host wiring for the encrypted shared file folder."""

from __future__ import annotations

from pathlib import Path

from brave.core.secrets.secret_store import SecretStore
from brave.engine.services import ServiceRegistry
from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime
from doubles.extensions.brave_tui.runtime.toast_app import _ToastApp


def _bound_runtime(tmp_path: Path) -> TuiRuntime:
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui"), "interactive": False})
    services = ServiceRegistry()
    services.add(
        "secrets.store",
        SecretStore(path=tmp_path / "secrets.enc", master_key=b"k" * 32, allow_managed_key=False),
    )
    runtime.bind_services(services)
    return runtime


def test_bind_services_exposes_store_under_brave_home(tmp_path: Path) -> None:
    runtime = _bound_runtime(tmp_path)
    try:
        assert runtime.shared_file_store().root == tmp_path / "shared"
    finally:
        runtime._shared_file_worker.stop()


class _RecordingUpdateNotifier:
    def __init__(self) -> None:
        self.http_clients: list[object | None] = []

    def check(
        self, *, current_cli_version: str | None, extension_versions: dict, http_client: object | None
    ) -> list:
        self.http_clients.append(http_client)
        return []


def test_update_check_runs_after_http_client_is_registered(tmp_path: Path) -> None:
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui"), "interactive": False})
    notifier = _RecordingUpdateNotifier()
    runtime._update_notifier = notifier  # type: ignore[assignment]
    services = ServiceRegistry()
    services.add(
        "secrets.store",
        SecretStore(path=tmp_path / "secrets.enc", master_key=b"k" * 32, allow_managed_key=False),
    )
    runtime.bind_services(services)
    http_client = object()
    try:
        assert notifier.http_clients == []
        services.add("http.client", http_client)
        runtime._publish_update_notifications_once()
    finally:
        runtime._shared_file_worker.stop()
    assert notifier.http_clients == [http_client]


def test_shared_file_ttl_defaults_to_3600_minutes(tmp_path: Path) -> None:
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    assert runtime._shared_file_ttl_seconds() == 3600 * 60


def test_shared_file_ttl_reads_general_setting(tmp_path: Path) -> None:
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    runtime.set_general_config({"shared_files.ttl_minutes": 5})
    assert runtime._shared_file_ttl_seconds() == 300


def test_large_shared_file_shows_timed_warning_toast(tmp_path: Path) -> None:
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    app = _ToastApp()
    runtime._active_app = app
    size = 101 * 1024 * 1024

    runtime._notify_large_shared_file("owner-a", "report.bsf", size)

    assert len(app.toasts) == 1
    message, severity, timeout = app.toasts[0]
    assert "report.bsf" in message
    assert severity == "warning"
    assert timeout == 8.0


def test_store_is_unavailable_without_secrets_store(tmp_path: Path) -> None:
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    runtime.bind_services(ServiceRegistry())
    try:
        runtime.shared_file_store()
    except RuntimeError as exc:
        assert "secrets store is not configured" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")


def test_large_file_raises_warning_notification(tmp_path: Path) -> None:
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    before = runtime.notifications.unread_count()
    runtime._notify_large_shared_file("lcap-sttm", "big.xlsx", 101 * 1024 * 1024)
    assert runtime.notifications.unread_count() == before + 1
