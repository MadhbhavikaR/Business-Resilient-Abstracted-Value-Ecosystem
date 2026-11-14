"""Namespace factory for TUI SDK facade construction."""

from __future__ import annotations

from brave_tui_sdk.sdk_artifacts import TuiSdkArtifacts
from brave_tui_sdk.sdk_breadcrumbs import TuiSdkBreadcrumbs
from brave_tui_sdk.sdk_capabilities import TuiSdkCapabilities
from brave_tui_sdk.sdk_commands import TuiSdkCommands
from brave_tui_sdk.sdk_events import TuiSdkEvents
from brave_tui_sdk.sdk_notifications import TuiSdkNotifications
from brave_tui_sdk.sdk_runtime import TuiSdkRuntime
from brave_tui_sdk.sdk_shared import TuiSdkShared
from brave_tui_sdk.sdk_state import TuiSdkState
from brave_tui_sdk.sdk_status import TuiSdkStatus
from brave_tui_sdk.sdk_surfaces import TuiSdkSurfaces
from brave_tui_sdk.sdk_workflow import TuiSdkWorkflow


def build_tui_sdk_namespaces(runtime: object, owner: str | None = None) -> dict[str, object]:
    """Build the stable namespace adapters exposed by the TUI SDK facade.

    Args:
        runtime: Active TUI runtime instance.
        owner: Extension name bound to this facade. Used as the workspace label.

    """
    return {
        "commands": TuiSdkCommands(runtime.commands),
        "capabilities": TuiSdkCapabilities(runtime),
        "events": TuiSdkEvents(runtime),
        "surfaces": TuiSdkSurfaces(runtime),
        "status": TuiSdkStatus(runtime),
        "notifications": TuiSdkNotifications(runtime),
        "artifacts": TuiSdkArtifacts(runtime),
        "state": TuiSdkState(runtime),
        "breadcrumbs": TuiSdkBreadcrumbs(),
        "workflow": TuiSdkWorkflow(runtime),
        "runtime": TuiSdkRuntime(runtime, owner=owner),
        "shared": TuiSdkShared(runtime, owner=owner),
    }
