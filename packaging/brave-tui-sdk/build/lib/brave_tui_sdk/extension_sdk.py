"""Stable extension SDK facade exposed by BRAVE TUI runtime."""

from __future__ import annotations

from brave_tui_sdk.sdk_artifacts import TuiSdkArtifacts
from brave_tui_sdk.sdk_breadcrumbs import TuiSdkBreadcrumbs
from brave_tui_sdk.sdk_capabilities import TuiSdkCapabilities
from brave_tui_sdk.sdk_commands import TuiSdkCommands
from brave_tui_sdk.sdk_events import TuiSdkEvents
from brave_tui_sdk.sdk_notifications import TuiSdkNotifications
from brave_tui_sdk.sdk_runtime import TuiSdkRuntime
from brave_tui_sdk.sdk_state import TuiSdkState
from brave_tui_sdk.sdk_status import TuiSdkStatus
from brave_tui_sdk.sdk_surfaces import TuiSdkSurfaces
from brave_tui_sdk.sdk_workflow import TuiSdkWorkflow


class TuiExtensionSdk:
    """Single entry point for all supported TUI extension APIs.

    Extensions receive one ``TuiExtensionSdk`` instance and then use the
    namespace properties (``commands``, ``events``, ``runtime`` and so on)
    instead of calling runtime internals directly.
    """

    def __init__(self, runtime) -> None:
        """Bind runtime adapters to stable SDK namespaces.

        Args:
            runtime: Active TUI runtime instance provided by BRAVE.
        """
        self.commands = TuiSdkCommands(runtime.commands)
        self.capabilities = TuiSdkCapabilities(runtime)
        self.events = TuiSdkEvents(runtime)
        self.surfaces = TuiSdkSurfaces(runtime)
        self.status = TuiSdkStatus(runtime)
        self.notifications = TuiSdkNotifications(runtime)
        self.artifacts = TuiSdkArtifacts(runtime)
        self.state = TuiSdkState(runtime)
        self.breadcrumbs = TuiSdkBreadcrumbs()
        self.workflow = TuiSdkWorkflow(runtime)
        self.runtime = TuiSdkRuntime(runtime)
