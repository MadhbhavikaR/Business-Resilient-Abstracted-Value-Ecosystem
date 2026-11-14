"""Tests for the headless ``brave session`` command."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.session.session_payload import SessionPayload
from brave.core.session.session_service import SessionService
from brave.session_cli import SessionCommand

_KEY = "cli-test-key"


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    brave_home = tmp_path / "brave-home"
    monkeypatch.setenv("BRAVE_HOME", str(brave_home))
    monkeypatch.delenv("BRAVE_MASTER_KEY", raising=False)
    return brave_home


def _run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = SessionCommand().main(argv)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_new_then_list_shows_active_marker(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = _run(["new", "alpha"], capsys)
    assert code == 0
    assert "activated session" in out
    code, out, _ = _run(["list"], capsys)
    assert code == 0
    assert "ACTIVE" in out
    assert "alpha" in out
    assert out.splitlines()[1].startswith("*")


def test_list_json_is_machine_readable(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _run(["new", "alpha"], capsys)
    code, out, _ = _run(["list", "--json"], capsys)
    assert code == 0
    rows = json.loads(out)
    assert rows[0]["name"] == "alpha"
    assert rows[0]["active"] is True


def test_duplicate_name_exits_one_with_fix(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _run(["new", "alpha"], capsys)
    code, _, err = _run(["new", "alpha"], capsys)
    assert code == 1
    assert "already exists" in err
    assert "fix:" in err


def test_use_unknown_reference_exits_one(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = _run(["use", "missing"], capsys)
    assert code == 1
    assert "brave session list" in err


def test_current_without_active_session_exits_one(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = _run(["current"], capsys)
    assert code == 1
    assert "no active session" in err


def test_use_then_current_and_rename(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _run(["new", "alpha"], capsys)
    _run(["new", "beta"], capsys)
    code, out, _ = _run(["use", "alpha"], capsys)
    assert code == 0
    assert "alpha" in out
    code, out, _ = _run(["current", "--json"], capsys)
    assert json.loads(out)["name"] == "alpha"
    code, out, _ = _run(["rename", "alpha", "gamma"], capsys)
    assert code == 0
    assert "gamma" in out


def test_delete_requires_yes(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _run(["new", "alpha"], capsys)
    code, _, err = _run(["delete", "alpha"], capsys)
    assert code == 1
    assert "--yes" in err
    code, out, _ = _run(["list", "--json"], capsys)
    assert json.loads(out)[0]["name"] == "alpha"


def test_delete_on_locked_store_fails_with_unlock_hint(
    home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _run(["new", "alpha"], capsys)
    code, _, err = _run(["delete", "alpha", "--yes"], capsys)
    assert code == 1
    assert "BRAVE_MASTER_KEY" in err
    assert "fix:" in err


def test_show_payload_uses_env_key_and_redacts_shell_env(
    home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    secrets = SessionSecretStore(path=home / "secrets.enc", master_key=_KEY.encode(), allow_managed_key=False)
    service = SessionService.open(secrets)
    record = service.create(name="alpha")
    service.save_payload(
        record.session_id,
        SessionPayload(
            state={
                "tui.transcript": {"blocks": [{"header": "$ ls"}], "history": ["ls"]},
                "terminal.shell": {"cwd": "/work", "env": {"TOKEN": "hunter2"}},
            }
        ),
    )
    monkeypatch.setenv("BRAVE_MASTER_KEY", _KEY)

    code, out, _ = _run(["show", "alpha", "--payload", "--json"], capsys)

    assert code == 0
    assert "hunter2" not in out
    state = json.loads(out)["payload"]["state"]
    assert state["tui.transcript"]["history"] == ["ls"]
    assert state["terminal.shell"]["env"] == {"TOKEN": "***"}
    assert state["terminal.shell"]["cwd"] == "/work"


def test_wrong_env_key_exits_one(
    home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    secrets = SessionSecretStore(path=home / "secrets.enc", master_key=_KEY.encode(), allow_managed_key=False)
    SessionService.open(secrets).create(name="alpha")
    monkeypatch.setenv("BRAVE_MASTER_KEY", "wrong-key")
    code, _, err = _run(["show", "alpha", "--payload"], capsys)
    assert code == 1
    assert "invalid master key" in err


def test_no_subcommand_prints_help_and_exits_two(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = _run([], capsys)
    assert code == 2
    assert "COMMAND" in out


def test_help_documents_each_subcommand(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        SessionCommand().main(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    for name in ("list", "new", "current", "use", "rename", "show", "delete"):
        assert name in out
