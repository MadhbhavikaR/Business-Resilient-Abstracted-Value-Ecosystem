"""Collected diagnostics for one validation run."""

from __future__ import annotations

from dataclasses import dataclass, field

from brave_core_sdk.extension_cli.diagnostic import ERROR, WARNING, Diagnostic


@dataclass
class ValidationResult:
    """Mutable list of diagnostics with error and warning views."""

    diagnostics: list[Diagnostic] = field(default_factory=list)

    def add(self, diagnostic: Diagnostic) -> None:
        """Record one diagnostic."""
        self.diagnostics.append(diagnostic)

    @property
    def errors(self) -> list[Diagnostic]:
        """Return the diagnostics that block the next step."""
        return [item for item in self.diagnostics if item.severity == ERROR]

    @property
    def warnings(self) -> list[Diagnostic]:
        """Return the diagnostics that do not block the next step."""
        return [item for item in self.diagnostics if item.severity == WARNING]

    @property
    def is_valid(self) -> bool:
        """Return ``True`` when no error was recorded."""
        return not self.errors
