"""Tests for the BRAVE composition root."""

from pathlib import Path

import pytest

from brave.bootstrap import BootstrapCompositionRoot
from brave.core.bus import Bus
from brave.core.config import Config
from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.extensions import ExtensionRegistry
import brave.core.extensions.resolution as extension_resolution


def test_create_bus_returns_fresh_bus():
    bus = BootstrapCompositionRoot.create_bus()
    assert isinstance(bus, Bus)
    assert not bus.has_channel("results")


def test_each_call_is_independent():
    first = BootstrapCompositionRoot.create_bus()
    second = BootstrapCompositionRoot.create_bus()
    first.create_channel("a")
    assert not second.has_channel("a")


def _write_manifest(directory: Path, name: str, extra: str = "") -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "extension.yaml").write_text(f"name: {name}\n{extra}")


def test_build_extension_registry_registers_discovered_manifests(tmp_path):
    _write_manifest(tmp_path / "lineage", "lineage")
    _write_manifest(tmp_path / "catalog", "catalog")
    registry = BootstrapCompositionRoot.build_extension_registry([tmp_path])
    assert isinstance(registry, ExtensionRegistry)
    assert registry.names == ("catalog", "lineage")


def test_build_extension_registry_resolves_local_dependency_sources(tmp_path):
    provider = tmp_path / "provider"
    _write_manifest(provider, "provider", 'version: "1.0"\n')

    consumer = tmp_path / "consumer"
    _write_manifest(
        consumer,
        "consumer",
        'version: "2.0"\n'
        "dependencies:\n"
        "  - name: provider\n"
        '    version: "1.0"\n'
        "    source: local:../provider\n",
    )

    registry = BootstrapCompositionRoot.build_extension_registry([consumer])
    assert registry.names == ("consumer", "provider")


def test_build_extension_registry_skips_source_when_dependency_is_already_resolved(
    tmp_path,
    monkeypatch,
):
    provider = tmp_path / "provider"
    _write_manifest(provider, "provider", 'version: "1.0"\n')

    consumer = tmp_path / "consumer"
    _write_manifest(
        consumer,
        "consumer",
        'version: "2.0"\n'
        "dependencies:\n"
        "  - name: provider\n"
        '    version: "1.0"\n'
        "    source: pypi:brave-extension-provider\n",
    )

    called: list[str] = []

    def fake_install(target: str) -> None:
        called.append(target)

    monkeypatch.setattr(extension_resolution, "_pip_install", fake_install)

    registry = BootstrapCompositionRoot.build_extension_registry([provider, consumer])

    assert registry.names == ("consumer", "provider")
    assert called == []


def test_build_extension_registry_rejects_dependency_version_mismatch(tmp_path):
    provider = tmp_path / "provider"
    _write_manifest(provider, "provider", 'version: "1.1"\n')

    consumer = tmp_path / "consumer"
    _write_manifest(
        consumer,
        "consumer",
        'version: "2.0"\n'
        "dependencies:\n"
        "  - name: provider\n"
        '    version: "1.0"\n'
        "    source: local:../provider\n",
    )

    with pytest.raises(InvalidManifestError, match="resolved at version '1.1'"):
        BootstrapCompositionRoot.build_extension_registry([consumer])


def test_build_config_applies_env_precedence_over_files(tmp_path):
    base = tmp_path / "base.yaml"
    base.write_text("db:\n  host: localhost\n  port: 5432\nlog:\n  level: info\n")
    config = BootstrapCompositionRoot.build_config(
        [base],
        environ={"BRAVE_DB__HOST": "remote"},
        home_path=None,
    )
    assert isinstance(config, Config)
    assert config.get("db.host") == "remote"
    assert config.source_of("db.host") == "env"
    assert config.get("db.port") == 5432
    assert config.source_of("db.port") == "base"
    assert config.get("log.level") == "info"


def test_build_config_without_inputs_is_empty():
    config = BootstrapCompositionRoot.build_config(file_paths=(), environ={}, home_path=None)
    assert config.keys == ()


