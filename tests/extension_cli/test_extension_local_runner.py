"""Tests for the local extension runner."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave.extension_cli.extension_local_runner import ExtensionLocalRunner
from brave.app_runner import AppRunner
from doubles.extension_cli.output import Output


def test_run_prints_outputs_and_returns_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: list[list[str]] = []

    def fake_run_platform(self: AppRunner, extension_paths: list[str], *args: object, **kwargs: object):
        seen.append(extension_paths)
        return None, [Output()]

    monkeypatch.setattr(AppRunner, "run_platform", fake_run_platform)

    code = ExtensionLocalRunner().run(tmp_path)

    assert code == 0
    assert seen == [[str(tmp_path)]]
    assert "[greeting] hello" in capsys.readouterr().out


def test_run_defaults_to_warning_log_level(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    levels: list[object] = []

    def fake_run_platform(self: AppRunner, extension_paths: list[str], *args: object, **kwargs: object):
        levels.append(kwargs.get("log_level"))
        return None, []

    monkeypatch.setattr(AppRunner, "run_platform", fake_run_platform)

    ExtensionLocalRunner().run(tmp_path)

    assert levels == ["warning"]


def test_run_wraps_platform_failure_with_fix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def failing_run_platform(self: AppRunner, *args: object, **kwargs: object):
        raise RuntimeError("boom")

    monkeypatch.setattr(AppRunner, "run_platform", failing_run_platform)

    with pytest.raises(ExtensionCliError) as info:
        ExtensionLocalRunner().run(tmp_path)

    assert "boom" in str(info.value)
    assert "brave-core-sdk extension validate" in info.value.fix
