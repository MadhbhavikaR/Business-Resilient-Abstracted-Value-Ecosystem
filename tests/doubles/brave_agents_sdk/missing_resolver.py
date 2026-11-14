from brave_agents_sdk.harness_unavailable_error import HarnessUnavailableError


class MissingResolver:
    def resolve(self, executable: str) -> str:
        raise HarnessUnavailableError(f"harness executable not found: {executable}")
