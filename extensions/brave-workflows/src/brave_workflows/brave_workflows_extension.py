"""BRAVE extension entry point for Serverless workflows."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from brave_core_sdk import CliCommand, CliExtensionContract, CliInvocation, ExtensionContract
from brave_core_sdk.interaction.interaction_service import InteractionService
from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition
from brave_core_sdk.workflow import ServerlessWorkflowCatalog

from brave_workflows.composition.brave_workflows_workflow_runner_factory import WorkflowRunnerFactory
from brave_workflows.git.brave_workflows_git_transaction_factory import GitTransactionFactory
from brave_workflows.kernel.brave_workflows_clock import Clock
from brave_workflows.kernel.brave_workflows_id_source import IdSource
from brave_workflows.kernel.brave_workflows_system_clock import SystemClock
from brave_workflows.kernel.brave_workflows_uuid_id_source import UuidIdSource
from brave_workflows.services.brave_workflows_peer_interaction_renderer_resolver import (
    PeerInteractionRendererResolver,
)
from brave_workflows.services.brave_workflows_registry_command_port import RegistryCommandPort
from brave_workflows.services.brave_workflows_service_capability_port import ServiceCapabilityPort
from brave_workflows.services.brave_workflows_service_lookup import ServiceLookup
from brave_workflows.services.brave_workflows_slash_command_registrar import WorkflowsSlashCommandRegistrar
from brave_workflows.services.brave_workflows_workflow_cli_commands import WorkflowCliCommands
from brave_workflows.services.brave_workflows_workflow_service import WorkflowService
from brave_workflows.settings.brave_workflows_workflow_settings import WorkflowSettings
from brave_workflows.workflow.brave_workflows_declared_workflow_loader import WorkflowsDeclaredWorkflowLoader
from brave_workflows.workflow.brave_workflows_json_schema_validator import JsonSchemaValidator
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError

_SERVICE_NAME = "workflow.service"
_INTERACTION_SERVICE_NAME = "interaction.request"
_COMMANDS_SERVICE_NAME = "cli.commands"
_logger = logging.getLogger(__name__)


class WorkflowsExtension(ExtensionContract):
    """Loads Serverless workflows, runs them, and exports ``workflow.service``."""

    def __init__(
        self,
        clock: Clock | None = None,
        id_source: IdSource | None = None,
    ) -> None:
        super().__init__(
            name="brave-workflows",
            version="1.0.0",
            capabilities=("workflow.service", "interaction.request"),
        )
        self._clock: Clock = clock or SystemClock()
        self._id_source: IdSource = id_source or UuidIdSource()
        self._context: object | None = None
        self._settings: WorkflowSettings | None = None
        self._config: dict[str, object] = {}
        self._declared_ids: tuple[str, ...] = ()
        self._service: WorkflowService | None = None
        self._commands: WorkflowCliCommands | None = None

    def on_initialize(self, config: object | None = None) -> None:
        self._config = dict(config or {})

    def provide_services(self, context: object) -> dict[str, object]:
        self._context = context
        root = getattr(context, "root", None)
        if root is None:
            raise WorkflowError(
                "workflows root is not set. "
                "fix: run the extension through the engine so the context provides its root"
            )
        self._settings = WorkflowSettings.from_config(self._config, root)
        self._build_service(getattr(context, "registry", None))
        registrar = WorkflowsSlashCommandRegistrar.from_services(
            getattr(context, "services", None),
            self._require_service(),
        )
        if registrar is None:
            _logger.info("tui.sdk is not available: declared workflows are CLI-only (workflow:run)")
        else:
            registrar.register(self._declared_ids)
        return {
            _SERVICE_NAME: self._require_service(),
            _INTERACTION_SERVICE_NAME: self._interaction_service(),
        }

    def _build_service(self, registry: object | None) -> None:
        if self._settings is None:
            raise WorkflowError("brave-workflows is not initialized")
        own = ServerlessWorkflowCatalog.load_from_directory(self._settings.workflows_dir)
        if registry is None:
            _logger.warning("engine context has no extension registry: declared workflows are not loaded")
            declared: dict[str, ServerlessWorkflowDefinition] = {}
        else:
            declared = WorkflowsDeclaredWorkflowLoader().load(registry)
        definitions = {workflow_id: own.get(workflow_id) for workflow_id in own.ids()}
        for qualified_id, definition in declared.items():
            if qualified_id in definitions:
                raise WorkflowError(f"workflow id '{qualified_id}' is declared twice")
            definitions[qualified_id] = definition
        self._declared_ids = tuple(declared)
        catalog = ServerlessWorkflowCatalog(definitions=definitions)
        port = ServiceCapabilityPort(self._peer_services)
        self._service = WorkflowService(
            catalog=catalog,
            runner_factory=WorkflowRunnerFactory(
                self._settings,
                port,
                RegistryCommandPort(self._peer_commands),
            ),
            settings=self._settings,
            clock=self._clock,
            id_source=self._id_source,
            validator=JsonSchemaValidator(),
            git_factory=GitTransactionFactory(self._settings.runs_dir),
        )
        self._commands = WorkflowCliCommands(self._service)

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        if self._commands is None:
            raise WorkflowError("brave-workflows is not initialized")
        return self._commands.commands()

    def cli_contract(self) -> CliExtensionContract:
        return CliExtensionContract(
            extension_name=self.name,
            strategy="cli-first",
            invocations=(
                CliInvocation(
                    command="brave exec --extension extensions/brave-workflows workflow:list",
                    summary="List the Serverless workflows that this extension loads.",
                ),
            ),
        )

    def run(self, context: object) -> list:
        """Workflow runs are started by commands or by other extensions, not by the loop."""
        return []

    def _require_service(self) -> WorkflowService:
        if self._service is None:
            raise WorkflowError("brave-workflows is not initialized")
        return self._service

    def _interaction_service(self) -> InteractionService:
        return InteractionService(PeerInteractionRendererResolver(self._peer_services))

    def _peer_services(self) -> ServiceLookup:
        if self._context is None or self._context.services is None:
            raise WorkflowError("engine context is not available: peer services are unreachable")
        return self._context.services

    def _peer_commands(self) -> tuple[CliCommand, ...]:
        source = self._peer_services().get(_COMMANDS_SERVICE_NAME)
        if source is None or not callable(source):
            return ()
        return tuple(source())
