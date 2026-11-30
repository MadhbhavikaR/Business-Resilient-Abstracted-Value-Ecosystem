"""Tests for the Engine runtime."""

from pathlib import Path

import logging

import pytest

from brave.core.config import Config
from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.registry import ExtensionRegistry
from brave.engine import RESULTS_CHANNEL, Engine
from brave.engine.logging_setup import _HANDLER_MARKER
from brave_core_sdk import CliCommand, CliResult
from brave_core_sdk.blocking_gate import BLOCKING_GATE_SERVICE
from brave_core_sdk.cli_catalog_service import CLI_CATALOG_SERVICE
from doubles.exec_cli.commands_extension import CommandsExtension


def _write_plugin(directory: Path, name: str, body: str, dependencies=()) -> ExtensionManifest:
    module = f"{name.replace('-', '_')}_mod"
    directory.mkdir(parents=True, exist_ok=True)
    source_dir = directory / "src"
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / f"{module}.py").write_text(
        "from brave.core.bus import Output\n"
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        f"class {name.title().replace('-', '')}Extension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="' + name + '")\n'
        "        self.received = None\n"
        "    def on_initialize(self, config=None) -> None:\n"
        "        self.received = dict(config or {})\n"
        "    def run(self, context):\n"
        f"{body}"
    )
    entry = f"{module}:{name.title().replace('-', '')}Extension"
    yaml_lines = [f"name: {name}", f"entry_point: {entry}"]
    if dependencies:
        yaml_lines.append("dependencies:")
        for dep in dependencies:
            yaml_lines.append(f"  - {dep}")
    (directory / "extension.yaml").write_text("\n".join(yaml_lines) + "\n")
    return ExtensionManifest.from_file(directory / "extension.yaml")


def _engine_with(tmp_path, name, body, config_values=None) -> Engine:
    manifest = _write_plugin(tmp_path / name, name, body)
    registry = ExtensionRegistry()
    registry.register(manifest)
    engine = Engine(Config(values=config_values or {}, sources={}))
    engine.start(registry)
    return engine


def test_start_initializes_with_namespaced_section(tmp_path):
    body = "        return []\n"
    engine = _engine_with(tmp_path, "alpha", body, {"extensions.alpha.v": 7})
    assert engine.lifecycle.state_of("alpha") == "active"


def test_run_publishes_outputs_on_results_channel(tmp_path):
    body = (
        '        return [Output(type_name="bravo.item", payload={"v": 1},\n'
        "                        producer=self.name)]\n"
    )
    engine = _engine_with(tmp_path, "bravo", body)
    sub = engine.bus.subscribe(RESULTS_CHANNEL)
    outputs = engine.run()
    assert [o.type_name for o in outputs] == ["bravo.item"]
    received = sub.receive()
    assert received is not None and received.payload == {"v": 1}


def test_run_returns_empty_when_nothing_active(tmp_path):
    engine = _engine_with(tmp_path, "charlie", "        return []\n")
    engine.stop()
    assert engine.run() == []
    assert engine.lifecycle.state_of("charlie") == "stopped"


def test_run_rejects_non_output_values(tmp_path):
    body = "        return [42]\n"
    engine = _engine_with(tmp_path, "delta", body)
    with pytest.raises(TypeError, match="non-Output"):
        engine.run()


def test_stop_twice_is_safe(tmp_path):
    engine = _engine_with(tmp_path, "echo", "        return []\n")
    engine.stop()
    engine.stop()
    assert engine.lifecycle.state_of("echo") == "stopped"


def _write_custom_plugin(directory: Path, name: str, module_body: str, yaml_text: str) -> ExtensionManifest:
    directory.mkdir(parents=True, exist_ok=True)
    source_dir = directory / "src"
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / f"{name}_mod.py").write_text(module_body)
    manifest_path = directory / "extension.yaml"
    manifest_path.write_text(yaml_text)
    return ExtensionManifest.from_file(manifest_path)


