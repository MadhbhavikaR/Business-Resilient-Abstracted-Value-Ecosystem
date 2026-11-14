"""Canonical run event type names."""

from __future__ import annotations

from enum import Enum


class RunEventType(str, Enum):
    """Event types emitted during a workflow run.

    The value is the wire name. It has the form ``<domain>.<action>``.
    """

    WORKFLOW_STARTED = "workflow.started"
    WORKFLOW_RESUMED = "workflow.resumed"
    WORKFLOW_COMPLETED = "workflow.completed"
    WORKFLOW_FAILED = "workflow.failed"
    WORKFLOW_CANCELLED = "workflow.cancelled"
    WORKFLOW_TIMED_OUT = "workflow.timed_out"
    STEP_STARTED = "workflow.step.started"
    STEP_COMPLETED = "workflow.step.completed"
    STEP_FAILED = "workflow.step.failed"
    CAPABILITY_REQUESTED = "capability.requested"
    CAPABILITY_COMPLETED = "capability.completed"
    CAPABILITY_FAILED = "capability.failed"
    COMMAND_REQUESTED = "command.requested"
    COMMAND_COMPLETED = "command.completed"
    COMMAND_FAILED = "command.failed"
    AGENT_STARTED = "agent.started"
    AGENT_OUTPUT = "agent.output"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"
    VALIDATION_REQUESTED = "validation.requested"
    VALIDATION_PASSED = "validation.passed"
    VALIDATION_FAILED = "validation.failed"
    GIT_DISABLED = "workflow.git.disabled"
    GIT_CHANGES_RECORDED = "workflow.git.changes_recorded"
