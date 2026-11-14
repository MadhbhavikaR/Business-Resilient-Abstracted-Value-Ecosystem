"""Single validation finding with the location and fix shown to developers."""

from __future__ import annotations

from dataclasses import dataclass

ERROR: str = "error"
WARNING: str = "warning"


@dataclass(frozen=True)
class Diagnostic:
    """One problem found in an extension project.

    Attributes:
        severity: ``"error"`` blocks the next step. ``"warning"`` does not.
        file: Project-relative file where the problem exists.
        field: Manifest field or path inside the file. Use ``"-"`` when none applies.
        message: What is wrong.
        fix: What the developer must change.

    """

    severity: str
    file: str
    field: str
    message: str
    fix: str

    def format(self) -> str:
        """Return the diagnostic as a two-line text block for the terminal."""
        return f"{self.severity}: {self.file}: {self.field}: {self.message}\n  fix: {self.fix}"