def _provider_module(name: str) -> str:
    cls = name.title() + "Extension"
    return (
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        f"\nclass {cls}(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        f'        super().__init__(name="{name}")\n'
        '        self.service = {"owner": "' + name + '"}\n'
        "    def run(self, context):\n"
        "        return []\n"
        "    def provide_services(self, context) -> dict[str, object]:\n"
        '        return {"dup.svc": self.service}\n'
    )


def test_start_orders_extensions_by_dependencies(tmp_path):
    body = '        return [Output(type_name="t.i", payload={}, producer=self.name)]\n'
    registry = ExtensionRegistry()
    registry.register(_write_plugin(tmp_path / "zeta", "zeta", body, dependencies=("alpha2==0.1.0",)))
    registry.register(_write_plugin(tmp_path / "alpha2", "alpha2", body))
    engine = Engine(Config(values={}, sources={}))
    engine.start(registry)
    assert [output.producer for output in engine.run()] == ["alpha2", "zeta"]


def test_start_missing_dependency_raises_before_load(tmp_path):
    registry = ExtensionRegistry()
    registry.register(
        _write_plugin(
            tmp_path / "lonely",
            "lonely",
            "        return []\n",
            dependencies=("ghost==0.1.0",),
        )
    )
    engine = Engine(Config(values={}, sources={}))
    with pytest.raises(ExtensionNotFoundError, match="unknown extension 'ghost'"):
        engine.start(registry)


def test_start_cycle_raises_value_error(tmp_path):
    body = "        return []\n"
    registry = ExtensionRegistry()
    registry.register(_write_plugin(tmp_path / "cyc_a", "cyc_a", body, dependencies=("cyc_b==0.1.0",)))
    registry.register(_write_plugin(tmp_path / "cyc_b", "cyc_b", body, dependencies=("cyc_a==0.1.0",)))
    engine = Engine(Config(values={}, sources={}))
    with pytest.raises(ValueError, match="circular dependency"):
        engine.start(registry)


def test_start_rejects_non_tui_extension_with_non_cli_contract_type(tmp_path):
    bad_module = (
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "\nclass BadContractTypeExtension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="bad-contract-type")\n'
        "    def cli_contract(self):\n"
        '        return {"strategy": "cli-first"}\n'
        "    def run(self, context):\n"
        "        return []\n"
    )
    registry = ExtensionRegistry()
    registry.register(
        _write_custom_plugin(
            tmp_path / "bad_contract_type",
            "bad_contract_type",
            bad_module,
            "name: bad-contract-type\nentry_point: bad_contract_type_mod:BadContractTypeExtension\n",
        )
    )
    engine = Engine(Config(values={}, sources={}))
    with pytest.raises(TypeError, match="cli_contract must return CliExtensionContract"):
        engine.start(registry)


def test_start_rejects_non_tui_extension_with_mismatched_cli_contract_name(tmp_path):
    bad_module = (
        "from brave.core.extensions import CliExtensionContract, CliInvocation, ExtensionContract\n"
        "\n"
        "\nclass BadContractNameExtension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="bad-contract-name")\n'
        "    def cli_contract(self):\n"
        "        return CliExtensionContract(\n"
        '            extension_name="not-bad-contract-name",\n'
        '            strategy="cli-first",\n'
        "            invocations=(\n"
        "                CliInvocation(\n"
        '                    command="./bin/brave-cli.sh extensions/bad-contract-name",\n'
        '                    summary="invalid",\n'
        "                ),\n"
        "            ),\n"
        "        )\n"
        "    def run(self, context):\n"
        "        return []\n"
    )
    registry = ExtensionRegistry()
    registry.register(
        _write_custom_plugin(
            tmp_path / "bad_contract_name",
            "bad_contract_name",
            bad_module,
            "name: bad-contract-name\nentry_point: bad_contract_name_mod:BadContractNameExtension\n",
        )
    )
    engine = Engine(Config(values={}, sources={}))
    with pytest.raises(ValueError, match="cli_contract name mismatch"):
        engine.start(registry)


