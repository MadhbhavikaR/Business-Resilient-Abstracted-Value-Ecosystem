"""Immutable description of one demoable component use case."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UseCaseDescriptor:
    """One use case: a live BSML form plus the source views shown beside it.

    Attributes:
        key: Stable identifier used in element ids. Use letters, digits, and dashes.
        title: Accordion item title.
        description: Short text shown above the live form.
        bsml: BSML fragment rendered as the live form. Constraint attributes such as
            ``pattern``, ``required``, ``minlength``, and ``maxlength`` run in the TUI.
        tcss: Stylesheet snippet shown in the TCSS tab.
        python_logic: Python snippet shown in the Screen py tab.
        usage: Command or call example shown in the Usage tab.
    """

    key: str
    title: str
    description: str
    bsml: str
    tcss: str
    python_logic: str
    usage: str
