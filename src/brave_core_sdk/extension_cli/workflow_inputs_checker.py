"""Check that brave.inputs in each workflow file is a JSON object."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic

INPUTS_KEY = "brave.inputs"


class WorkflowInputsChecker:
    """Report workflow files whose brave.inputs metadata is not a JSON object."""

    def check(self, root: Path) -> list[Diagnostic]:
        """Return one error for each workflow whose brave.inputs is invalid."""
        diagnostics: list[Diagnostic] = []
        workflows = root / "workflows"
        if not workflows.is_dir():
            return diagnostics
        for path in sorted(workflows.rglob("*.y*ml")):
            relative = path.relative_to(root).as_posix()
            try:
                document = yaml.safe_load(path.read_text(encoding="utf-8"))
            except yaml.YAMLError as exc:
                diagnostics.append(
                    self._error(relative, f"file is not valid YAML: {exc}", "Fix the YAML syntax.")
                )
                continue
            metadata = document.get("metadata") if isinstance(document, dict) else None
            if not isinstance(metadata, dict) or INPUTS_KEY not in metadata:
                continue
            problem = self._problem(metadata[INPUTS_KEY])
            if problem is not None:
                diagnostics.append(
                    self._error(
                        relative, problem, f"Set {INPUTS_KEY} to a JSON object text, for example '{{}}'."
                    )
                )
        return diagnostics

    @staticmethod
    def _problem(value: object) -> str | None:
        if not isinstance(value, str) or not value.strip():
            return f"{INPUTS_KEY} must be a non-empty JSON text"
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            return f"{INPUTS_KEY} is not valid JSON: {exc}"
        if not isinstance(parsed, dict):
            return f"{INPUTS_KEY} must be a JSON object"
        return None

    @staticmethod
    def _error(relative: str, message: str, fix: str) -> Diagnostic:
        return Diagnostic(severity=ERROR, file=relative, field=INPUTS_KEY, message=message, fix=fix)