def test_start_rejects_non_tui_extension_with_non_cli_first_strategy(tmp_path):
    bad_module = (
        "from brave.core.extensions import CliExtensionContract, CliInvocation, ExtensionContract\n"
        "\n"
        "\nclass BadContractStrategyExtension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="bad-contract-strategy")\n'
        "    def cli_contract(self):\n"
        "        return CliExtensionContract(\n"
        '            extension_name="bad-contract-strategy",\n'
        '            strategy="interactive",\n'
        "            invocations=(\n"
        "                CliInvocation(\n"
        '                    command="./bin/brave-cli.sh extensions/bad-contract-strategy",\n'
        '                    summary="invalid",\n'
        "                ),\n"
        "            ),\n"
        "        )\n"
        "    def run(self, context):\n"
        "        return []\n"
    )
    registry = ExtensionRegistry()
    registry.register(
        _write_custom_plugin(
            tmp_path / "bad_contract_strategy",
            "bad_contract_strategy",
            bad_module,
            "name: bad-contract-strategy\n"
            "entry_point: bad_contract_strategy_mod:BadContractStrategyExtension\n",
        )
    )
    engine = Engine(Config(values={}, sources={}))
    with pytest.raises(ValueError, match="must declare strategy 'cli-first'"):
        engine.start(registry)


def test_services_provided_by_dependency_are_available_to_consumers(tmp_path):
    prov_module = (
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "\nclass ProvExtension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="prov")\n'
        '        self.client = {"kind": "http"}\n'
        "    def run(self, context):\n"
        "        return []\n"
        "    def provide_services(self, context) -> dict[str, object]:\n"
        '        return {"http.client": self.client}\n'
    )
    cons_module = (
        "from brave.core.bus import Output\n"
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "\nclass ConsExtension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="cons")\n'
        "    def run(self, context):\n"
        '        client = context.services.get("http.client")\n'
        "        ok = {'v': bool(client)}\n"
        '        return [Output(type_name="o.x", payload=ok, producer=self.name)]\n'
    )
    registry = ExtensionRegistry()
    registry.register(
        _write_custom_plugin(
            tmp_path / "cons",
            "cons",
            cons_module,
            (
                "name: cons\n"
                "entry_point: cons_mod:ConsExtension\n"
                "dependencies:\n  - prov==0.1.0\n"
                "required_capabilities:\n  - http.client\n"
            ),
        )
    )
    registry.register(
        _write_custom_plugin(
            tmp_path / "prov",
            "prov",
            prov_module,
            ("name: prov\nentry_point: prov_mod:ProvExtension\n"),
        )
    )
    engine = Engine(Config(values={}, sources={}))
    engine.start(registry)
    assert "http.client" in engine.services
    outputs = engine.run()
    assert [output.payload for output in outputs] == [{"v": True}]


def test_missing_required_capability_rejected_at_start(tmp_path):
    capless_module = (
        "from brave.core.extensions import ExtensionContract\n"
        "\n"
        "\nclass CaplessExtension(ExtensionContract):\n"
        "    def __init__(self) -> None:\n"
        '        super().__init__(name="capless")\n'
        "    def run(self, context):\n"
        "        return []\n"
    )
    registry = ExtensionRegistry()
    registry.register(
        _write_custom_plugin(
            tmp_path / "capless",
            "capless",
            capless_module,
            (
                "name: capless\nentry_point: capless_mod:CaplessExtension\n"
                "required_capabilities:\n  - nope.svc\n"
            ),
        )
    )
    engine = Engine(Config(values={}, sources={}))
    with pytest.raises(ExtensionNotFoundError, match="requires missing capability 'nope.svc'"):
        engine.start(registry)


