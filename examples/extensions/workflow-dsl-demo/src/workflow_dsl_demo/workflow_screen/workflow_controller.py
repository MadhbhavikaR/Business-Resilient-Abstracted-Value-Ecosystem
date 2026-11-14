"""Controller wiring for workflow screen assets."""

from pathlib import Path


class WorkflowViewController:
    """Controller owning the workflow view contract."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "workflow.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "workflow.tcss"
