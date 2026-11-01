"""BRAVE TUI dashboard model types."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TuiDashboardModel:
    session_status: str
    workspace: str
