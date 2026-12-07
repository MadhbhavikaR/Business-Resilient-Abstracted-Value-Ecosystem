"""Copilot add-on wiring: service, check command, and CLI contract."""

import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from brave_harness_copilot.brave_harness_copilot_extension import CopilotHarnessExtension
from brave_agents_sdk.harness_service import HarnessService


def _initialized() -> CopilotHarnessExtension:
    extension = CopilotHarnessExtension()
    extension.on_initialize(None)
    return extension


def test_identity_matches_the_folder_name() -> None:
    extension = CopilotHarnessExtension()

    assert extension.name == "brave-harness-copilot"
    assert extension.capabilities == frozenset({"agents.invoke.copilot"})


def test_provide_services_exports_the_harness_service() -> None:
    services = _initialized().provide_services(object())

    assert set(services) == {"agents.invoke.copilot"}
    assert isinstance(services["agents.invoke.copilot"], HarnessService)


def test_cli_exposes_only_the_check_command() -> None:
    commands = _initialized().cli_commands({})

    assert [command.name for command in commands] == ["copilot:check"]


def test_provide_services_before_initialize_fails_with_fix_line() -> None:
    with pytest.raises(RuntimeError, match="fix: call on_initialize before provide_services"):
        CopilotHarnessExtension().provide_services(object())


def test_service_runs_a_prompt_through_a_fake_executable(fake_copilot) -> None:
    extension = CopilotHarnessExtension()
    extension.executable = fake_copilot("ok")
    extension.on_initialize(None)
    service = extension.provide_services(object())["agents.invoke.copilot"]
    result = service.invoke(prompt="Say T", timeout_seconds=10.0)

    assert result["status"] == "completed"
    assert result["text"] == "T"


class _FakeStatus:
    """Stands in for the SDK status namespace (sdk.status.set / sdk.status.clear)."""

    def set(
        self, extension_id: str, slot: str, text: str, priority: int = 0, context: str = "global"
    ) -> None:
        pass

    def clear(self, extension_id: str, slot: str | None = None) -> None:
        pass


class _FakeRuntime:
    """Records bottom-panel blocks the way the TUI keeps them: one block per run."""

    def __init__(self, done: threading.Event) -> None:
        self.blocks: list[list[str]] = []
        self.thinking: list[str] = []
        self._done = done

    def append_bottom_panel(self, header: str, body: str, footer: str = "", thinking: str = "", **_) -> None:
        self.blocks.append([header, body, footer])
        self.thinking.append(thinking)
        self._finish(footer)

    def replace_last_bottom_panel(
        self, header: str, body: str, footer: str = "", thinking: str = "", **_
    ) -> None:
        self.blocks[-1] = [header, body, footer]
        self.thinking[-1] = thinking
        self._finish(footer)

    def _finish(self, footer: str) -> None:
        if footer != "running":
            self._done.set()


class _FakeApp:
    def call_from_thread(self, callback, *args, **kwargs):
        return callback(*args, **kwargs)


class _FakeCommands:
    def __init__(self) -> None:
        self.handlers: dict[str, object] = {}

    def register(self, command: str, description: str = "", handler=None, man_page: str = "", **_) -> None:
        self.handlers[command] = handler


def _tui_context(runtime: _FakeRuntime, commands: _FakeCommands) -> SimpleNamespace:
    sdk = SimpleNamespace(runtime=runtime, commands=commands, status=_FakeStatus())
    return SimpleNamespace(services={"tui.sdk": sdk})


def test_copilot_command_registers_when_a_tui_exists() -> None:
    commands = _FakeCommands()
    extension = _initialized()

    extension.provide_services(_tui_context(_FakeRuntime(threading.Event()), commands))

    assert set(commands.handlers) == {
        "/copilot",
        "/copilot:reset-allowed-tools",
        "/harness:model",
        "/copilot:activate",
        "/copilot:deactivate",
        "/copilot:mode",
    }


def test_copilot_command_without_prompt_returns_fix_line() -> None:
    commands = _FakeCommands()
    _initialized().provide_services(_tui_context(_FakeRuntime(threading.Event()), commands))

    message = commands.handlers["/copilot"](_FakeApp(), [])

    assert message == "copilot: no prompt given. fix: run /copilot <prompt>."


def test_copilot_command_keeps_one_block_per_run_with_thinking_and_answer(fake_copilot) -> None:
    extension = CopilotHarnessExtension()
    extension.executable = fake_copilot("ok")
    extension.on_initialize(None)
    done = threading.Event()
    runtime = _FakeRuntime(done)
    commands = _FakeCommands()
    extension.provide_services(_tui_context(runtime, commands))

    message = commands.handlers["/copilot"](_FakeApp(), ["Say", "T"])

    assert message.startswith("copilot: running")
    assert done.wait(timeout=10)
    assert len(runtime.blocks) == 1
    header, body, footer = runtime.blocks[0]
    assert header == "Say T"
    assert footer == "completed"
    assert "T" in body
    assert "thinking" not in body
    assert runtime.thinking[-1] == "thinking"


def test_copilot_command_shows_a_failed_run_in_the_block_footer(tmp_path: Path) -> None:
    extension = CopilotHarnessExtension()
    extension.executable = str(tmp_path / "missing-copilot")
    extension.on_initialize(None)
    done = threading.Event()
    runtime = _FakeRuntime(done)
    commands = _FakeCommands()
    extension.provide_services(_tui_context(runtime, commands))

    commands.handlers["/copilot"](_FakeApp(), ["Say", "T"])

    assert done.wait(timeout=10)
    assert len(runtime.blocks) == 1
    assert runtime.blocks[0][2].startswith("failed: ")
    assert "harness executable not found" in runtime.blocks[0][2]



def test_on_stop_closes_the_copilot_process(fake_copilot) -> None:
    extension = CopilotHarnessExtension()
    extension.executable = fake_copilot("ok")
    extension.on_initialize(None)
    service = extension.provide_services(object())["agents.invoke.copilot"]

    result = service.invoke(prompt="Say T", timeout_seconds=10.0)
    client = extension._adapter._client

    assert result["status"] == "completed"
    assert client is not None and client.alive

    extension.on_stop()

    assert not client.alive
    assert extension._adapter._client is None
