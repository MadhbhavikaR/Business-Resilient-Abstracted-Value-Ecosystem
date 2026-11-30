"""Hermetic tests for bin/harness/brave-harness-copilot.sh.

A stub uv controls runtime-cache discovery so tests never depend on the
developer's machine and never download a runtime.
"""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "bin" / "harness" / "brave-harness-copilot.sh"

_HARNESS_ENV_KEYS = {"COPILOT_CLI_PATH", "COPILOT_SKIP_CLI_DOWNLOAD"}


def _run(args: list[str], env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k not in _HARNESS_ENV_KEYS}
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=env,
        cwd=REPO_ROOT,
        timeout=120,
        check=False,
    )


def _fake_runtime(tmp_path: Path) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    exe = tmp_path / "copilot"
    exe.write_text("#!/bin/sh\\necho fake\\n", encoding="utf-8")
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
    return exe


def _isolated_environment(tmp_path: Path, runtime: Path | None = None) -> dict[str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    uv = bin_dir / "uv"
    uv.write_text("#!/bin/sh\\necho \\"$FAKE_COPILOT_CACHE_PATH\\"\\n", encoding="utf-8")
    uv.chmod(uv.stat().st_mode | stat.S_IXUSR)
    return {
        "PATH": f"{bin_dir}:/usr/bin:/bin",
        "FAKE_COPILOT_CACHE_PATH": str(runtime) if runtime is not None else "",
    }


def test_script_is_executable() -> None:
    assert os.access(SCRIPT, os.X_OK)


def test_help_exits_zero_and_names_harness() -> None:
    result = _run(["--help"])
    assert result.returncode == 0
    assert "brave-harness-copilot.sh" in result.stdout
    assert "--yes" in result.stdout


def test_unknown_argument_exits_two() -> None:
    result = _run(["bogus"])
    assert result.returncode == 2
    assert "unknown argument: bogus" in result.stderr


def test_missing_command_exits_two() -> None:
    result = _run([])
    assert result.returncode == 2
    assert "missing command" in result.stderr


def test_check_accepts_executable_override(tmp_path: Path) -> None:
    exe = _fake_runtime(tmp_path)
    result = _run(["check"], {"COPILOT_CLI_PATH": str(exe)})
    assert result.returncode == 0
    assert str(exe) in result.stdout


def test_check_rejects_missing_override_path(tmp_path: Path) -> None:
    missing = tmp_path / "no-such-copilot"
    result = _run(["check"], {"COPILOT_CLI_PATH": str(missing)})
    assert result.returncode == 1
    assert "fix:" in result.stderr


def test_install_refuses_when_override_is_set(tmp_path: Path) -> None:
    exe = _fake_runtime(tmp_path)
    result = _run(["install", "--yes"], {"COPILOT_CLI_PATH": str(exe)})
    assert result.returncode == 1
    assert "fix:" in result.stderr


def test_install_is_noop_when_runtime_present(tmp_path: Path) -> None:
    runtime = _fake_runtime(tmp_path / "cache")
    result = _run(["install", "--yes"], _isolated_environment(tmp_path, runtime))
    assert result.returncode == 0
    assert "Nothing to install" in result.stdout


def test_install_without_consent_and_no_tty_exits_two(tmp_path: Path) -> None:
    result = _run(["install"], _isolated_environment(tmp_path))
    assert result.returncode == 2
    assert "fix: rerun with --yes" in result.stderr


def test_install_respects_download_block(tmp_path: Path) -> None:
    env = _isolated_environment(tmp_path)
    env["COPILOT_SKIP_CLI_DOWNLOAD"] = "1"
    result = _run(["install", "--yes"], env)
    assert result.returncode == 1
    assert "COPILOT_SKIP_CLI_DOWNLOAD" in result.stderr
