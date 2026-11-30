"""Tests for the command-line platform runner."""

import io
import logging
import os
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone

import pytest

from brave.core.secrets import SessionSecretStore
from brave.engine.logging_setup import _HANDLER_MARKER
from brave.app_runner import AppRunner
from doubles.root.fake_engine import FakeEngine
from doubles.root.fake_extension import FakeExtension
from doubles.root.timeout_lock import TimeoutLock


@pytest.fixture(autouse=True)
def reset_root_logging():
    """Remove handlers installed by configure_logging so tests stay isolated."""
    root = logging.getLogger()
    original_level = root.level
    for handler in list(root.handlers):
        if getattr(handler, _HANDLER_MARKER, False):
            root.removeHandler(handler)
    yield
    for handler in list(root.handlers):
        if getattr(handler, _HANDLER_MARKER, False):
            root.removeHandler(handler)
    root.setLevel(original_level)


@pytest.fixture(autouse=True)
def brave_home_dir(tmp_path, monkeypatch):
    directory = tmp_path / "home"
    monkeypatch.setenv("BRAVE_HOME", str(directory))
    return directory


@pytest.fixture
def runner() -> AppRunner:
    return AppRunner()


def _hello_world(tmp_path):
    directory = tmp_path / "extensions" / "hello-world"
    directory.mkdir(parents=True)
    source_dir = directory / "src"
    source_dir.mkdir(parents=True)
    (directory / "extension.yaml").write_text(
        "name: hello-world\nentry_point: hello_world:HelloWorldExtension\n"
    )
    (directory / "config.yaml").write_text("times: 2\n")
    (source_dir / "hello_world.py").write_text(
        "from brave.core.bus import Output\n"
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "class HelloWorldExtension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="hello-world")\n'
        "        self._section = {}\n"
        "    def on_initialize(self, config=None) -> None:\n"
        "        self._section = dict(config or {})\n"
        "    def run(self, context):\n"
        '        times = int(self._section.get("times", 1))\n'
        "        return [\n"
        '            Output(type_name="hello.world.message",'
        ' payload={"round": i + 1}, producer=self.name)\n'
        "            for i in range(times)\n"
        "        ]\n"
    )
    return str(tmp_path / "extensions")


def test_run_platform_returns_engine_and_outputs(tmp_path, runner):
    engine, outputs = runner.run_platform([_hello_world(tmp_path)], master_key_mode="managed")
    assert len(outputs) == 2
    assert all(o.type_name == "hello.world.message" for o in outputs)
    assert engine.lifecycle.state_of("hello-world") == "stopped"


def test_main_prints_outputs(tmp_path, runner):
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = runner.main([_hello_world(tmp_path), "--master-key-mode", "managed"])
    lines = [line for line in buffer.getvalue().splitlines() if line]
    assert code == 0
    assert len(lines) == 2
    assert all(line.startswith("[hello.world.message]") for line in lines)


def test_main_applies_config_file_overrides(tmp_path, runner):
    config_file = tmp_path / "base.yaml"
    config_file.write_text("extensions.hello-world.times: 5\n")
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        runner.main([_hello_world(tmp_path), "--config", str(config_file), "--master-key-mode", "managed"])
    lines = [line for line in buffer.getvalue().splitlines() if line]
    assert len(lines) == 5


def test_main_without_paths_runs_empty_platform(runner):
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = runner.main(["--master-key-mode", "managed"])
    assert code == 0
    assert out.getvalue().strip() == ""
    assert "no extension paths" in err.getvalue()


def test_run_platform_registers_secrets_store_service(brave_home_dir, runner):
    engine, outputs = runner.run_platform([], master_key_mode="managed")

    assert outputs == []
    store = engine.services.get("secrets.store")
    assert isinstance(store, SessionSecretStore)
    assert store.path == brave_home_dir / "secrets.enc"
    assert oct(brave_home_dir.stat().st_mode & 0o777) == "0o700"


def test_extension_can_require_secrets_store_service(tmp_path, runner):
    plugin = tmp_path / "exts" / "consumer"
    plugin.mkdir(parents=True)
    source_dir = plugin / "src"
    source_dir.mkdir(parents=True, exist_ok=True)
    (plugin / "extension.yaml").write_text(
        "name: consumer\nentry_point: cons_t5:ConsumerT5Extension\n"
        "required_capabilities:\n  - secrets.store\n"
    )
    (source_dir / "cons_t5.py").write_text(
        "from brave.core.bus import Output\n"
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "class ConsumerT5Extension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="consumer")\n'
        "    def run(self, context):\n"
        '        store = context.services.get("secrets.store")\n'
        "        return [\n"
        "            Output("
        '                type_name="t5.result", payload={"size": len(store)}, producer=self.name\n'
        "            )\n"
        "        ]\n"
    )

    engine, outputs = runner.run_platform([str(tmp_path / "exts")], master_key_mode="managed")
    assert [o.payload for o in outputs] == [{"size": 0}]


def test_run_platform_without_paths_returns_no_outputs(runner):
    engine, outputs = runner.run_platform([], master_key_mode="managed")
    assert outputs == []


