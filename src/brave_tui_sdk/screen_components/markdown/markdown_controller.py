"""Controller wiring for markdown component assets."""

from pathlib import Path


class MarkdownComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the markdown component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the markdown BSML layout file.

        Returns:
            Path to ``markdown.bsml`` inside the component directory.

        """
        return self.root_path() / "markdown.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the markdown TCSS stylesheet file.

        Returns:
            Path to ``markdown.tcss`` inside the component directory.

        """
        return self.root_path() / "markdown.tcss"
