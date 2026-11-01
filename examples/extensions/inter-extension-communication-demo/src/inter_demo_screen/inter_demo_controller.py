"""Controller wiring for inter-demo screen assets."""

from pathlib import Path


class InterDemoViewController:
    """Controller owning the inter-demo view contract."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "inter_demo.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "inter_demo.tcss"
