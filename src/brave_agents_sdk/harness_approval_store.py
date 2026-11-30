"""Keeps the tool permissions that the user approved with "always" in the BRAVE home folder."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from brave_agents_sdk.harness_error import HarnessError

APPROVALS_FOLDER = "agents"
APPROVALS_FILE = "approvals.json"


class HarnessApprovalStore:
    """Stores approved tool titles for each harness in ``$BRAVE_HOME/agents/approvals.json``.

    The file holds one JSON object: ``{"approvals": {"<harness>": ["<tool title>", ...]}}``.
    Each harness name keys its own list. Every harness extension reads the same file.
    """

    def is_approved(self, harness: str, tool_title: str) -> bool:
        """Return True when the user approved this tool title for the harness with "always".

        Raises:
            HarnessError: When the approval file exists but cannot be read or is corrupt.
        """
        return tool_title in self._load().get(harness, [])

    def add(self, harness: str, tool_title: str) -> None:
        """Record an "always" approval for the tool title. A repeated approval changes nothing.

        Raises:
            HarnessError: When the approval file is corrupt or cannot be written.
        """
        approvals = self._load()
        tools = set(approvals.get(harness, []))
        if tool_title in tools:
            return
        tools.add(tool_title)
        approvals[harness] = sorted(tools)
        self._save(approvals)

    def clear(self, harness: str) -> int:
        """Remove every approval of the harness and keep the other harnesses. Return the count removed.

        Raises:
            HarnessError: When the approval file is corrupt or cannot be written.
        """
        approvals = self._load()
        removed = len(approvals.pop(harness, []))
        if removed:
            self._save(approvals)
        return removed

    def _load(self) -> dict[str, list[str]]:
        path = _path()
        if not path.is_file():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise HarnessError(
                f"approval store {path} cannot be read: {exc}. fix: delete the file or correct its JSON."
            ) from exc
        approvals = data.get("approvals") if isinstance(data, dict) else None
        if not isinstance(approvals, dict) or not all(
            isinstance(tools, list) and all(isinstance(tool, str) for tool in tools)
            for tools in approvals.values()
        ):
            raise HarnessError(
                f"approval store {path} is corrupt: expected "
                '{"approvals": {"<harness>": ["<tool title>"]}}. '
                "fix: delete the file or correct its JSON."
            )
        return {harness: list(tools) for harness, tools in approvals.items()}

    def _save(self, approvals: dict[str, list[str]]) -> None:
        path = _path()
        content = json.dumps({"approvals": approvals}, indent=2) + "\n"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            descriptor, temp_name = tempfile.mkstemp(dir=path.parent, prefix=".approvals-", suffix=".tmp")
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                    handle.write(content)
                os.replace(temp_name, path)
            except BaseException:
                Path(temp_name).unlink(missing_ok=True)
                raise
        except OSError as exc:
            raise HarnessError(
                f"approval store {path} was not written: {exc}. fix: check the folder permissions."
            ) from exc


def _path() -> Path:
    home = os.environ.get("BRAVE_HOME") or str(Path.home() / ".brave")
    return Path(home) / APPROVALS_FOLDER / APPROVALS_FILE
