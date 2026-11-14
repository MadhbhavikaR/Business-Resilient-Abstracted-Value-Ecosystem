"""Controller wiring for accordion component assets."""

from pathlib import Path


class AccordionComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the accordion component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the accordion BSML layout file.

        Returns:
            Path to ``accordion.bsml`` inside the component directory.

        """
        return self.root_path() / "accordion.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the accordion TCSS stylesheet file.

        Returns:
            Path to ``accordion.tcss`` inside the component directory.

        """
        return self.root_path() / "accordion.tcss"
