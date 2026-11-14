"""Tests for capability result model module."""

from dataclasses import FrozenInstanceError

import pytest

from brave_tui.tui_workflows.brave_tui_capability_result import CapabilityResult


class TestCapabilityResult:
    """Verify capability result data model behavior."""

    def test_preserves_constructor_values(self) -> None:
        result = CapabilityResult(
            execution_id="exec-100",
            status="success",
            output={"token": "abc"},
            error={"code": "none"},
        )

        assert result.execution_id == "exec-100"
        assert result.status == "success"
        assert result.output == {"token": "abc"}
        assert result.error == {"code": "none"}

    def test_uses_empty_default_output_and_error(self) -> None:
        result = CapabilityResult(
            execution_id="exec-100",
            status="success",
        )

        assert result.output == {}
        assert result.error == {}

    def test_rejects_attribute_mutation(self) -> None:
        result = CapabilityResult(
            execution_id="exec-100",
            status="success",
        )

        with pytest.raises(FrozenInstanceError):
            result.status = "failed"  # type: ignore[misc]
