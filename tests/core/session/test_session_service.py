"""Tests for the core session service, index, and encrypted payload store."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.session.session_error import SessionError
from brave.core.session.session_locked_error import SessionLockedError
from brave.core.session.session_not_found_error import SessionNotFoundError
from brave.core.session.session_payload import SessionPayload
from brave.core.session.session_service import SessionService

KEY = b"test-master-key"


def _unlocked_secrets(tmp_path: Path) -> SessionSecretStore:
    return SessionSecretStore(tmp_path / "secrets.enc", master_key=KEY, allow_managed_key=False)


def _locked_secrets(tmp_path: Path) -> SessionSecretStore:
    return SessionSecretStore(tmp_path / "secrets.enc", allow_managed_key=False)


def _service(tmp_path: Path, secrets: SessionSecretStore) -> SessionService:
    return SessionService.open(secrets, home=tmp_path / "home")


def test_create_uses_default_name_when_none_given(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    work = tmp_path / "work"
    work.mkdir()
    record = service.create(cwd=str(work))
    assert record.name == f"session-{record.session_id[:6]}"
    assert record.cwd == str(work)


def test_create_rejects_empty_name(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    with pytest.raises(SessionError, match="session name is empty. fix:"):
        service.create(name="  ", cwd=str(tmp_path))
    assert service.list() == []


def test_create_rejects_missing_cwd(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    with pytest.raises(SessionError, match="does not exist.*fix:"):
        service.create(name="x", cwd=str(tmp_path / "missing"))
    assert service.list() == []


def test_create_rejects_duplicate_name(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    service.create(name="alpha")
    with pytest.raises(SessionError, match="already exists"):
        service.create(name="alpha")


def test_resolve_by_id_name_and_unique_prefix(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    record = service.create(name="alpha")
    assert service.resolve(record.session_id).session_id == record.session_id
    assert service.resolve("alpha").session_id == record.session_id
    assert service.resolve(record.session_id[:4]).session_id == record.session_id


def test_resolve_unknown_reports_fix_hint(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    with pytest.raises(SessionNotFoundError, match="brave session list"):
        service.resolve("missing")


def test_rename_updates_name_and_rejects_clash(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    service.create(name="alpha")
    beta = service.create(name="beta")
    renamed = service.rename("beta", "gamma")
    assert renamed.name == "gamma"
    assert renamed.session_id == beta.session_id
    with pytest.raises(SessionError, match="already exists"):
        service.rename("gamma", "alpha")


def test_use_and_current_track_active_session(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    assert service.current() is None
    record = service.create(name="alpha")
    service.use("alpha")
    current = service.current()
    assert current is not None
    assert current.session_id == record.session_id


def test_delete_removes_record_payload_and_active_pointer(tmp_path: Path) -> None:
    secrets = _unlocked_secrets(tmp_path)
    service = _service(tmp_path, secrets)
    record = service.create(name="alpha")
    service.use("alpha")
    service.save_payload(record.session_id, SessionPayload(state={"tui.transcript": {"history": ["ls"]}}))
    service.delete("alpha")
    with pytest.raises(SessionNotFoundError):
        service.resolve(record.session_id)
    assert service.current() is None
    assert f"session.{record.session_id}" not in secrets


def test_payload_round_trip_is_encrypted_and_kept_out_of_index(tmp_path: Path) -> None:
    secrets = _unlocked_secrets(tmp_path)
    service = _service(tmp_path, secrets)
    record = service.create(name="alpha")
    payload = SessionPayload(
        state={
            "tui.transcript": {
                "blocks": [{"header": "$ ls", "body": "a.txt", "footer": "", "footer_style": "dim"}],
                "history": ["ls", "pwd"],
            },
            "terminal.shell": {"cwd": "/work", "env": {"TOKEN": "secret-value"}},
        },
    )
    service.save_payload(record.session_id, payload)

    assert service.load_payload(record.session_id) == payload
    assert b"secret-value" not in service._index.db_path.read_bytes()


def test_load_payload_returns_empty_when_none_saved(tmp_path: Path) -> None:
    service = _service(tmp_path, _unlocked_secrets(tmp_path))
    record = service.create(name="alpha")
    assert service.load_payload(record.session_id) == SessionPayload()


def test_payload_access_on_locked_store_raises_with_fix(tmp_path: Path) -> None:
    service = _service(tmp_path, _locked_secrets(tmp_path))
    record = service.create(name="alpha")
    with pytest.raises(SessionLockedError, match="fix:"):
        service.save_payload(record.session_id, SessionPayload())
    with pytest.raises(SessionLockedError, match="fix:"):
        service.load_payload(record.session_id)
    with pytest.raises(SessionLockedError, match="fix:"):
        service.delete("alpha")


def test_create_and_list_work_on_locked_store(tmp_path: Path) -> None:
    service = _service(tmp_path, _locked_secrets(tmp_path))
    service.create(name="alpha")
    service.create(name="beta")
    assert {r.name for r in service.list()} == {"alpha", "beta"}


def test_payload_from_json_rejects_invalid_input() -> None:
    with pytest.raises(SessionError, match="not valid JSON"):
        SessionPayload.from_json("{nope")
    with pytest.raises(SessionError, match="JSON object"):
        SessionPayload.from_json("[]")
