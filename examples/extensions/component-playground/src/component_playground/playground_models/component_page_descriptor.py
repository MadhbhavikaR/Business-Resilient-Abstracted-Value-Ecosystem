"""One component page in the playground navigation flow."""

from __future__ import annotations

from dataclasses import dataclass

from component_playground.playground_models.playground_use_case_descriptor import UseCaseDescriptor


@dataclass(frozen=True)
class ComponentPageDescriptor:
    """One component page in the playground navigation flow."""

    component_type: str
    how_it_works: str
    notes: str
    usecases: tuple[UseCaseDescriptor, ...]
