"""Error raised when an execution budget is exhausted."""

from __future__ import annotations


class BudgetExceededError(RuntimeError):
    """Signals that a run spent more of a budget dimension than allowed.

    Args:
        dimension: The budget dimension that ran out, for example ``transitions``.
        limit: The configured limit for that dimension.
    """

    def __init__(self, dimension: str, limit: int) -> None:
        super().__init__(f"execution budget exceeded: {dimension} limit is {limit}")
        self.dimension = dimension
        self.limit = limit