def test_build_config_extension_defaults_are_lowest_precedence(tmp_path):
    plugin = tmp_path / "hello-world"
    plugin.mkdir()
    (plugin / "extension.yaml").write_text("name: hello-world\n")
    (plugin / "config.yaml").write_text('greeting: "Hello, {name}!"\nname: world\ntimes: 3\n')
    registry = BootstrapCompositionRoot.build_extension_registry([tmp_path])
    base = tmp_path / "base.yaml"
    base.write_text("extensions:\n  hello-world:\n    times: 5\nlog:\n  level: info\n")
    config = BootstrapCompositionRoot.build_config(
        [base],
        environ={"BRAVE_EXTENSIONS__HELLO-WORLD__TIMES": "9"},
        extensions=registry,
        home_path=None,
    )
    assert config.get("extensions.hello-world.greeting") == "Hello, {name}!"
    assert config.source_of("extensions.hello-world.greeting") == "ext:hello-world"
    assert config.get("extensions.hello-world.name") == "world"
    # env > central file > plugin default
    assert config.get("extensions.hello-world.times") == "9"
    assert config.source_of("extensions.hello-world.times") == "env"
    assert config.get("log.level") == "info"


def test_user_home_layer_sits_between_files_and_env(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    (home / "config.yaml").write_text("a: home\nshared: from-home\n")
    cli = tmp_path / "cli.yaml"
    cli.write_text("a: cli\nb: only-cli\n")

    config = BootstrapCompositionRoot.build_config(
        [cli],
        environ={"BRAVE_B": "b-env"},
        extensions=None,
        home_path=home,
    )
    assert config.get("shared") == "from-home"
    assert config.source_of("shared") == "home"
    # cli file beats nothing here; env still wins over both for b
    assert config.source_of("a") == "home"
    assert config.get("b") == "b-env" and config.source_of("b") == "env"


def test_cli_overrides_beat_env_and_files(tmp_path):
    base = tmp_path / "base.yaml"
    base.write_text("log:\n  level: info\n")
    config = BootstrapCompositionRoot.build_config(
        [base],
        environ={"BRAVE_LOG__LEVEL": "debug"},
        home_path=None,
        overrides={"log.level": "warning"},
    )
    assert config.get("log.level") == "warning"
    assert config.source_of("log.level") == "cli"


def test_user_home_layer_reads_brave_home_env(tmp_path):
    home = tmp_path / "bh"
    home.mkdir()
    (home / "config.yaml").write_text("a: env-home\n")

    config = BootstrapCompositionRoot.build_config([], environ={"BRAVE_HOME": str(home)})
    assert config.source_of("a") == "home"


def test_user_home_layer_skippable_with_none():
    # Explicit None skips resolution entirely (no filesystem access).
    config = BootstrapCompositionRoot.build_config(
        file_paths=(),
        environ={},
        extensions=None,
        home_path=None,
    )
    assert config.keys == ()


def test_build_config_registry_without_defaults_files_adds_nothing(tmp_path):
    plugin = tmp_path / "bare"
    plugin.mkdir()
    (plugin / "extension.yaml").write_text("name: bare\n")
    registry = BootstrapCompositionRoot.build_extension_registry([tmp_path])
    config = BootstrapCompositionRoot.build_config(environ={}, extensions=registry, home_path=None)
    assert config.keys == ()


def test_build_secret_store_master_key_precedence(tmp_path):
    path = tmp_path / "secrets.enc"
    store = BootstrapCompositionRoot.build_secret_store(
        path=path,
        master_key=b"arg",
        environ={"BRAVE_MASTER_KEY": "env"},
    )
    store.set("t", "v")

    # the explicit argument won at write time; env-only resolution must not open it
    with pytest.raises(InvalidSecretStoreError):
        BootstrapCompositionRoot.build_secret_store(path=path, environ={"BRAVE_MASTER_KEY": "env"})


def test_build_secret_store_env_key_never_written_to_file(tmp_path):
    path = tmp_path / "secrets.enc"

    BootstrapCompositionRoot.build_secret_store(path=path, environ={"BRAVE_MASTER_KEY": "s3cret"})

    assert not (tmp_path / "secrets.key").is_file()


def test_build_secret_store_default_creates_managed_key(tmp_path):
    path = tmp_path / "secrets.enc"

    store = BootstrapCompositionRoot.build_secret_store(path=path, environ={})

    key_file = tmp_path / "secrets.key"
    assert len(store.names) == 0 and len(key_file.read_bytes()) == 32


def test_build_secret_store_can_disable_managed_key_mode(tmp_path):
    with pytest.raises(ValueError, match="managed keys are disabled"):
        BootstrapCompositionRoot.build_secret_store(
            path=tmp_path / "secrets.enc",
            environ={},
            allow_managed_key=False,
        )
