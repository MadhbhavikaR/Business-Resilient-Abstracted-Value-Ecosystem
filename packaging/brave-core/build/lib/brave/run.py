"""Command-line entry point that runs the platform with discovered extensions."""

from __future__ import annotations

import argparse
import getpass
import logging
import os
from pathlib import Path
import sys
from typing import Any

from brave.bootstrap import build_config, build_extension_registry
from brave.core.secrets import SessionSecretStore
from brave.core.secrets.home_path import BRAVE_HOME_ENV
from brave.engine import Engine, ServiceRegistry, configure_logging

_log = logging.getLogger(__name__)
_MASTER_KEY_ENV = "BRAVE_MASTER_KEY"
_MASTER_KEY_MODE_ENV = "BRAVE_MASTER_KEY_MODE"
_ALLOWED_MASTER_KEY_MODES = ("auto", "prompt", "env", "managed")


def run_platform(
    extension_paths: list[str],
    config_files: list[str] = (),
    environ: dict[str, str] | None = None,
    master_key_mode: str = "auto",
) -> tuple[Engine, list[Any]]:
    """Wire registry + config + engine, run once, stop, return results.

    Secrets are exposed as service ``secrets.store`` using one of four modes:
    ``auto`` (default), ``prompt``, ``env``, or ``managed``. Prompt/env modes
    keep master keys in memory only and never write sidecar key material.
    """
    env = dict(os.environ if environ is None else environ)
    registry = build_extension_registry(extension_paths)
    config = build_config(config_files, environ=env, extensions=registry)

    services = ServiceRegistry()
    resolved_mode = _resolve_master_key_mode(master_key_mode, config, env)
    secret_store = _build_session_secret_store(resolved_mode, env)
    services.add("secrets.store", secret_store)
    services.add("engine.registry", registry)

    engine = Engine(config, services=services)
    engine.start(registry)
    try:
        outputs = engine.run()
    finally:
        engine.stop()
    return engine, outputs


def main(argv: list[str] | None = None) -> int:
    """Run discovered extensions and print their bus outputs.

    Platform failures are logged with the traceback (stderr via central
    logging) and reported as exit code 1; successful runs print one line per
    output on stdout and return 0.
    """
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] == "add":
        return _main_add(args_list[1:])

    parser = argparse.ArgumentParser(description="Run BRAVE with discovered extensions.")
    parser.add_argument(
        "extensions",
        nargs="*",
        default=None,
        help=(
            "extension sources: local paths, local:<path>, pypi:<pkg>==<ver>, "
            "git:<repo>, zip:<archive>"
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
        default="auto",
        help=(
            "secrets master-key mode: auto|prompt|env|managed "
            "(auto prompts on TTY, otherwise managed unless env key exists)"
        ),
    )
    args = parser.parse_args(args_list)
    extension_paths = list(args.extensions or [])
    if not extension_paths:
        print("no extension paths given — starting an empty platform", file=sys.stderr)
    configure_logging()  # default info; the engine re-applies resolved log.level below
    try:
        _, outputs = run_platform(
            extension_paths,
            args.configs,
            master_key_mode=str(args.master_key_mode),
        )
    except Exception:  # noqa: BLE001 - CLI runtime boundary
        _log.exception("BRAVE platform run failed")
        return 1
    for output in outputs:
        print(f"[{output.type_name}] {output.payload}")
    return 0


def _main_add(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="brave add",
        description="Record and validate an extension source for future BRAVE runs.",
    )
    parser.add_argument(
        "source",
        help=(
            "extension source: local:<path>, pypi:<pkg>==<ver>, "
            "git:<repo>, zip:<archive>, or folder path"
        ),
    )
    args = parser.parse_args(argv)

    source = str(args.source).strip()
    if not source:
        print("extension source must be non-empty", file=sys.stderr)
        return 2

    try:
        # Validates/installs source using existing extension resolution rules.
        build_extension_registry([source])
    except Exception as exc:  # noqa: BLE001 - CLI runtime boundary
        _log.exception("failed to add extension source %s", source)
        print(f"failed to add extension source {source}: {exc}", file=sys.stderr)
        return 1

    home = Path(str(os.environ.get(BRAVE_HOME_ENV) or "~/.brave")).expanduser()
    home.mkdir(parents=True, exist_ok=True)
    sources_file = home / "extensions.sources"

    existing: list[str] = []
    if sources_file.is_file():
        existing = [
            line.strip()
            for line in sources_file.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    if source not in existing:
        existing.append(source)
        sources_file.write_text("\n".join(existing) + "\n", encoding="utf-8")

    print(f"added extension source: {source}")
    print(f"registry file: {sources_file}")
    return 0


def _resolve_master_key_mode(mode: str, config, environ: dict[str, str]) -> str:
    raw = (mode or "auto").strip().lower()
    if raw not in _ALLOWED_MASTER_KEY_MODES:
        raise ValueError("master key mode must be one of: " + ", ".join(_ALLOWED_MASTER_KEY_MODES))
    if raw != "auto":
        return raw

    config_mode = str(config.get("security.master_key.mode", "")).strip().lower()
    if config_mode in ("prompt", "env", "managed"):
        return config_mode

    env_mode = str(environ.get(_MASTER_KEY_MODE_ENV, "")).strip().lower()
    if env_mode in ("prompt", "env", "managed"):
        return env_mode

    if str(environ.get(_MASTER_KEY_ENV, "")).strip():
        return "env"
    if sys.stdin.isatty() and sys.stdout.isatty():
        return "prompt"
    return "managed"


def _build_session_secret_store(mode: str, environ: dict[str, str]) -> SessionSecretStore:
    home = Path(str(environ.get(BRAVE_HOME_ENV) or "~/.brave")).expanduser()
    secret_path = home / "secrets.enc"

    if mode == "managed":
        return SessionSecretStore(path=secret_path, allow_managed_key=True)

    if mode == "env":
        raw = str(environ.get(_MASTER_KEY_ENV) or "")
        if not raw:
            raise ValueError("master key mode 'env' requires BRAVE_MASTER_KEY to be set")
        store = SessionSecretStore(path=secret_path, allow_managed_key=False)
        if store.needs_master_key_setup():
            store.unlock(raw, confirm_master_key=raw)
        else:
            store.unlock(raw)
        return store

    if mode == "prompt":
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            raise ValueError("master key mode 'prompt' requires an interactive terminal")
        store = SessionSecretStore(path=secret_path, allow_managed_key=False)
        raw = getpass.getpass("BRAVE master key: ")
        if not raw:
            raise ValueError("master key prompt cannot be empty")

        if store.needs_master_key_setup():
            print(
                "Warning: this master key cannot be recovered if lost. Keep it safe.",
                file=sys.stderr,
            )
            confirm = getpass.getpass("Confirm BRAVE master key: ")
            if confirm != raw:
                raise ValueError("master key confirmation does not match")
            store.unlock(raw, confirm_master_key=confirm)
        else:
            store.unlock(raw)
        return store

    raise ValueError(f"unsupported master key mode: {mode}")


if __name__ == "__main__":
    sys.exit(main())
