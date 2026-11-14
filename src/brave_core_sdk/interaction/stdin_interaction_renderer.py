"""Renders an interaction request on a terminal through stdin and stdout."""

from __future__ import annotations

import getpass
from collections.abc import Callable

from brave_core_sdk.interaction.interaction_answer_parser import InteractionAnswerParser
from brave_core_sdk.interaction.interaction_kind import InteractionKind
from brave_core_sdk.interaction.interaction_request import InteractionRequest
from brave_core_sdk.interaction.interaction_response import InteractionResponse


class StdinInteractionRenderer:
    """Asks one question on the terminal and reads the answer.

    Args:
        read: Reads one line. Injected so tests do not call ``input()``.
        write: Writes one line of output.
        read_secret: Reads one hidden line for secret answers.

    """

    def __init__(
        self,
        read: Callable[[str], str] = input,
        write: Callable[[str], None] = print,
        read_secret: Callable[[str], str] = getpass.getpass,
    ) -> None:
        """Store the injectable read, write, and secret-read functions."""
        self._read = read
        self._write = write
        self._read_secret = read_secret
        self._parser = InteractionAnswerParser()

    def render(self, request: InteractionRequest) -> InteractionResponse:
        """Ask the question and return the answer, or a cancelled response on EOF."""
        self._show_question(request)
        try:
            raw = self._read_answer(request)
        except EOFError:
            return InteractionResponse(value=None, cancelled=True)
        return InteractionResponse(value=self._parser.parse(request, raw))

    def _show_question(self, request: InteractionRequest) -> None:
        self._write(request.prompt)
        for index, choice in enumerate(request.choices, start=1):
            self._write(f"  {index}. {choice}")

    def _read_answer(self, request: InteractionRequest) -> str:
        if request.kind is InteractionKind.SECRET:
            return self._read_secret("> ")
        return self._read(self._prompt_suffix(request))

    def _prompt_suffix(self, request: InteractionRequest) -> str:
        if request.kind is InteractionKind.CONFIRM:
            hint = "y/n"
        elif request.kind is InteractionKind.MULTI_CHOICE:
            hint = "numbers or names, comma separated"
        elif request.choices:
            hint = "number or name"
        else:
            hint = ""
        default = request.default
        if default is not None:
            hint = f"{hint}, default {default!r}" if hint else f"default {default!r}"
        return f"[{hint}] > " if hint else "> "
