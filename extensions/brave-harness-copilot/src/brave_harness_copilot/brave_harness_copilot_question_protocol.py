"""Question protocol for ACP prompts. ACP does not fire ``ask_user``, so the model writes a JSON block."""

from __future__ import annotations

import json
import re

from brave_agents_sdk.harness_protocol_error import HarnessProtocolError

FENCE_LANGUAGE = "brave-question"
_BLOCK = re.compile(r"```brave-question[ \t]*\n(.*?)\n[ \t]*```", re.DOTALL)
_INSTRUCTION = f"""Every question you ask the user must use this block.
This includes yes/no questions, confirmations, "should I" and "do you want" questions,
and requests for a choice or a clarification.
Reply with only this block and nothing else:
```{FENCE_LANGUAGE}
{{"id": "<short-id>", "question": "<question text>", "choices": ["<option>"]}}
```
Omit "choices" for a free-text question. Ask one question per reply.
Never end a reply with a question in plain text. Never ask a question outside this block.
When the user answers, the next message is: Answer to question <id>: <answer>."""


def with_protocol(prompt: str) -> str:
    """Return ``prompt`` with the question instruction in front."""
    return f"{_INSTRUCTION}\n\n{prompt}"


def parse_question(text: str) -> tuple[str, str, tuple[str, ...]] | None:
    """Return ``(question id, question text, choices)`` when the reply asks the user a question.

    Returns None when the reply has no question block.

    Raises:
        HarnessProtocolError: When the question block is not valid question JSON.
    """
    match = _BLOCK.search(text)
    if match is None:
        return None
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        raise HarnessProtocolError(
            f"the question block is not valid JSON: {exc}. fix: send the prompt again."
        ) from exc
    if not isinstance(data, dict):
        raise HarnessProtocolError("the question block must be a JSON object. fix: send the prompt again.")
    question_id = data.get("id")
    question = data.get("question")
    choices = data.get("choices", [])
    if not _is_text(question_id) or not _is_text(question):
        raise HarnessProtocolError(
            "the question block needs non-empty string fields id and question. fix: send the prompt again."
        )
    if not isinstance(choices, list) or not all(_is_text(choice) for choice in choices):
        raise HarnessProtocolError(
            "the question block field choices must be a list of strings. fix: send the prompt again."
        )
    return question_id, question, tuple(choices)


def answer_text(question_id: str, answer: str) -> str:
    """Return the prompt that gives the user answer to the model."""
    return f"Answer to question {question_id}: {answer}"


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())
