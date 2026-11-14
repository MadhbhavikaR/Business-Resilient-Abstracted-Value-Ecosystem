"""A validated ``interaction.request`` payload."""

from __future__ import annotations

from dataclasses import dataclass

from brave_core_sdk.interaction.interaction_kind import InteractionKind

APPROVE_DENY_CHOICES: tuple[str, str] = ("approve", "deny")


@dataclass(frozen=True)
class InteractionRequest:
    """One question to show to the user.

    Attributes:
        kind: The kind of answer to collect.
        prompt: The question text.
        choices: Allowed answers for choice kinds. Fixed for ``approve_deny``.
        default: Value used when the user gives no answer.
        required: When True, an empty answer is rejected.

    """

    kind: InteractionKind
    prompt: str
    choices: tuple[str, ...] = ()
    default: str | bool | list[str] | None = None
    required: bool = True

    @classmethod
    def from_payload(cls, payload: dict[str, object]) -> InteractionRequest:
        """Validate a JSON payload and return a request.

        Raises:
            ValueError: When a key is missing, unknown, or has a bad value.
                The message names the key and gives a ``fix:`` line.

        """
        kind = _parse_kind(payload)
        prompt = _parse_prompt(payload)
        choices = _parse_choices(kind, payload)
        required = _parse_required(payload)
        default = _parse_default(kind, payload, choices)
        return cls(
            kind=kind,
            prompt=prompt,
            choices=choices,
            default=default,
            required=required,
        )


def _parse_kind(payload: dict[str, object]) -> InteractionKind:
    raw = payload.get("kind")
    if not isinstance(raw, str):
        raise ValueError("kind: must be a string. fix: set kind to one of the supported kinds")
    try:
        return InteractionKind(raw)
    except ValueError as error:
        allowed = ", ".join(kind.value for kind in InteractionKind)
        raise ValueError(f"kind: unknown value {raw!r}. fix: use one of {allowed}") from error


def _parse_prompt(payload: dict[str, object]) -> str:
    raw = payload.get("prompt")
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("prompt: must be a non-empty string. fix: set prompt to the question")
    return raw


def _parse_choices(kind: InteractionKind, payload: dict[str, object]) -> tuple[str, ...]:
    if kind is InteractionKind.APPROVE_DENY:
        return APPROVE_DENY_CHOICES
    raw = payload.get("choices")
    if raw is None:
        if kind.needs_choices:
            raise ValueError(f"choices: required for kind {kind.value!r}. fix: pass a list of choices")
        return ()
    if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
        raise ValueError("choices: must be a list of strings. fix: pass a list of strings")
    if kind.needs_choices and not raw:
        raise ValueError("choices: must not be empty. fix: pass at least one choice")
    return tuple(raw)


def _parse_required(payload: dict[str, object]) -> bool:
    raw = payload.get("required", True)
    if not isinstance(raw, bool):
        raise ValueError("required: must be true or false. fix: set required to a boolean")
    return raw


def _parse_default(
    kind: InteractionKind,
    payload: dict[str, object],
    choices: tuple[str, ...],
) -> str | bool | list[str] | None:
    raw = payload.get("default")
    if raw is None:
        return None
    if kind is InteractionKind.CONFIRM:
        if not isinstance(raw, bool):
            raise ValueError("default: must be true or false for kind 'confirm'")
        return raw
    if kind is InteractionKind.MULTI_CHOICE:
        if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
            raise ValueError("default: must be a list of strings for kind 'multi_choice'")
        unknown = [item for item in raw if item not in choices]
        if unknown:
            raise ValueError(f"default: {unknown} not in choices. fix: use values from choices")
        return raw
    if not isinstance(raw, str):
        raise ValueError(f"default: must be a string for kind {kind.value!r}")
    if kind.needs_choices or kind is InteractionKind.APPROVE_DENY:
        if raw not in choices:
            raise ValueError(f"default: {raw!r} not in choices. fix: use a value from choices")
    return raw
