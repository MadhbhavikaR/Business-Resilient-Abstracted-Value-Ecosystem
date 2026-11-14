from __future__ import annotations


class Prompter:
    def __init__(self, answers: dict[str, str]) -> None:
        self._answers = answers
        self.asked: list[str] = []

    def ask(self, name: str, spec: dict[str, object]) -> str:
        self.asked.append(name)
        return self._answers[name]
