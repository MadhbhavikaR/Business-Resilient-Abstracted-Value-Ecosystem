"""Tests for the TUI runtime handling of the secrets-lock blocking event."""

from brave.engine.services import ServiceRegistry
from brave_core_sdk.blocking_gate import (
    BLOCKING_GATE_SERVICE,
    SECRETS_LOCKED_KIND,
    BlockingGate,
)
from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime
from doubles.extensions.brave_tui.runtime.fake_secret_store import _FakeSecretStore


def _runtime(tmp_path, gate: BlockingGate | None) -> TuiRuntime:
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    services = ServiceRegistry()
    if gate is not None:
        services.add(BLOCKING_GATE_SERVICE, gate)
    runtime.bind_services(services)
    return runtime


def test_edit_block_message_is_none_without_gate(tmp_path) -> None:
    assert _runtime(tmp_path, None).edit_block_message() is None


def test_edit_block_message_reports_open_secrets_lock(tmp_path) -> None:
    gate = BlockingGate(publish=lambda _output: None)
    gate.block(SECRETS_LOCKED_KIND, "Secrets are locked.")

    assert _runtime(tmp_path, gate).edit_block_message() == "Secrets are locked."


def test_release_secrets_lock_clears_block(tmp_path) -> None:
    gate = BlockingGate(publish=lambda _output: None)
    gate.block(SECRETS_LOCKED_KIND, "Secrets are locked.")
    runtime = _runtime(tmp_path, gate)

    runtime._release_secrets_lock()

    assert runtime.edit_block_message() is None


def test_release_secrets_lock_is_noop_without_gate(tmp_path) -> None:
    _runtime(tmp_path, None)._release_secrets_lock()


def _runtime_with_store(tmp_path, store: _FakeSecretStore) -> tuple[TuiRuntime, BlockingGate]:
    gate = BlockingGate(publish=lambda _output: None)
    gate.block(SECRETS_LOCKED_KIND, "Secrets are locked.")
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    services = ServiceRegistry()
    services.add(BLOCKING_GATE_SERVICE, gate)
    services.add("secrets.store", store)
    runtime.bind_services(services)
    return runtime, gate


def test_wrong_master_key_keeps_secrets_lock(tmp_path) -> None:
    runtime, gate = _runtime_with_store(tmp_path, _FakeSecretStore(accept=False))

    result = runtime.unlock_master_key("bad-key")

    assert result.startswith("login failed")
    assert gate.is_blocked(SECRETS_LOCKED_KIND)
    assert runtime.edit_block_message() == "Secrets are locked."


def test_correct_master_key_releases_secrets_lock(tmp_path) -> None:
    runtime, gate = _runtime_with_store(tmp_path, _FakeSecretStore(accept=True))

    result = runtime.unlock_master_key("good-key")

    assert result == "master key accepted"
    assert not gate.is_blocked(SECRETS_LOCKED_KIND)
    assert runtime.edit_block_message() is None
