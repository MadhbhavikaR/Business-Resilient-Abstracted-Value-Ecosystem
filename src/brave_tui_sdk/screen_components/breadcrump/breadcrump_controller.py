"""Controller wiring for breadcrumb component assets."""

from pathlib import Path


class BreadcrumbComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the breadcrumb component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the breadcrumb BSML layout file.

        Returns:
            Path to ``breadcrumb.bsml`` inside the component directory.

        """
        return self.root_path() / "breadcrumb.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the breadcrumb TCSS stylesheet file.

        Returns:
            Path to ``breadcrumb.tcss`` inside the component directory.

        """
        return self.root_path() / "breadcrumb.tcss"
