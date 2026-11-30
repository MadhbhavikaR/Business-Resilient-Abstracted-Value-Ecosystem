"""Coordinate CLI argument handling and one-shot platform execution."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import getpass
import json
import logging
import os
from pathlib import Path
import sys
import time
from typing import Any, Iterator

from brave.bootstrap import BootstrapCompositionRoot
from brave.core.config.models import Config
from brave.core.exceptions.config_error import ConfigError
from brave.core.exceptions.extension_error import ExtensionError
from brave.core.extensions.registry import ExtensionRegistry
from brave.core.secrets import SessionSecretStore
from brave.core.secrets.home_path import BRAVE_HOME_ENV
from brave.engine import Engine, ServiceRegistry, configure_logging
from brave.exec_cli import ExecCommand
from brave.exec_cli.command_catalog import CommandCatalog
from brave.master_key_mode import MasterKeyMode
from brave.extension_cli import ExtensionLocalRunner
from brave.serve_command import ServeCommand
from brave.session_cli import SessionCommand
from brave_core_sdk.cli_command import CliCommand
from brave_core_sdk.extension_cli import ExtensionCommandRouter
from brave_core_sdk.output import Output

_logger: logging.Logger = logging.getLogger(__name__)
_MASTER_KEY_ENV = "BRAVE_MASTER_KEY"
_MASTER_KEY_MODE_ENV = "BRAVE_MASTER_KEY_MODE"
_ALLOWED_MASTER_KEY_MODES: tuple[str, ...] = tuple(mode.value for mode in MasterKeyMode)


def _live_cli_commands(engine: Engine) -> tuple[CliCommand, ...]:
    """Return the CLI commands of the engine's current extensions.

    The catalog is rebuilt on each call so that hot-reloaded extensions are included.
    """
    catalog = CommandCatalog.build(engine.extensions, engine.config)
    return tuple(entry.command for entry in catalog.entries())


class AppRunner:
    """Coordinate CLI argument handling and one-shot platform execution."""

    def start_platform(
        self,
        extension_paths: list[str],
        config_files: list[str] | None = None,
        environ: dict[str, str] | None = None,
        master_key_mode: str = MasterKeyMode.AUTO.value,
        log_level: str | None = None,
    ) -> Engine:
        """Wire registry, config, and services, then start extensions without running them.

        ``log_level`` overrides ``log.level`` with the highest precedence.
        The caller owns the returned engine and must call ``stop()``.
        """
        env: dict[str, str] = dict(os.environ if environ is None else environ)
        registry: ExtensionRegistry = BootstrapCompositionRoot.build_extension_registry(extension_paths)
        overrides: dict[str, str] | None = {"log.level": log_level} if log_level else None
        config: Config = BootstrapCompositionRoot.build_config(
            list(config_files or []),
            environ=env,
            extensions=registry,
            overrides=overrides,
        )

        services = ServiceRegistry()
        resolved_mode: MasterKeyMode = self._resolve_master_key_mode(master_key_mode, config, env)
        if resolved_mode is MasterKeyMode.MANAGED:
            self._warn_managed_key_mode()
        secret_store: SessionSecretStore = self._build_session_secret_store(resolved_mode, env)
        services.add("secrets.store", secret_store)
        services.add("engine.registry", registry)

        engine = Engine(config, services=services)
        engine.start(registry)
        engine.services.add("cli.commands", lambda: _live_cli_commands(engine))
        return engine

    def run_platform(
        self,
        extension_paths: list[str],
        config_files: list[str] | None = None,
        environ: dict[str, str] | None = None,
        master_key_mode: str = MasterKeyMode.AUTO.value,
        log_level: str | None = None,
    ) -> tuple[Engine, list[Output]]:
        """Wire registry + config + engine, run once, stop, and return outputs."""
        engine = self.start_platform(
            extension_paths,
            config_files,
            environ=environ,
            master_key_mode=master_key_mode,
            log_level=log_level,
        )
        try:
            outputs: list[Output] = engine.run()
        finally:
            engine.stop()
        return engine, outputs

    def main(self, argv: list[str] | None = None) -> int:
        """Run discovered extensions and print one line per output."""
        args_list: list[str] = list(sys.argv[1:] if argv is None else argv)
        if args_list and args_list[0] == "add":
            return self._main_add(args_list[1:])
        if args_list and args_list[0] == "extension":
            router = ExtensionCommandRouter(run_handler=ExtensionLocalRunner().run)
            return router.main(args_list[1:])
        if args_list and args_list[0] == "serve":
            return ServeCommand().main(args_list[1:])
        if args_list and args_list[0] == "exec":
            return ExecCommand(self).main(args_list[1:])
        if args_list and args_list[0] == "session":
            return SessionCommand().main(args_list[1:])

        parser = argparse.ArgumentParser(description="Run BRAVE with discovered extensions.")
        parser.add_argument(
            "extensions",
            nargs="*",
            default=None,
            help=(
                "extension sources: local paths, local:<path>, pypi:<pkg>==<ver>, git:<repo>, zip:<archive>"
            ),
        )
        parser.add_argument(
            "--config",
            action="append",
            dest="configs",
            default=[],
            metavar="FILE",
            help="central config file, repeatable in precedence order",
        )
        parser.add_argument(
            "--master-key-mode",
            choices=_ALLOWED_MASTER_KEY_MODES,
            default=MasterKeyMode.AUTO.value,
            help=(
                "secrets master-key mode: auto|prompt|env|managed "
                "(auto prompts on TTY, otherwise managed unless env key exists)"
            ),
        )
        args: argparse.Namespace = parser.parse_args(args_list)
        extension_paths: list[str] = list(args.extensions or [])
        if not extension_paths:
            print("no extension paths given — starting an empty platform", file=sys.stderr)
        configure_logging()
        try:
            _, outputs = self.run_platform(
                extension_paths,
                args.configs,
                master_key_mode=str(args.master_key_mode),
            )
        except (ConfigError, ExtensionError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
        except Exception:
            _logger.exception("BRAVE platform run failed")
            return 1

        for output in outputs:
            print(f"[{output.type_name}] {output.payload}")
        return 0

    def _main_add(self, argv: list[str]) -> int:
        parser = argparse.ArgumentParser(
            prog="brave add",
            description="Record and validate an extension source for future BRAVE runs.",
        )
        parser.add_argument(
            "source",
            help=(
                "extension source: local:<path>, pypi:<pkg>==<ver>, git:<repo>, zip:<archive>, or folder path"
            ),
        )
        args: argparse.Namespace = parser.parse_args(argv)

        source: str = str(args.source).strip()
        if not source:
            print("extension source must be non-empty", file=sys.stderr)
            return 2

        try:
            BootstrapCompositionRoot.build_extension_registry([source])
        except Exception as exc:
            _logger.exception("failed to add extension source %s", source)
            print(f"failed to add extension source {source}: {exc}", file=sys.stderr)
            return 1

        home: Path = Path(str(os.environ.get(BRAVE_HOME_ENV) or "~/.brave")).expanduser()
        home.mkdir(parents=True, exist_ok=True)
        sources_file: Path = home / "extensions.sources"
        lock_file = sources_file.with_suffix(".sources.lock")
        try:
            with self._acquire_lockfile(lock_file):
                existing = self._read_sources(sources_file)
                if source not in existing:
                    existing.append(source)
                    self._atomic_write_sources(sources_file, existing)
        except (OSError, ValueError) as exc:
            _logger.exception("failed to update extension source registry %s", sources_file)
            print(f"failed to record extension source {source}: {exc}", file=sys.stderr)
            return 1

        print(f"added extension source: {source}")
        print(f"registry file: {sources_file}")
        return 0

    @staticmethod
    def _read_sources(sources_file: Path) -> list[str]:
        if not sources_file.is_file():
            return []
        return [
            line.strip() for line in sources_file.read_text(encoding="utf-8").splitlines() if line.strip()
        ]

    @staticmethod
    def _atomic_write_sources(sources_file: Path, entries: list[str]) -> None:
        tmp_file = sources_file.with_suffix(".sources.tmp")
        tmp_file.write_text("\n".join(entries) + "\n", encoding="utf-8")
        os.replace(tmp_file, sources_file)

    @staticmethod
    def _acquire_lockfile(
        lock_file: Path,
        *,
        timeout_seconds: float = 5.0,
        stale_after_seconds: float = 30.0,
    ) -> Iterator[None]:
        return AppRunner._lockfile_guard(lock_file, timeout_seconds, stale_after_seconds)

    @staticmethod
    @contextmanager
    def _lockfile_guard(
        lock_file: Path,
        timeout_seconds: float,
        stale_after_seconds: float,
    ) -> Iterator[None]:
        deadline = time.monotonic() + timeout_seconds
        fd: int | None = None
        while True:
            try:
                fd = os.open(lock_file, os.O_CREAT | os.O_EXCL | os.O_RDWR)
                payload = {
                    "pid": os.getpid(),
                    "created_at_epoch": time.time(),
                }
                os.write(fd, json.dumps(payload).encode("utf-8"))
                break
            except FileExistsError as exc:
                AppRunner._clear_stale_lockfile(lock_file, stale_after_seconds)
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"timed out waiting for lock: {lock_file}") from exc
                time.sleep(0.05)

        try:
            yield
        finally:
            if fd is not None:
                os.close(fd)
            try:
                lock_file.unlink()
            except FileNotFoundError:
                pass

    @staticmethod
    def _clear_stale_lockfile(lock_file: Path, stale_after_seconds: float) -> None:
        try:
            age_seconds = time.time() - lock_file.stat().st_mtime
        except FileNotFoundError:
            return
        if age_seconds < stale_after_seconds:
            return
        try:
            lock_file.unlink()
        except FileNotFoundError:
            return

    def _resolve_master_key_mode(
        self,
        mode: str,
        config: Any,
        environ: dict[str, str],
    ) -> MasterKeyMode:
        requested_mode: MasterKeyMode | None = self._mode_from_value(mode, allow_auto=True)
        if requested_mode is None:
            allowed: str = ", ".join(_ALLOWED_MASTER_KEY_MODES)
            raise ValueError(f"master key mode must be one of: {allowed}")
        if requested_mode is not MasterKeyMode.AUTO:
            return requested_mode

        config_mode: MasterKeyMode | None = self._mode_from_value(
            config.get("security.master_key.mode", ""),
            allow_auto=False,
        )
        if config_mode is not None:
            return config_mode

        env_mode: MasterKeyMode | None = self._mode_from_value(
            environ.get(_MASTER_KEY_MODE_ENV, ""),
            allow_auto=False,
        )
        if env_mode is not None:
            return env_mode

        if str(environ.get(_MASTER_KEY_ENV, "")).strip():
            return MasterKeyMode.ENV
        if sys.stdin.isatty() and sys.stdout.isatty():
            return MasterKeyMode.PROMPT
        raise ValueError(
            "master key mode 'auto' needs a terminal or BRAVE_MASTER_KEY for headless runs. "
            "fix: export BRAVE_MASTER_KEY='<your master key>' and BRAVE_MASTER_KEY_MODE=env, "
            "or pass --master-key-mode managed to use an on-disk key without a password"
        )

    def _mode_from_value(self, value: Any, *, allow_auto: bool) -> MasterKeyMode | None:
        normalized: str = str(value or "").strip().lower()
        if not normalized:
            return None
        for mode in MasterKeyMode:
            if mode.value == normalized:
                if mode is MasterKeyMode.AUTO and not allow_auto:
                    return None
                return mode
        return None

    @staticmethod
    def _warn_managed_key_mode() -> None:
        """Warn that the on-disk managed key protects session data weakly."""
        message: str = (
            "================================================================="
            "Warning: master key mode 'managed' stores the session key and "
            "secrets next to each other! Anyone with access to your home "
            "folder can decrypt your sessions. This is not safe."
            " "
            "Recommended: use the master password. "
            "fix: use --master-key-mode prompt, or set BRAVE_MASTER_KEY and "
            "BRAVE_MASTER_KEY_MODE=env"
        )
        _logger.warning(message)
        print(message, file=sys.stderr)

    def _build_session_secret_store(
        self,
        mode: MasterKeyMode,
        environ: dict[str, str],
    ) -> SessionSecretStore:
        home: Path = Path(str(environ.get(BRAVE_HOME_ENV) or "~/.brave")).expanduser()
        secret_path: Path = home / "secrets.enc"

        if mode is MasterKeyMode.MANAGED:
            return SessionSecretStore(path=secret_path, allow_managed_key=True)

        if mode is MasterKeyMode.ENV:
            raw = str(environ.get(_MASTER_KEY_ENV) or "")
            if not raw:
                raise ValueError(
                    "master key mode 'env' requires BRAVE_MASTER_KEY to be set. "
                    "fix: export BRAVE_MASTER_KEY='<your master key>' "
                    "or use --master-key-mode prompt"
                )
            store = SessionSecretStore(path=secret_path, allow_managed_key=False)
            if store.needs_master_key_setup():
                store.unlock(raw, confirm_master_key=raw)
            else:
                store.unlock(raw)
            return store

        if mode is MasterKeyMode.PROMPT:
            if not (sys.stdin.isatty() and sys.stdout.isatty()):
                raise ValueError("master key mode 'prompt' requires an interactive terminal")
            store = SessionSecretStore(path=secret_path, allow_managed_key=False)
            raw: str = getpass.getpass("BRAVE master key: ")
            if not raw:
                raise ValueError("master key prompt cannot be empty")

            if store.needs_master_key_setup():
                print(
                    "Warning: this master key cannot be recovered if lost. Keep it safe.",
                    file=sys.stderr,
                )
                confirm: str = getpass.getpass("Confirm BRAVE master key: ")
                if confirm != raw:
                    raise ValueError("master key confirmation does not match")
                store.unlock(raw, confirm_master_key=confirm)
            else:
                store.unlock(raw)
            return store

        raise ValueError(f"unsupported master key mode: {mode.value}")
