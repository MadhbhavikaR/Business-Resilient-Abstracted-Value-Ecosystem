"""Shared service for dashboard family catalog."""


class DashboardFamilyService:
    """Exposes the supported dashboard top-level families."""

    def families(self) -> tuple[str, str, str]:
        return ("header", "footer", "workspace")
