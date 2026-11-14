"""Controller wiring for form_field component assets."""

from pathlib import Path


class FormFieldComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the form-field component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the form-field BSML layout file.

        Returns:
            Path to ``form_field.bsml`` inside the component directory.

        """
        return self.root_path() / "form_field.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the form-field TCSS stylesheet file.

        Returns:
            Path to ``form_field.tcss`` inside the component directory.

        """
        return self.root_path() / "form_field.tcss"
