"""Error raised when workflow inputs cannot be resolved."""

from __future__ import annotations


class WorkflowInputError(ValueError):
    """Report every input problem found while resolving a workflow's inputs.

    Attributes:
        problems: One message per problem. Each message names the input and says how to fix it.
        missing: Names of required inputs that have no value. Empty when the problem is a bad value.

    """

    def __init__(self, problems: list[str], missing: tuple[str, ...] = ()) -> None:
        """Store the problem messages and the missing field names."""
        self.problems: tuple[str, ...] = tuple(problems)
        self.missing: tuple[str, ...] = tuple(missing)
        super().__init__("\n".join(self.problems))
