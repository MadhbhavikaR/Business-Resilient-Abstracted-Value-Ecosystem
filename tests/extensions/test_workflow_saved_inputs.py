"""Tests for encrypted saved workflow inputs in the workflow DSL demo."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave.core.secrets import SessionSecretStore
from brave_core_sdk import ServerlessWorkflowCatalog

_DEMO_ROOT = Path(__file__).resolve().parents[2] / "examples" / "extensions" / "workflow-dsl-demo"
_PASSPHRASE = "correct horse battery"


@pytest.fixture
def demo_modules(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.syspath_prepend(str(_DEMO_ROOT / "src"))
    from workflow_dsl_demo.services.saved_workflow_inputs import SavedWorkflowInputs
    from workflow_dsl_demo.services.workflow_input_service import WorkflowInputService
    from workflow_dsl_demo.workflow_screen.workflow_cli import WorkflowCliCommands

    return SavedWorkflowInputs, WorkflowInputService, WorkflowCliCommands


@pytest.fixture
def store(tmp_path: Path) -> SessionSecretStore:
    secrets = SessionSecretStore(path=tmp_path / "secrets.enc", allow_managed_key=False)
    secrets.unlock(_PASSPHRASE, confirm_master_key=_PASSPHRASE)
    return secrets


@pytest.fixture
def service(demo_modules, store: SessionSecretStore):
    SavedWorkflowInputs, WorkflowInputService, _ = demo_modules
    catalog = ServerlessWorkflowCatalog.load_from_directory(_DEMO_ROOT / "workflows")
    return WorkflowInputService(catalog, saved_inputs=SavedWorkflowInputs(store))


def test_save_then_resolve_reuses_saved_values(service) -> None:
    service.save("sdk_onboarding", stdin_text='{"developer": "Ada"}')

    values = service.resolve("sdk_onboarding")

    assert values["developer"] == "Ada"
    assert service.saved_names("sdk_onboarding") == ["developer"]


def test_supplied_values_win_over_saved(service) -> None:
    service.save("sdk_onboarding", stdin_text='{"developer": "Ada", "track": "ui"}')

    values = service.resolve("sdk_onboarding", stdin_text='{"developer": "Bob"}')

    assert values["developer"] == "Bob"
    assert values["track"] == "ui"


def test_saving_merges_with_existing_values(service) -> None:
    service.save("sdk_onboarding", stdin_text='{"developer": "Ada"}')
    service.save("sdk_onboarding", stdin_text='{"track": "ui"}')

    assert service.saved_names("sdk_onboarding") == ["developer", "track"]
    assert service.resolve("sdk_onboarding")["developer"] == "Ada"


def test_invalid_values_are_not_saved(service) -> None:
    with pytest.raises(ValueError):
        service.save("sdk_onboarding", stdin_text='{"track": "nope"}')

    assert service.saved_names("sdk_onboarding") == []


def test_clear_removes_saved_values(service) -> None:
    service.save("sdk_onboarding", stdin_text='{"developer": "Ada"}')

    assert service.clear("sdk_onboarding") is True
    assert service.clear("sdk_onboarding") is False
    assert service.saved_names("sdk_onboarding") == []


def test_saved_values_are_encrypted_on_disk(service, tmp_path: Path) -> None:
    service.save("sdk_onboarding", stdin_text='{"developer": "Ada Lovelace"}')

    raw = (tmp_path / "secrets.enc").read_bytes()

    assert b"Ada Lovelace" not in raw
    assert b"workflow-inputs.sdk_onboarding" not in raw


def test_locked_store_gives_fix_hint(demo_modules, store: SessionSecretStore) -> None:
    SavedWorkflowInputs, _, _ = demo_modules
    saved = SavedWorkflowInputs(store)
    store.lock()

    with pytest.raises(ValueError, match="BRAVE_MASTER_KEY"):
        saved.load("sdk_onboarding")


def test_managed_key_store_refuses_to_save(demo_modules, tmp_path: Path) -> None:
    SavedWorkflowInputs, _, _ = demo_modules
    managed = SessionSecretStore(path=tmp_path / "managed.enc", allow_managed_key=True)

    assert managed.requires_master_key is False
    saved = SavedWorkflowInputs(managed)
    with pytest.raises(ValueError, match="master"):
        saved.save("sdk_onboarding", {"developer": "Ada"})


def test_cli_save_and_saved_commands(demo_modules, service, store: SessionSecretStore) -> None:
    _, _, WorkflowCliCommands = demo_modules
    commands = {c.name: c for c in WorkflowCliCommands(service).commands()}

    saved = commands["workflow-dsl-demo:inputs:save"].invoke(
        {"workflow_id": "sdk_onboarding", "input_json": '{"developer": "Ada"}'}
    )
    listed = commands["workflow-dsl-demo:inputs:saved"].invoke({"workflow_id": "sdk_onboarding"})

    assert saved.exit_code == 0
    assert listed.data["saved_names"] == ["developer"]
    assert "Ada" not in listed.text


def test_cli_clear_reports_outcome(demo_modules, service) -> None:
    _, _, WorkflowCliCommands = demo_modules
    commands = {c.name: c for c in WorkflowCliCommands(service).commands()}
    commands["workflow-dsl-demo:inputs:save"].invoke(
        {"workflow_id": "sdk_onboarding", "input_json": '{"developer": "Ada"}'}
    )

    first = commands["workflow-dsl-demo:inputs:clear"].invoke({"workflow_id": "sdk_onboarding"})
    second = commands["workflow-dsl-demo:inputs:clear"].invoke({"workflow_id": "sdk_onboarding"})

    assert first.data["cleared"] is True
    assert second.data["cleared"] is False


def test_service_without_store_reports_unavailable(demo_modules) -> None:
    _, WorkflowInputService, _ = demo_modules
    catalog = ServerlessWorkflowCatalog.load_from_directory(_DEMO_ROOT / "workflows")
    bare = WorkflowInputService(catalog)

    with pytest.raises(ValueError):
        bare.saved_names("sdk_onboarding")
