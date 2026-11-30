"""Turns BRAVE links and brave-form blocks in workspace markdown into actions."""

from __future__ import annotations

import json
import re
from urllib.parse import unquote

COMMAND_LINK_PREFIX = "brave:"
FORM_LINK_PREFIX = "brave-form:"

_FORM_BLOCK_PATTERN = re.compile(r"^```brave-form[ \t]*\n(.*?)\n```[ \t]*$", re.MULTILINE | re.DOTALL)


class WorkspaceMarkdownActionsService:
    """Rewrites brave-form blocks into links and stores their schemas.

    A command link has the form ``[label](brave:/command%20arg)``. The part after
    ``brave:`` is a URL-encoded command line.

    A brave-form block is a fenced block with the info string ``brave-form``.
    Its body is a JSON object with the key ``command``, the key ``fields``
    (a list of input-form fields), and the optional keys ``title``, ``message``,
    and ``submit_label``. The block renders as a link. Submitting the form runs
    ``command`` with one argument per field, in field order.
    """

    def __init__(self) -> None:
        self._forms: dict[str, dict[str, object]] = {}

    def prepare(self, markdown: str) -> str:
        """Replace each brave-form block with a form link and keep its schema."""
        self._forms = {}

        def replace(match: re.Match[str]) -> str:
            form_id = str(len(self._forms) + 1)
            schema = self._parse_form(match.group(1), form_id)
            self._forms[form_id] = schema
            title = str(schema.get("title") or "Open form").replace("]", "")
            return f"[{title}]({FORM_LINK_PREFIX}{form_id})"

        return _FORM_BLOCK_PATTERN.sub(replace, markdown)

    def form(self, href: str) -> dict[str, object]:
        """Return the stored form schema for a form link href."""
        form_id = href.removeprefix(FORM_LINK_PREFIX)
        if form_id not in self._forms:
            raise KeyError(f"unknown brave-form link: {href}. fix: reload the page that holds the form.")
        return self._forms[form_id]

    @staticmethod
    def command_line(href: str) -> str:
        """Return the command line that a command link href encodes."""
        line = unquote(href.removeprefix(COMMAND_LINK_PREFIX)).strip()
        if not line:
            raise ValueError(f"empty brave command link: {href}. fix: add a command after 'brave:'.")
        return line

    @staticmethod
    def _parse_form(body: str, form_id: str) -> dict[str, object]:
        try:
            schema = json.loads(body)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"brave-form block {form_id} is not valid JSON: {exc}. fix: correct the JSON body."
            ) from exc
        if not isinstance(schema, dict):
            raise ValueError(
                f"brave-form block {form_id} must be a JSON object. fix: use braces around the body."
            )
        command = str(schema.get("command") or "").strip()
        if not command:
            raise ValueError(f"brave-form block {form_id} has no 'command'. fix: add the command to run.")
        fields = schema.get("fields")
        if not isinstance(fields, list) or not fields:
            raise ValueError(f"brave-form block {form_id} has no 'fields'. fix: add a non-empty fields list.")
        return schema
