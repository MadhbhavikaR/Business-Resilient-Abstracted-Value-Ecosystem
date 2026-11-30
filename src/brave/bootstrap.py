"""Composition root that assembles the BRAVE core runtime."""

from __future__ import annotations

import logging
import os
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from brave.core.bus.bus import Bus
from brave.core.config.env import env_layer
from brave.core.config.file import load_config_file
from brave.core.config.models import Config
from brave.core.config.resolver import resolve_config
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.registry import ExtensionRegistry
from brave.core.extensions.resolution import build_extension_registry_from_sources
from brave.core.secrets.home_path import brave_home
from brave.core.secrets.secret_store import SecretStore

EXTENSION_DEFAULTS_FILENAMES = ("config.yaml", "config.yml", "config.json")

_HOME_DEFAULT: object = object()  # sentinel: resolve the user-home layer automatically
MASTER_KEY_ENV = "BRAVE_MASTER_KEY"

_log: logging.Logger = logging.getLogger(__name__)


class BootstrapCompositionRoot:
    """Creates and configures shared BRAVE runtime infrastructure."""

    @staticmethod
    def build_secret_store(
        path: str | Path | None = None,
        master_key: bytes | None = None,
        environ: dict[str, str] | None = None,
        allow_managed_key: bool = True,
    ) -> SecretStore:
        """Create the shared encrypted secrets store (default: ``~/.brave/secrets.enc``).

        Master key resolution order: explicit argument > non-empty
        ``BRAVE_MASTER_KEY`` environment variable (UTF-8 encoded) > managed sibling
        ``<stem>.key`` file (created on first use, only when managed keys are enabled).
        An explicitly resolved master key is never written into that file.
        """
        if master_key is None:
            env: Mapping[str, str] = os.environ if environ is None else environ
            raw: str = env.get(MASTER_KEY_ENV) or ""
            if raw:
                master_key = raw.encode("utf-8")
        return SecretStore(
            path=path,
            master_key=master_key,
            allow_managed_key=allow_managed_key,
        )

    @staticmethod
    def create_bus() -> Bus:
        """Create a fresh Core output bus."""
        return Bus()

    @staticmethod
    def build_extension_registry(
        paths: Iterable[str | Path],
        known: ExtensionRegistry | None = None,
    ) -> ExtensionRegistry:
        """Resolve extension sources and register manifests in a fresh registry.

        Supports local filesystem paths and source references:
        ``local:<path>``, ``pypi:<package>==<version>``, ``git:<repo>``, ``zip:<path>``.
        Manifests are registered in deterministic name order.
        """
        return build_extension_registry_from_sources(paths, known)

    @classmethod
    def build_config(
        cls,
        file_paths: Sequence[str | Path] = (),
        environ: dict[str, str] | None = None,
        prefix: str = "BRAVE",
        extensions: ExtensionRegistry | None = None,
        home_path: str | Path | None | object = _HOME_DEFAULT,
        overrides: Mapping[str, Any] | None = None,
    ) -> Config:
        """Resolve the platform configuration.

        Layer precedence (low to high): extension built-in defaults — the
        optional config.yaml/.yml/.json shipped next to each manifest, with
        keys namespaced under ``extensions.<name>.`` — then config files in
        the given order (layer name is the file stem), then the user-home layer —
        ``config.yaml`` inside ``$BRAVE_HOME`` or ``~/.brave``, overridable via an explicit
        ``home_path`` and skippable with ``home_path=None`` — then the environment layer,
        and finally ``overrides`` (used by command-line flags).
        ``environ`` defaults to os.environ (also used for resolving BRAVE_HOME).
        """
        layers: list[tuple[str, dict[str, Any]]] = []
        if extensions is not None:
            for name in extensions.names:
                manifest: ExtensionManifest = extensions.get(name)
                defaults_file: Path | None = cls.extension_defaults_file(manifest)
                if defaults_file is not None:
                    _, flat = load_config_file(defaults_file)
                    prefix_key: str = f"extensions.{manifest.name}"
                    namespaced: dict[str, Any] = {f"{prefix_key}.{k}": v for k, v in flat.items()}
                    layers.append((f"ext:{manifest.name}", namespaced))
        layers.extend(load_config_file(path) for path in file_paths)
        if home_path is not None:
            home_root: Path = brave_home(environ) if home_path is _HOME_DEFAULT else Path(home_path)
            home_file: Path = home_root / "config.yaml"
            if home_file.is_file():
                _, flat = load_config_file(home_file)
                layers.append(("home", flat))
        layers.append(("env", env_layer(prefix, environ)))
        if overrides:
            layers.append(("cli", dict(overrides)))
        merged_config: Config = resolve_config(layers)
        _log.debug(
            "config merged from %d layers -> %d keys",
            len(layers),
            len(merged_config.values),
        )
        return merged_config

    @staticmethod
    def extension_defaults_file(manifest: ExtensionManifest) -> Path | None:
        """Return the defaults file shipped next to a manifest, if any."""
        if manifest.source_path is None:
            return None
        for filename in EXTENSION_DEFAULTS_FILENAMES:
            candidate = manifest.source_path.parent / filename
            if candidate.is_file():
                return candidate
        return None
