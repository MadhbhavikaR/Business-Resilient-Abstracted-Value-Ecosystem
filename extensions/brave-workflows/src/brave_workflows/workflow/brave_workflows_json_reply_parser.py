"""Parses the JSON answer of a harness, tolerating a Markdown code fence."""

from __future__ import annotations

import json
import re
from typing import Any

from brave_workflows.workflow.brave_workflows_workflow_step_error import WorkflowStepError

_FENCE = re.compile(r"^\s*```(?:json)?\s*\n(?P<body>.*?)\n?```\s*$", re.DOTALL)


class JsonReplyParser:
    """Converts a harness text reply into a JSON value."""

    def parse(self, text: str) -> Any:
        """Return the parsed JSON value.

        Raises:
            WorkflowStepError: If the reply is not valid JSON.
        """
        fenced = _FENCE.match(text)
        body = fenced.group("body") if fenced is not None else text
        try:
            return json.loads(body)
        except json.JSONDecodeError as error:
            raise WorkflowStepError(f"harness reply is not valid JSON: {error.msg}") from error
