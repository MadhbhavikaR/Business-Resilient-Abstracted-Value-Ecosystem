"""Bottom panel blocks built from finished commands."""

from __future__ import annotations

import os

from doubles.extensions.brave_terminal.fake_sdk import FakeSdk
from brave_terminal.brave_terminal_command_result import CommandResult
from brave_terminal.brave_terminal_output_file_store import OutputFileStore
from brave_terminal.brave_terminal_output_presenter import OutputPresenter
from brave_terminal.brave_terminal_settings import TerminalSettings


def _presenter(sdk: FakeSdk, preview_lines: int = 3) -> OutputPresenter:
    settings = TerminalSettings(output_preview_lines=preview_lines)
    return OutputPresenter(sdk, OutputFileStore(ttl_seconds=60), settings)


def test_short_output_has_no_file_and_no_notice() -> None:
    sdk = FakeSdk()

    _presenter(sdk).present("echo hi", CommandResult(0, "hi", False), 60, accent="magenta")

    assert sdk.runtime.blocks == [
        {
            "header": "> echo hi",
            "body": "hi",
            "footer": "[exit code 0]",
            "footer_style": "bold green",
            "preview_lines": 3,
            "notice": "",
            "accent": "magenta",
        }
    ]


def test_long_output_saves_file_and_adds_notice() -> None:
    sdk = FakeSdk()
    output = "1\n2\n3\n4\n5"

    _presenter(sdk).present("seq 5", CommandResult(0, output, False), 60, accent="cyan")

    block = sdk.runtime.blocks[0]
    notice = str(block["notice"])
    assert notice.startswith("Output truncated. Full output: ")
    path = notice.removeprefix("Output truncated. Full output: ")
    try:
        with open(path, encoding="utf-8") as handle:
            assert handle.read() == f"> seq 5\n{output}\n"
    finally:
        os.unlink(path)


def test_failed_exit_uses_red_footer() -> None:
    sdk = FakeSdk()

    _presenter(sdk).present("false", CommandResult(1, "", False), 60, accent="cyan")

    assert sdk.runtime.blocks[0]["footer"] == "[exit code 1]"
    assert sdk.runtime.blocks[0]["footer_style"] == "bold red"


def test_timeout_reports_killed_process() -> None:
    sdk = FakeSdk()

    _presenter(sdk).present("sleep 9", CommandResult(None, "", True), 2.5, accent="cyan")

    assert sdk.runtime.blocks[0]["footer"] == "[timed out after 2.5s; process killed]"


def test_save_failure_reports_notice_without_path(monkeypatch) -> None:
    sdk = FakeSdk()
    files = OutputFileStore(ttl_seconds=60)

    def fail(command: str, output: str) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(files, "save", fail)
    presenter = OutputPresenter(sdk, files, TerminalSettings(output_preview_lines=1))

    presenter.present("seq 3", CommandResult(0, "1\n2\n3", False), 60, accent="cyan")

    assert sdk.runtime.blocks[0]["notice"] == "Output truncated. Full output could not be saved."
