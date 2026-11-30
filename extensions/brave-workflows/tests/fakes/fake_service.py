from pathlib import Path

from brave_workflows.workflow.brave_workflows_workflow_run_result import WorkflowRunResult


class FakeService:
    def __init__(self, result: WorkflowRunResult | None, error: str | None = None) -> None:
        self._result = result
        self._error = error
        self.resumed: list[str] = []

    def list_workflows(self) -> list[dict]:
        return []

    def run(self, workflow_id: str, inputs: dict) -> WorkflowRunResult:
        raise AssertionError("run is not expected in these tests")

    def resume(self, run_id: str) -> WorkflowRunResult:
        self.resumed.append(run_id)
        if self._error is not None:
            raise ValueError(self._error)
        assert self._result is not None
        return self._result

    def run_directory(self, run_id: str) -> Path:
        return Path("/runs") / run_id