def test_run_platform_env_mode_requires_env_key(tmp_path, runner):
    with pytest.raises(ValueError, match="requires BRAVE_MASTER_KEY"):
        runner.run_platform([_hello_world(tmp_path)], environ={}, master_key_mode="env")


def test_auto_mode_headless_without_key_fails_with_fix_hint(tmp_path, runner, monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False, raising=False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: False, raising=False)
    with pytest.raises(ValueError, match="fix:.*BRAVE_MASTER_KEY"):
        runner.run_platform([_hello_world(tmp_path)], environ={}, master_key_mode="auto")


def _boom_extension(tmp_path):
    directory = tmp_path / "extensions" / "boom-world"
    directory.mkdir(parents=True)
    source_dir = directory / "src"
    source_dir.mkdir(parents=True, exist_ok=True)
    (directory / "extension.yaml").write_text(
        "name: boom-world\nentry_point: boom_world:BoomWorldExtension\n"
    )
    (source_dir / "boom_world.py").write_text(
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "class BoomWorldExtension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="boom-world")\n'
        "    def on_initialize(self, config=None) -> None:\n"
        "        raise RuntimeError('kaboom')\n"
    )
    return str(tmp_path / "extensions")


def test_main_returns_1_and_logs_failure_to_stderr(tmp_path, runner):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = runner.main([_boom_extension(tmp_path), "--master-key-mode", "managed"])
    assert code == 1
    assert stdout.getvalue() == ""
    text = stderr.getvalue()
    assert "BRAVE platform run failed" in text
    assert "RuntimeError: kaboom" in text


def test_main_add_writes_source_once(monkeypatch, runner, brave_home_dir):
    monkeypatch.setattr(
        "brave.app_runner.BootstrapCompositionRoot.build_extension_registry",
        lambda sources: object(),
    )

    first = runner._main_add(["local:extensions/brave-auth"])
    second = runner._main_add(["local:extensions/brave-auth"])

    assert first == 0
    assert second == 0
    sources_file = brave_home_dir / "extensions.sources"
    lines = [line for line in sources_file.read_text(encoding="utf-8").splitlines() if line]
    assert lines == ["local:extensions/brave-auth"]


def test_main_add_returns_1_when_lock_times_out(monkeypatch, runner):
    monkeypatch.setattr(
        "brave.app_runner.BootstrapCompositionRoot.build_extension_registry",
        lambda sources: object(),
    )

    monkeypatch.setattr(runner, "_acquire_lockfile", lambda *args, **kwargs: TimeoutLock())

    stderr = io.StringIO()
    with redirect_stderr(stderr):
        code = runner._main_add(["local:extensions/brave-auth"])

    assert code == 1
    assert "failed to record extension source" in stderr.getvalue()


def test_acquire_lockfile_clears_stale_lock(tmp_path):
    lock_path = tmp_path / "extensions.sources.lock"
    lock_path.write_text("stale", encoding="utf-8")
    stale_time = datetime.now(timezone.utc) - timedelta(seconds=60)
    epoch = stale_time.timestamp()
    os.utime(lock_path, (epoch, epoch))

    with AppRunner._acquire_lockfile(lock_path, timeout_seconds=0.1, stale_after_seconds=1.0):
        assert lock_path.exists()


def test_live_cli_commands_reflects_current_extensions():
    """Commands added after startup appear on the next call."""
    from brave.app_runner import _live_cli_commands
    from brave_core_sdk import CliCommand

    alpha = CliCommand(name="alpha", summary="Alpha", handler=lambda inputs: None)
    beta = CliCommand(name="beta", summary="Beta", handler=lambda inputs: None)
    engine = FakeEngine({"one": FakeExtension((beta,))})

    assert [c.name for c in _live_cli_commands(engine)] == ["beta"]

    engine.extensions["two"] = FakeExtension((alpha,))

    assert [c.name for c in _live_cli_commands(engine)] == ["alpha", "beta"]


def test_managed_key_mode_warns_at_start(tmp_path):
    """Managed-key mode prints a warning that recommends the master password."""
    stderr = io.StringIO()
    with redirect_stderr(stderr):
        engine = AppRunner().start_platform(
            [],
            environ={"BRAVE_HOME": str(tmp_path)},
            master_key_mode="managed",
        )
    try:
        assert "master key mode 'managed'" in stderr.getvalue()
        assert "Recommended: use the master password" in stderr.getvalue()
    finally:
        engine.stop()


def test_prompt_mode_does_not_warn_managed_key(tmp_path, monkeypatch):
    """Other master-key modes never print the managed-key warning."""
    monkeypatch.setenv("BRAVE_MASTER_KEY", "test-master-key")
    stderr = io.StringIO()
    with redirect_stderr(stderr):
        engine = AppRunner().start_platform(
            [],
            environ={"BRAVE_HOME": str(tmp_path), "BRAVE_MASTER_KEY": "test-master-key"},
            master_key_mode="env",
        )
    try:
        assert "master key mode 'managed'" not in stderr.getvalue()
    finally:
        engine.stop()
