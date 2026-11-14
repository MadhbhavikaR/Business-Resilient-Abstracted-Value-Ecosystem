"""Workspace screen model types."""

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkspaceScreenModel:
    session_status: str
    workspace: str