def test_duplicate_service_name_raises_value_error(tmp_path):
    registry = ExtensionRegistry()
    registry.register(
        _write_custom_plugin(
            tmp_path / "p1",
            "p1",
            _provider_module("p1"),
            "name: p1\nentry_point: p1_mod:P1Extension\n",
        )
    )
    registry.register(
        _write_custom_plugin(
            tmp_path / "p2",
            "p2",
            _provider_module("p2"),
            "name: p2\nentry_point: p2_mod:P2Extension\ndependencies:\n  - p1==0.1.0\n",
        )
    )
    engine = Engine(Config(values={}, sources={}))
    with pytest.raises(ValueError, match="duplicate service name 'dup.svc'"):
        engine.start(registry)
    assert engine.services.names == (BLOCKING_GATE_SERVICE, CLI_CATALOG_SERVICE)
    assert engine._extensions == {}
    assert engine.lifecycle.state_of("p1") == "stopped"
    assert engine.lifecycle.state_of("p2") == "stopped"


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


def test_milestones_and_lifecycle_transitions_logged(tmp_path, caplog):
    body = (
        '        return [Output(type_name="mile.item", payload={"v": 1},\n'
        "                        producer=self.name)]\n"
    )
    manifest = _write_plugin(tmp_path / "milestone", "milestone", body)
    registry = ExtensionRegistry()
    registry.register(manifest)
    engine = Engine(Config(values={}, sources={}))
    logging.getLogger().setLevel(logging.DEBUG)  # also capture lifecycle DEBUG transitions
    engine.start(registry)
    outputs = engine.run()
    assert len(outputs) == 1
    engine.stop()
    logged = [(r.name, r.levelno, r.getMessage()) for r in caplog.records]
    assert ("brave.engine.engine", logging.INFO, "engine start complete (1 extension(s))") in logged
    lifecycle_debugs = [
        message
        for name, levelno, message in logged
        if name == "brave.core.extensions.lifecycle" and levelno == logging.DEBUG
    ]
    assert "registered extension 'milestone'" in lifecycle_debugs
    assert "extension 'milestone': loaded -> initialized" in lifecycle_debugs
    assert "extension 'milestone': initialized -> active" in lifecycle_debugs
    assert ("brave.engine.engine", logging.INFO, "engine run complete (1 output(s))") in logged
    assert ("brave.engine.engine", logging.INFO, "engine stopped") in logged


def test_start_failure_logs_error_before_reraising(tmp_path, caplog):
    manifest = _write_plugin(
        tmp_path / "depfail",
        "depfail",
        "        return []\n",
        dependencies=("ghost-dep==0.1.0",),
    )
    registry = ExtensionRegistry()
    registry.register(manifest)
    engine = Engine(Config(values={}, sources={}))
    with pytest.raises(ExtensionNotFoundError):
        engine.start(registry)
    assert any(r.levelno == logging.ERROR and "engine start failed" in r.getMessage() for r in caplog.records)


def test_engine_context_logger_is_scoped_per_extension(tmp_path):
    body = (
        "        return [Output(type_name='scope.item',\n"
        '                        payload={"logger": context.logger.name},\n'
        "                        producer=self.name)]\n"
    )
    engine = _engine_with(tmp_path, "scoped", body)
    outputs = engine.run()
    assert outputs[0].payload == {"logger": "brave.extensions.scoped"}


def test_run_failure_logs_error_before_reraising(tmp_path, caplog):
    engine = _engine_with(tmp_path, "runfail", "        raise RuntimeError('run boom')\n")
    with pytest.raises(RuntimeError, match="run boom"):
        engine.run()
    assert any(r.levelno == logging.ERROR and "engine run failed" in r.getMessage() for r in caplog.records)


def test_cli_catalog_service_lists_commands_of_started_extensions():
    command = CliCommand(name="demo:ping", summary="ping", handler=lambda _: CliResult(text="pong"))
    engine = Engine(Config(values={}, sources={}))
    engine._extensions["demo"] = CommandsExtension((command,))

    entries = engine.services.get(CLI_CATALOG_SERVICE).entries()

    assert [(entry.extension_name, entry.command.name) for entry in entries] == [("demo", "demo:ping")]
