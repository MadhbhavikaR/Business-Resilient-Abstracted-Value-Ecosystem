"""BRAVE extension entry point for Serverless workflows."""

from __future__ import annotations

from pathlib import Path

from brave_core_sdk import CliCommand, CliExtensionContract, CliInvocation, ExtensionContract
from brave_core_sdk.interaction.interaction_service import InteractionService
from brave_core_sdk.workflow import ServerlessWorkflowCatalog

from workflows.composition.workflows_workflow_runner_factory import WorkflowRunnerFactory
from workflows.git.workflows_git_transaction_factory import GitTransactionFactory
from workflows.kernel.workflows_clock import Clock
from workflows.kernel.workflows_id_source import IdSource
from workflows.kernel.workflows_system_clock import SystemClock
from workflows.kernel.workflows_uuid_id_source import UuidIdSource
from workflows.services.workflows_peer_interaction_renderer_resolver import PeerInteractionRendererResolver
from workflows.services.workflows_registry_command_port import RegistryCommandPort
from workflows.services.workflows_service_capability_port import ServiceCapabilityPort
from workflows.services.workflows_service_lookup import ServiceLookup
from workflows.services.workflows_workflow_cli_commands import WorkflowCliCommands
from workflows.services.workflows_workflow_service import WorkflowService
from workflows.settings.workflows_workflow_settings import WorkflowSettings
from workflows.workflow.workflows_json_schema_validator import JsonSchemaValidator
from workflows.workflow.workflows_workflow_error import WorkflowError

_EXTENSION_ROOT = Path(__file__).resolve().parents[2]
_SERVICE_NAME = "workflow.service"
_INTERACTION_SERVICE_NAME = "interaction.request"
_COMMANDS_SERVICE_NAME = "cli.commands"


class WorkflowsExtension(ExtensionContract):
    """Loads Serverless workflows, runs them, and exports ``workflow.service``."""

    def __init__(
        self,
        clock: Clock | None = None,
        id_source: IdSource | None = None,
    ) -> None:
        super().__init__(
            name="workflows",
            version="1.0.0",
            capabilities=("workflow.service", "interaction.request"),
        )
        self._clock: Clock = clock or SystemClock()
        self._id_source: IdSource = id_source or UuidIdSource()
        self._context: object | None = None
        self._service: WorkflowService | None = None
        self._commands: WorkflowCliCommands | None = None

    def on_initialize(self, config: object | None = None) -> None:
        settings = WorkflowSettings.from_config(dict(config or {}), _EXTENSION_ROOT)
        catalog = ServerlessWorkflowCatalog.load_from_directory(settings.workflows_dir)
        port = ServiceCapabilityPort(self._peer_services)
        self._service = WorkflowService(
            catalog=catalog,
            runner_factory=WorkflowRunnerFactory(
                settings,
                port,
                RegistryCommandPort(self._peer_commands),
            ),
            settings=settings,
            clock=self._clock,
            id_source=self._id_source,
            validator=JsonSchemaValidator(),
            git_factory=GitTransactionFactory(settings.runs_dir),
        )
        self._commands = WorkflowCliCommands(self._service)

    def provide_services(self, context: object) -> dict[str, object]:
        self._context = context
        return {
            _SERVICE_NAME: self._require_service(),
            _INTERACTION_SERVICE_NAME: self._interaction_service(),
        }

    def cli_commands(self) -> tuple[CliCommand, ...]:
        if self._commands is None:
            raise WorkflowError("workflows is not initialized")
        return self._commands.commands()

    def cli_contract(self) -> CliExtensionContract:
        return CliExtensionContract(
            extension_name=self.name,
            strategy="cli-first",
            invocations=(
                CliInvocation(
                    command="brave exec --extension extensions/workflows workflow:list",
                    summary="List the Serverless workflows that this extension loads.",
                ),
            ),
        )

    def run(self, context: object) -> list:
        """Workflow runs are started by commands or by other extensions, not by the loop."""
        return []

    def _require_service(self) -> WorkflowService:
        if self._service is None:
            raise WorkflowError("workflows is not initialized")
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
