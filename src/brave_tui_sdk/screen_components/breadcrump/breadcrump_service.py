"""Common service for breadcrumb component."""


class BreadcrumbComponentService:
    """Exposes component metadata."""

    def component_name(self) -> str:
        """Return the public name of the breadcrumb component.

        Returns:
            The string ``"breadcrumb"``.

        """
        return "breadcrumb"
