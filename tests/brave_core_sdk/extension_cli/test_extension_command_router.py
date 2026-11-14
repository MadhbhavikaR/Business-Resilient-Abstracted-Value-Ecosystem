"""Tests for the ``brave extension`` command router."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave_core_sdk.extension_cli.extension_command_router import ExtensionCommandRouter


def test_init_then_validate_succeeds(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "my-extension"

    assert ExtensionCommandRouter().main(["init", str(target)]) == 0
    assert ExtensionCommandRouter().main(["validate", str(target)]) == 0

    out = capsys.readouterr().out
    assert "created 11 files" in out
    assert "valid:" in out


def test_validate_failure_prints_diagnostics_and_returns_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "extension.yaml").write_text("name: my-extension\n", encoding="utf-8")

    code = ExtensionCommandRouter().main(["validate", str(tmp_path)])

    assert code == 1
    out = capsys.readouterr().out
    assert "error: extension.yaml: entry_point" in out
    assert "fix:" in out
    assert "invalid:" in out


def test_init_into_non_empty_directory_reports_error_and_returns_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")

    code = ExtensionCommandRouter().main(["init", str(tmp_path)])

    assert code == 1
    err = capsys.readouterr().err
    assert "error: directory" in err
    assert "fix:" in err


def test_run_stops_before_loading_when_validation_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "extension.yaml").write_text("name: my-extension\n", encoding="utf-8")
    calls: list[Path] = []

    code = ExtensionCommandRouter(run_handler=lambda root, **_: calls.append(root) or 0).main(
        ["run", str(tmp_path)]
    )

    assert code == 1
    assert calls == []
    assert "run stopped" in capsys.readouterr().err


def test_run_calls_handler_with_root_and_log_level(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "my-extension"
    ExtensionCommandRouter().main(["init", str(target)])
    calls: list[tuple[Path, str]] = []

    def handler(root: Path, log_level: str) -> int:
        calls.append((root, log_level))
        return 0

    code = ExtensionCommandRouter(run_handler=handler).main(["run", str(target), "--log-level", "info"])

    assert code == 0
    assert calls == [(target.resolve(), "info")]


def test_run_is_not_offered_without_run_handler() -> None:
    with pytest.raises(SystemExit):
        ExtensionCommandRouter().main(["run", "."])


def test_package_command_prints_archive_path(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "my-extension"
    ExtensionCommandRouter().main(["init", str(target)])

    code = ExtensionCommandRouter().main(["package", str(target)])

    assert code == 0
    assert "packaged:" in capsys.readouterr().out
    assert (target / "dist" / "my-extension-1.0.0.zip").is_file()


def test_missing_subcommand_exits_with_usage_error() -> None:
    with pytest.raises(SystemExit):
        ExtensionCommandRouter().main([])
