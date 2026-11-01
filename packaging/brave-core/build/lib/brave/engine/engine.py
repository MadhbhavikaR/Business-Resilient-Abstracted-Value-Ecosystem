"""Runtime that executes discovered extensions against resolved config."""

from __future__ import annotations

import logging

from brave.core.bus.bus import Bus
from brave.core.bus.output import Output
from brave.core.config.models import Config
from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError
from brave.core.extensions.cli_contract import CliExtensionContract
from brave.core.extensions.contract import ExtensionContract
from brave.core.extensions.lifecycle import (
    STATE_ACTIVE,
    STATE_INITIALIZED,
    ExtensionLifecycle,
)
from brave.core.extensions.loader import load_extension
from brave.core.extensions.registry import ExtensionRegistry
from brave.engine.context import EngineContext
from brave.engine.logging_setup import configure_logging
from brave.engine.services import ServiceRegistry

RESULTS_CHANNEL = "results"

_log = logging.getLogger(__name__)


class Engine:
    """Executes extensions from a registry against the resolved config.

    ``start(registry)`` orders every extension by manifest dependencies,
    loads each one via the loader, registers it with the lifecycle,
    validates its required capabilities against the service registry before
    activation, initializes it with its own config section (keys under
    ``extensions.<name>.``), activates it and then registers the services
    returned by its ``provide_services`` hook.
    ``run()`` calls each active extension's ``run(context)`` once, publishes
    returned outputs on channel ``"results"``, returns them.
    ``stop()`` stops started extensions in reverse start order.

    Constructing the engine installs central logging from the resolved config
    (:func:`brave.engine.logging_setup.configure_logging`); milestones log at
    INFO and failures log an ERROR line before re-raising.
    """

    def __init__(
        self, config: Config | None = None, services: ServiceRegistry | None = None
    ) -> None:
        self._config = config or Config(values={}, sources={})
        configure_logging(self._config)
        self._bus = Bus()
        self._lifecycle = ExtensionLifecycle()
        self._services = services if services is not None else ServiceRegistry()
        self._extensions: dict[str, ExtensionContract] = {}

    @property
    def bus(self) -> Bus:
        """The engine's shared output bus."""
        return self._bus

    @property
    def config(self) -> Config:
        """The resolved platform config used for this engine."""
        return self._config

    @property
    def services(self) -> ServiceRegistry:
        """The registry of services exposed by started extensions."""
        return self._services

    @property
    def lifecycle(self) -> ExtensionLifecycle:
        """The lifecycle tracking started extensions."""
        return self._lifecycle

    def start(self, registry: ExtensionRegistry) -> None:
        """Load, initialize and activate every extension in dependency order.

        A manifest ``dependencies`` entry naming an unregistered extension
        raises ExtensionNotFoundError before anything is loaded; a cycle
        among them raises ValueError. Before activation each declared
        ``required_capabilities`` must already exist in the service registry.
        After activation every name-to-instance pair returned by the
        extension's ``provide_services`` hook is registered there (duplicate
        names raise ValueError).
        """
        started_in_attempt: list[ExtensionContract] = []
        services_added_in_attempt: list[str] = []
        try:
            self._bus.create_channel(RESULTS_CHANNEL)
            names = list(registry.names)
            dependencies = {name: registry.get(name).dependencies for name in names}
            for name in names:
                for dep in dependencies[name]:
                    if not registry.has(dep):
                        raise ExtensionNotFoundError(
                            f"extension '{name}' depends on unknown extension '{dep}'"
                        )
            order = _resolve_start_order(names, dependencies)
            for name in order:
                manifest = registry.get(name)
                for capability in manifest.required_capabilities:
                    if capability not in self._services:
                        raise ExtensionNotFoundError(
                            f"extension '{name}' requires missing capability '{capability}'"
                        )
                extension = load_extension(manifest)
                self._validate_cli_contract(extension)
                self._lifecycle.register(extension)
                section = self._config.section(f"extensions.{name}")
                self._lifecycle.initialize(extension, config=section)
                self._lifecycle.activate(extension)
                started_in_attempt.append(extension)
                context = EngineContext(
                    name=name,
                    config=self._config,
                    bus=self._bus,
                    services=self._services,
                )
                for service_name, instance in dict(
                    extension.provide_services(context) or {}
                ).items():
                    self._services.add(service_name, instance)
                    services_added_in_attempt.append(service_name)
                self._extensions[name] = extension
            _log.info("engine start complete (%d extension(s))", len(order))
        except Exception:  # noqa: BLE001 - engine runtime boundary
            self._rollback_start_failure(
                started_extensions=started_in_attempt,
                services_added=services_added_in_attempt,
            )
            _log.exception("engine start failed")
            raise

    def _rollback_start_failure(
        self,
        started_extensions: list[ExtensionContract],
        services_added: list[str],
    ) -> None:
        services_map = getattr(self._services, "_services", None)
        if isinstance(services_map, dict):
            for service_name in reversed(services_added):
                services_map.pop(service_name, None)

        for extension in reversed(started_extensions):
            try:
                state = self._lifecycle.state_of(extension.name)
            except ExtensionNotFoundError:
                self._extensions.pop(extension.name, None)
                continue
            if state in {STATE_ACTIVE, STATE_INITIALIZED}:
                try:
                    self._lifecycle.stop(extension)
                except Exception:  # noqa: BLE001 - rollback best-effort logging
                    _log.exception(
                        "engine startup rollback failed while stopping extension '%s'",
                        extension.name,
                    )
            self._extensions.pop(extension.name, None)

    def _validate_cli_contract(self, extension: ExtensionContract) -> None:
        if extension.name in {"tui", "brave_tui"}:
            return

        contract = extension.cli_contract()
        if not isinstance(contract, CliExtensionContract):
            raise TypeError(
                f"extension '{extension.name}' cli_contract must return CliExtensionContract"
            )
        if contract.extension_name != extension.name:
            raise ValueError(
                f"extension '{extension.name}' cli_contract name mismatch: "
                f"{contract.extension_name}"
            )
        if contract.strategy != "cli-first":
            raise ValueError(f"extension '{extension.name}' must declare strategy 'cli-first'")

    def run(self) -> list[Output]:
        """Run each active extension once and publish its outputs."""
        try:
            published: list[Output] = []
            for name in list(self._extensions):
                if self._lifecycle.state_of(name) != STATE_ACTIVE:
                    continue
                context = EngineContext(
                    name=name, config=self._config, bus=self._bus, services=self._services
                )
                for output in self._extensions[name].run(context) or []:
                    if not isinstance(output, Output):
                        raise TypeError(
                            f"extension '{name}' returned a non-Output value: {output!r}"
                        )
                    self._bus.publish(RESULTS_CHANNEL, output)
                    published.append(output)
            _log.info("engine run complete (%d output(s))", len(published))
            return published
        except Exception:  # noqa: BLE001 - engine runtime boundary
            _log.exception("engine run failed")
            raise

    def stop(self) -> None:
        """Stop all started extensions in reverse start order."""
        try:
            for name in reversed(list(self._extensions)):
                if self._lifecycle.state_of(name) == STATE_ACTIVE:
                    self._lifecycle.stop(self._extensions[name])
            _log.info("engine stopped")
        except Exception:  # noqa: BLE001 - engine runtime boundary
            _log.exception("engine stop failed")
            raise


def _resolve_start_order(
    names: list[str], dependencies_by_name: dict[str, tuple[str, ...]]
) -> list[str]:
    """Order extensions so every dependency starts before its dependents.

    Ties keep registry order; a cycle raises ValueError naming the remaining
    extensions. All referenced dependencies must already exist in ``names``.
    """
    ordered: list[str] = []
    started: set[str] = set()
    pending = list(names)
    while pending:
        for index, name in enumerate(pending):
            if all(dep in started for dep in dependencies_by_name[name]):
                ordered.append(name)
                started.add(name)
                del pending[index]
                break
        else:
            raise ValueError("circular dependency among extensions: " + ", ".join(sorted(pending)))
    return ordered
