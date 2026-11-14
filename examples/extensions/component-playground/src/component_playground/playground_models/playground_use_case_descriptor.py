"""Playground use case: the SDK use case descriptor plus the generic form schema."""

from __future__ import annotations

from dataclasses import dataclass

from brave_examples.usecases.usecase_descriptor import UseCaseDescriptor as SdkUseCaseDescriptor


@dataclass(frozen=True)
class UseCaseDescriptor(SdkUseCaseDescriptor):
    """Playground use case: the SDK descriptor plus the generic form schema."""

    schema: dict[str, object] | None = None
