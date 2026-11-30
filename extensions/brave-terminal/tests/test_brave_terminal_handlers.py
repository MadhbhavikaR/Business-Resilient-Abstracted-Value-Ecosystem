"""Input handlers and extension wiring for ``!`` and ``!!``."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from brave_core_sdk import default_session_state_registry
from doubles.extensions.brave_terminal.fake_bus import FakeBus
from doubles.extensions.brave_terminal.test_brave_terminal_handlers.fake_runtime import FakeRuntime
from doubles.extensions.brave_terminal.test_brave_terminal_handlers.fake_sdk import FakeSdk
from brave_terminal.brave_terminal_allowed_programs_store import TerminalAllowedProgramsStore
from brave_terminal.brave_terminal_bang_command_handler import BangCommandHandler
from brave_terminal.brave_terminal_blocking_command_handler import BlockingCommandHandler
from brave_terminal.brave_terminal_command_runner import CommandRunner
from brave_terminal.brave_terminal_output_file_store import OutputFileStore
from brave_terminal.brave_terminal_output_presenter import OutputPresenter
from brave_terminal.brave_terminal_ext import TerminalExtension
from brave_terminal.brave_terminal_output_channel import TERMINAL_CHANNEL, TerminalOutputChannel
from brave_terminal.brave_terminal_settings import TerminalSettings

posix_only = pytest.mark.skipif(os.name == "nt", reason="uses POSIX shell commands")


def _run_worker(runtime: FakeRuntime) -> None:
    _, worker = runtime.workers[-1]
    asyncio.run(worker(None))


def _presenter(sdk: FakeSdk, settings: TerminalSettings) -> OutputPresenter:
    files = OutputFileStore(settings.output_file_ttl_seconds)
    return OutputPresenter(sdk, files, settings)


def _panels(sdk: FakeSdk) -> list[dict[str, object]]:
    return [block for kind, block in sdk.runtime.calls if kind == "panel"]


def _store(tmp_path: Path) -> TerminalAllowedProgramsStore:
    return TerminalAllowedProgramsStore(tmp_path / "allowed.json")


def _blocking_handler(sdk: FakeSdk, settings: TerminalSettings, tmp_path: Path) -> BlockingCommandHandler:
    return BlockingCommandHandler(
        sdk, "brave-terminal", CommandRunner(), _presenter(sdk, settings), settings, _store(tmp_path)
    )


@posix_only
def test_bang_replaces_text_with_inline_output_and_publishes() -> None:
    sdk = FakeSdk()
    bus = FakeBus()
    channel = TerminalOutputChannel(bus, ttl_seconds=10)
    settings = TerminalSettings(show_bang_in_terminal=True)
    handler = BangCommandHandler(
        sdk, "brave-terminal", CommandRunner(), channel, _presenter(sdk, settings), settings
    )

    handler(None, "!printf 'a\\nb'")
    _run_worker(sdk.runtime)

    assert ("text", "a b") in sdk.runtime.calls
    assert bus.published[0][0] == TERMINAL_CHANNEL
    assert _panels(sdk) == [
        {
            "header": "> printf 'a\\nb'",
            "body": "a\nb",
            "footer": "[exit code 0]",
            "footer_style": "bold green",
            "preview_lines": 10,
            "notice": "",
            "accent": "magenta",
        }
    ]


@posix_only
def test_bang_hides_terminal_panel_when_disabled() -> None:
    sdk = FakeSdk()
    channel = TerminalOutputChannel(FakeBus(), ttl_seconds=10)
    settings = TerminalSettings(show_bang_in_terminal=False)
    handler = BangCommandHandler(
        sdk, "brave-terminal", CommandRunner(), channel, _presenter(sdk, settings), settings
    )

    handler(None, "!echo hi")
    _run_worker(sdk.runtime)

    assert _panels(sdk) == []


@posix_only
def test_blocking_refuses_command_that_is_not_allowed_and_does_not_lock(tmp_path: Path) -> None:
    sdk = FakeSdk()
    settings = TerminalSettings(block_timeout_seconds=5, interactive_commands=("pi",))
    handler = _blocking_handler(sdk, settings, tmp_path)

    handler(None, "!!echo done")

    assert not any(kind == "read_only" for kind, _ in sdk.runtime.calls)
    assert sdk.runtime.workers == []
    block = _panels(sdk)[-1]
    assert block["header"] == "> echo done"
    assert block["footer"] == "[not run]"
    assert "/terminal:allow echo" in block["body"]


@posix_only
def test_blocking_runs_program_once_it_is_allowed(tmp_path: Path) -> None:
    sdk = FakeSdk()
    settings = TerminalSettings(interactive_commands=())
    _store(tmp_path).add("cat")
    handler = _blocking_handler(sdk, settings, tmp_path)

    handler(None, "!!cat")

    assert ("read_only", True) in sdk.runtime.calls
    assert len(sdk.runtime.workers) == 1
    assert _panels(sdk) == []


@posix_only
def test_interactive_command_runs_live_and_unlocks_when_session_exits(tmp_path: Path) -> None:
    sdk = FakeSdk()
    settings = TerminalSettings(block_timeout_seconds=5, interactive_commands=("cat",))
    handler = _blocking_handler(sdk, settings, tmp_path)

    async def scenario() -> None:
        handler(None, "!!cat")
        _, worker = sdk.runtime.workers[-1]
        task = asyncio.ensure_future(worker(None))
        while not any(kind == "live" for kind, _ in sdk.runtime.calls):
            await asyncio.sleep(0.01)
        session = next(value for kind, value in sdk.runtime.calls if kind == "live")
        assert ("read_only", True) in sdk.runtime.calls
        sdk.runtime.live_on_exit()
        await asyncio.wait_for(task, timeout=5)
        assert session.is_running is False

    asyncio.run(scenario())

    assert sdk.runtime.calls[-1] == ("read_only", False)
    assert _panels(sdk) == []


def test_blocking_ignores_empty_command(tmp_path: Path) -> None:
    sdk = FakeSdk()
    settings = TerminalSettings()
    handler = _blocking_handler(sdk, settings, tmp_path)

    handler(None, "!!   ")

    assert sdk.runtime.calls == []
    assert sdk.runtime.workers == []


@posix_only
def test_bang_inline_replaces_only_the_bang_segment() -> None:
    sdk = FakeSdk()
    bus = FakeBus()
    channel = TerminalOutputChannel(bus, ttl_seconds=10)
    settings = TerminalSettings(show_bang_in_terminal=False)
    handler = BangCommandHandler(
        sdk, "brave-terminal", CommandRunner(), channel, _presenter(sdk, settings), settings
    )
    raw = "/command !printf 'a\\nb'"

    handler.expand_inline(None, raw, raw.index("!"))
    _run_worker(sdk.runtime)

    assert ("text", "/command a b") in sdk.runtime.calls
    assert bus.published[0][0] == TERMINAL_CHANNEL
    assert _panels(sdk) == []


def test_bang_inline_ignores_empty_command() -> None:
    sdk = FakeSdk()
    channel = TerminalOutputChannel(FakeBus(), ttl_seconds=10)
    settings = TerminalSettings()
    handler = BangCommandHandler(
        sdk, "brave-terminal", CommandRunner(), channel, _presenter(sdk, settings), settings
    )

    handler.expand_inline(None, "/command ! ", 9)

    assert sdk.runtime.workers == []


def test_provide_services_registers_prefixes_without_spawning_workers() -> None:
    sdk = FakeSdk()
    bus = FakeBus()
    extension = TerminalExtension()
    extension.on_initialize({"ttl_seconds": 4})
    context = SimpleNamespace(services={"tui.sdk": sdk}, bus=bus)

    assert extension.provide_services(context) == {}

    assert set(sdk.runtime.prefixes) == {"!", "!!"}
    assert set(sdk.runtime.inline_prefixes) == {"!"}
    assert set(sdk.commands.registered) == {"/terminal:allow", "/terminal:disallow"}
    assert sdk.runtime.workers == []
    assert TERMINAL_CHANNEL in bus.channels
    assert "terminal.shell" in default_session_state_registry().keys()


def test_first_prefix_input_starts_purge_worker_once() -> None:
    sdk = FakeSdk()
    bus = FakeBus()
    extension = TerminalExtension()
    extension.on_initialize({})
    extension.provide_services(SimpleNamespace(services={"tui.sdk": sdk}, bus=bus))

    sdk.runtime.prefixes["!!"](None, "!!")
    sdk.runtime.prefixes["!"](None, "!")

    assert [name for name, _ in sdk.runtime.workers] == ["terminal-ttl-purge"]


def test_extension_without_tui_sdk_registers_nothing() -> None:
    extension = TerminalExtension()
    context = SimpleNamespace(services={}, bus=FakeBus())

    assert extension.provide_services(context) == {}
    assert extension.run(context) == []
