"""Kinds of operation that a Serverless function can name."""

from __future__ import annotations

from enum import Enum


class OperationKind(str, Enum):
    """Operation categories that the runtime knows how to execute.

    Attributes:
        CAPABILITY: Calls a named capability provided by another extension.
        COMMAND: Runs a command through the command host.
        HARNESS: Sends a bounded prompt to an AI harness.
        VALIDATE: Checks a value against a JSON Schema.
    """

    CAPABILITY = "capability"
    COMMAND = "command"
    HARNESS = "harness"
    VALIDATE = "validate"
