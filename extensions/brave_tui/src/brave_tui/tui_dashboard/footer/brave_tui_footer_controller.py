"""Controller wiring for footer screen assets."""

from pathlib import Path


class FooterScreenViewController:
    """Controller owning footer BSML and TCSS paths."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_footer.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_footer.tcss"
