"""Converts raw user text into an answer for one interaction request."""

from __future__ import annotations

from brave_core_sdk.interaction.interaction_kind import InteractionKind
from brave_core_sdk.interaction.interaction_request import InteractionRequest
from brave_core_sdk.interaction.interaction_response import InteractionValue

_TRUE_WORDS = frozenset({"y", "yes", "true", "1"})
_FALSE_WORDS = frozenset({"n", "no", "false", "0"})


class InteractionAnswerParser:
    """Parses raw text for each interaction kind. Shared by every renderer."""

    def parse(self, request: InteractionRequest, raw: str) -> InteractionValue:
        """Return the answer for ``raw``.

        An empty ``raw`` uses the request default. A required request with no
        default rejects an empty answer.

        Raises:
            ValueError: When the answer does not match the request. The message
                names the bad value and gives a ``fix:`` line.

        """
        text = raw.strip()
        if not text:
            return self._empty_answer(request)
        kind = request.kind
        if kind is InteractionKind.CONFIRM:
            return self._parse_confirm(text)
        if kind is InteractionKind.MULTI_CHOICE:
            return self._parse_multi(request, text)
        if kind in (InteractionKind.SINGLE_CHOICE, InteractionKind.APPROVE_DENY):
            return self._parse_single(request, text)
        return text

    def _empty_answer(self, request: InteractionRequest) -> InteractionValue:
        if request.default is not None:
            return request.default
        if request.required:
            raise ValueError(f"answer: required for {request.prompt!r}. fix: enter a value")
        return None

    def _parse_confirm(self, text: str) -> bool:
        lowered = text.lower()
        if lowered in _TRUE_WORDS:
            return True
        if lowered in _FALSE_WORDS:
            return False
        raise ValueError(f"answer: {text!r} is not yes or no. fix: enter y or n")

    def _parse_single(self, request: InteractionRequest, text: str) -> str:
        return self._resolve_choice(request, text)

    def _parse_multi(self, request: InteractionRequest, text: str) -> list[str]:
        tokens = [token.strip() for token in text.split(",") if token.strip()]
        return [self._resolve_choice(request, token) for token in tokens]

    def _resolve_choice(self, request: InteractionRequest, token: str) -> str:
        choices = request.choices
        if token in choices:
            return token
        if token.isdigit():
            index = int(token) - 1
            if 0 <= index < len(choices):
                return choices[index]
        raise ValueError(f"answer: {token!r} is not a choice. fix: enter one of {', '.join(choices)}")
