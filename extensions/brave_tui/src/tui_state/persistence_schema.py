"""Serialization contract for workflow persistence records."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from tui_state.persisted_workflow import PersistedWorkflow
from tui_workflows.workflow import Workflow


class PersistenceSchema:
    """Encodes and decodes persisted workflow snapshots."""

    VERSION = 1

    def calculate_expires_at(self, updated_at: str, retention_days: int = 30) -> str:
        updated_dt = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
        expires_dt = updated_dt + timedelta(days=max(1, int(retention_days)))
        return expires_dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    def from_workflow(
        self,
        workflow: Workflow,
        now: datetime | None = None,
        retention_days: int = 30,
        artifact_refs: list[str] | None = None,
    ) -> PersistedWorkflow:
        now_dt = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        timestamp = now_dt.isoformat().replace("+00:00", "Z")
        return PersistedWorkflow(
            workflow_id=workflow.workflow_id,
            workflow_type=workflow.workflow_type,
            command=workflow.command,
            status=workflow.status,
            current_step=workflow.current_step,
            context=dict(workflow.context),
            participating_extensions=list(workflow.participating_extensions),
            artifact_refs=list(artifact_refs or []),
            created_at=timestamp,
            updated_at=timestamp,
            expires_at=self.calculate_expires_at(timestamp, retention_days=retention_days),
            schema_version=self.VERSION,
        )

    def encode(self, record: PersistedWorkflow) -> dict[str, object]:
        return {
            "workflow_id": record.workflow_id,
            "workflow_type": record.workflow_type,
            "command": record.command,
            "status": record.status,
            "current_step": record.current_step,
            "context": json.dumps(record.context, sort_keys=True),
            "participating_extensions": json.dumps(record.participating_extensions),
            "artifact_refs": json.dumps(record.artifact_refs),
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "expires_at": record.expires_at,
            "schema_version": int(record.schema_version),
        }

    def decode(self, row: dict[str, object]) -> PersistedWorkflow:
        return PersistedWorkflow(
            workflow_id=str(row["workflow_id"]),
            workflow_type=str(row["workflow_type"]),
            command=str(row["command"]),
            status=str(row["status"]),
            current_step=row.get("current_step") if row.get("current_step") else None,
            context=dict(json.loads(str(row.get("context") or "{}"))),
            participating_extensions=list(
                json.loads(str(row.get("participating_extensions") or "[]"))
            ),
            artifact_refs=list(json.loads(str(row.get("artifact_refs") or "[]"))),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
            expires_at=str(row["expires_at"]),
            schema_version=int(row.get("schema_version") or self.VERSION),
        )
