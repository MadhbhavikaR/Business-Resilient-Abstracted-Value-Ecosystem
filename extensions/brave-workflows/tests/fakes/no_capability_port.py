from brave_workflows.workflow.brave_workflows_capability_port import CapabilityPort


class NoCapabilityPort(CapabilityPort):
    def invoke(self, capability: str, arguments: dict) -> dict:
        raise AssertionError(f"unexpected capability {capability}")
