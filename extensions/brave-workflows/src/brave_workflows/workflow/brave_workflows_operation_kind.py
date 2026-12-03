"""Kinds of operation that a Serverless Workflow task can invoke."""

from __future__ import annotations

from enum import Enum


class OperationKind(str, Enum):
    """Standard call targets and BRAVE extension operation categories."""

    CAPABILITY = "capability"
    COMMAND = "command"
    HARNESS = "harness"
    VALIDATE = "validate"
    HTTP = "http"
    OPENAPI = "openapi"
    GRPC = "grpc"
    ASYNCAPI = "asyncapi"
    A2A = "a2a"
    MCP = "mcp"
