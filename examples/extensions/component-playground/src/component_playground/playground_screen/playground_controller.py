"""Controller wiring for component-playground screen assets."""

from pathlib import Path


class PlaygroundViewController:
    """Controller owning the component-playground view contract."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent
