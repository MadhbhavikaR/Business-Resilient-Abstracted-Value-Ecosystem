"""Bounded execution budget for one workflow run."""

from __future__ import annotations

from dataclasses import dataclass, field
import threading

from brave_workflows.kernel.brave_workflows_budget_exceeded_error import BudgetExceededError


@dataclass
class ExecutionBudget:
    """Counts state transitions and AI attempts against fixed limits.

    Attributes:
        max_transitions: Maximum number of step transitions in the run.
        max_ai_attempts: Maximum number of harness invocations in the run.
        transitions_spent: Transitions used so far.
        ai_attempts_spent: Harness invocations used so far.
    """

    max_transitions: int = 100
    max_ai_attempts: int = 10
    transitions_spent: int = 0
    ai_attempts_spent: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def spend_transition(self) -> None:
        """Record one transition.

        Raises:
            BudgetExceededError: If the transition limit is reached.
        """
        with self._lock:
            if self.transitions_spent >= self.max_transitions:
                raise BudgetExceededError("transitions", self.max_transitions)
            self.transitions_spent += 1

    def spend_ai_attempt(self) -> None:
        """Record one harness invocation.

        Raises:
            BudgetExceededError: If the AI attempt limit is reached.
        """
        with self._lock:
            if self.ai_attempts_spent >= self.max_ai_attempts:
                raise BudgetExceededError("ai_attempts", self.max_ai_attempts)
            self.ai_attempts_spent += 1
