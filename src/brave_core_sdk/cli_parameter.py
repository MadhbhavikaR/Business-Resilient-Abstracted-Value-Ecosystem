"""One named input for a CLI command."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CliParameter:
    """Describe one ``key=value`` input that a command accepts.

    Attributes:
        name: Parameter name, for example ``contract_id``. The argparse CLI
            shows it as ``--contract-id`` unless ``positional`` is set.
        description: One line shown in ``--help``.
        required: When True, the command fails if the value is missing.
        default: Value used when the value is missing and not required.
        positional: When True, the CLI takes the value by position, not as a flag.
        choices: Allowed values. ``None`` accepts any value.

    """

    name: str
    description: str
    required: bool = False
    default: str | None = None
    positional: bool = False
    choices: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        """Validate the parameter name."""
        if not self.name.strip() or not self.name.replace("_", "").isalnum():
            raise ValueError(f"CliParameter name must be letters, digits, or '_': {self.name!r}")
        if not self.description.strip():
            raise ValueError(f"CliParameter {self.name!r} needs a description")
        if self.choices is not None and not self.choices:
            raise ValueError(f"CliParameter {self.name!r} has an empty choices tuple")
        if self.default is not None and self.choices and self.default not in self.choices:
            raise ValueError(f"CliParameter {self.name!r} default is not in its choices")
